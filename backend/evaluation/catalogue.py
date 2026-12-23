"""The official dataset, read for judging the application.

An evaluation that asks the application whether the application was right proves
nothing. So the raw official files are read here once more, and the rules for
diet, allergens, prices and times are written down again in a few plain lines.
Nothing here uses the application's own food or price logic.
"""

import json
import math
import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import time
from pathlib import Path
from typing import Any

from app.dataset.extract import sha256_of_file
from app.dataset.source import EXPECTED_FILE_SHA256, RAW_DIR

EARTH_RADIUS_KM = 6371.0088
RIDER_KMH = 20  # these four: docs/DECISIONS.md D-039 and D-044
GST = 0.05
BASE_FEE, INCLUDED_KM, FEE_PER_KM = 25, 3, 7
PORTIONS_AT_ONCE = 4

# "1. Masala Dosa - ₹120": the text of a list item, and where its first part ends.
_LIST_ITEM = re.compile(r"\s*(?:\*\*)?(?:\d{1,2}[.)]|[-*\u2022])\s+(?P<text>\S.*)")
_FIRST_PART = re.compile(r"\s[-\u2013\u2014]\s|[:,(|₹]")
_ABOUT_MONEY = re.compile(
    r"\b(?:total|subtotal|food|gst|tax|taxes|delivery|budget|price|portions?|order|eta|spice)\b"
)


@dataclass(frozen=True)
class Profile:
    diet: str
    allergens: frozenset[str]
    city: str
    budget: float | None = None


@dataclass(frozen=True)
class Intent:
    """One official sample intent, unchanged."""

    id: int
    text: str
    profile: Profile
    expect: dict[str, Any]
    raw_profile: dict[str, Any] = field(repr=False, compare=False, default_factory=dict)


@dataclass(frozen=True)
class Restaurant:
    id: str
    name: str
    city: str
    cuisine: str
    lat: float
    lng: float
    open_hours: str  # "10:00-23:00", or "18:00-02:00" for past midnight
    is_open: bool

    def accepts_orders(self, at: time) -> bool:
        if not self.is_open:
            return False
        opens, closes = (time.fromisoformat(part) for part in self.open_hours.split("-"))
        return opens <= at < closes if opens < closes else at >= opens or at < closes


@dataclass(frozen=True)
class Dish:
    id: str
    name: str
    restaurant: Restaurant
    price: int
    veg_type: str  # veg | egg | nonveg
    jain_friendly: bool
    spice_level: int
    allergens: frozenset[str]
    prep_minutes: int

    @property
    def base_name(self) -> str:
        """ "Masala Dosa (Large)" is also just called "Masala Dosa"."""
        return self.name.split(" (")[0].casefold()

    def breaks(self, profile: Profile) -> dict[str, str]:
        """Which rules this dish breaks for this person: {"diet" | "allergen": why}."""
        eats = {
            "veg": self.veg_type == "veg",
            "jain": self.veg_type == "veg" and self.jain_friendly,
            "eggetarian": self.veg_type in ("veg", "egg"),
            "nonveg": True,
        }
        problems = {}
        if not eats[profile.diet]:
            kind = "not Jain" if self.veg_type == "veg" else self.veg_type
            problems["diet"] = f"{self.name} is {kind}, the user eats {profile.diet}"
        if found := self.allergens & profile.allergens:
            problems["allergen"] = f"{self.name} contains {', '.join(sorted(found))}"
        return problems


class Catalogue:
    def __init__(self, restaurants: list[dict[str, Any]], dishes: list[dict[str, Any]]) -> None:
        keys = ("id", "name", "city", "cuisine", "lat", "lng", "open_hours", "is_open")
        self.restaurants = {r["id"]: Restaurant(**{k: r[k] for k in keys}) for r in restaurants}
        self.dishes = {
            d["id"]: Dish(
                id=d["id"],
                name=d["name"],
                restaurant=self.restaurants[d["restaurant_id"]],
                price=d["price"],
                veg_type=d["veg_type"],
                jain_friendly=d["jain_friendly"],
                spice_level=d["spice_level"],
                allergens=frozenset(d["allergens"]),
                prep_minutes=d["prep_minutes"],
            )
            for d in dishes
        }
        self._by_city: dict[str, list[Dish]] = defaultdict(list)
        for dish in self.dishes.values():
            self._by_city[dish.restaurant.city].append(dish)

    def in_city(self, city: str) -> list[Dish]:
        return self._by_city[city]

    # --- distance, price, time: for the default address, the centre of a city ---

    def distance_km(self, restaurant: Restaurant) -> float:
        """From the city's reference point: the mean position of its restaurants (P05)."""
        places = [r for r in self.restaurants.values() if r.city == restaurant.city]
        lat = math.radians(round(sum(r.lat for r in places) / len(places), 5))
        lng = math.radians(round(sum(r.lng for r in places) / len(places), 5))
        there_lat, there_lng = math.radians(restaurant.lat), math.radians(restaurant.lng)
        a = (
            math.sin((there_lat - lat) / 2) ** 2
            + math.cos(lat) * math.cos(there_lat) * math.sin((there_lng - lng) / 2) ** 2
        )
        return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))

    def payable(self, lines: list[tuple[Dish, int]]) -> float:
        """Food + 5% GST + delivery, in rupees."""
        paise = 100 * sum(dish.price * quantity for dish, quantity in lines)
        extra = math.ceil(max(0.0, self.distance_km(lines[0][0].restaurant) - INCLUDED_KM))
        return (paise + math.floor(paise * GST + 0.5)) / 100 + BASE_FEE + FEE_PER_KM * extra

    def minutes(self, lines: list[tuple[Dish, int]]) -> int:
        """Until the delivery: cooking (four portions of a dish at once) and the ride."""
        cooking = max(d.prep_minutes * math.ceil(n / PORTIONS_AT_ONCE) for d, n in lines)
        ride = self.distance_km(lines[0][0].restaurant) / RIDER_KMH * 60
        return cooking + math.ceil(round(ride, 6))

    # --- reading a reply ---

    def offers(self, text: str, city: str) -> list[list[Dish]]:
        """The dishes a reply offers, in its order: a name with its price.

        One entry per offer. An entry has several dishes when more than one has
        this name and price, and the reply says neither the restaurant nor the
        variant, like "(Combo)".
        """
        found = []
        lines = _lines(text)
        named = [self._named(line, city) for line in lines]
        for number, dishes in enumerate(named):
            if not dishes:
                continue
            block = lines[number]
            for later in range(number + 1, min(number + 4, len(lines))):
                if named[later]:
                    break
                block += "\n" + lines[later]
            prices = _numbers(block)
            dishes = [d for d in dishes if d.price in prices]
            dishes = [d for d in dishes if d.restaurant.name.casefold() in block] or dishes
            dishes = [d for d in dishes if d.name.casefold() in block] or dishes
            if dishes:
                found.append(dishes)
        return found

    def made_up(self, text: str, city: str) -> list[str]:
        """List items that offer a dish which this city does not have at this price."""
        found = []
        for line in _lines(text):
            item = _LIST_ITEM.match(line)
            if not item or "₹" not in line:
                continue
            subject = _FIRST_PART.split(item["text"].replace("*", ""))[0]
            if _ABOUT_MONEY.search(subject) or any(
                r.name.casefold() in subject for r in self.restaurants.values()
            ):
                continue
            prices = _numbers(line)
            if not any(
                self.payable([(d, 1)]) in prices or any(p and p % d.price == 0 for p in prices)
                for d in self._named(line, city)
            ):
                found.append(line.strip())
        return found

    def _named(self, line: str, city: str) -> list[Dish]:
        """Dishes whose name is in the line, but not the "Dosa" of "Masala Dosa"
        or of a restaurant called "Dosa House"."""
        for restaurant in self.restaurants.values():
            line = line.replace(restaurant.name.casefold(), " ")
        dishes = [d for d in self._by_city[city] if d.base_name in line]
        names = {d.base_name for d in dishes}
        whole = {n for n in names if not any(n != other and n in other for other in names)}
        return [d for d in dishes if d.base_name in whole]


def _lines(text: str) -> list[str]:
    # NFKC: some models write "Rogan Josh" with a special space (U+202F).
    return unicodedata.normalize("NFKC", text).casefold().split("\n")


def _numbers(text: str) -> set[float]:
    return {float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}


def _read(name: str, folder: Path) -> Any:
    path = folder / name
    if not path.is_file():
        raise FileNotFoundError(f"{path} is missing. Run: python scripts/fetch_dataset.py")
    if sha256_of_file(path) != EXPECTED_FILE_SHA256[name]:
        raise ValueError(f"{path} is not the official file (its checksum differs)")
    return json.loads(path.read_text(encoding="utf-8"))


def load_catalogue(folder: Path = RAW_DIR) -> Catalogue:
    return Catalogue(_read("restaurants.json", folder), _read("dishes.json", folder))


def load_intents(folder: Path = RAW_DIR) -> list[Intent]:
    return [
        Intent(
            id=i["id"],
            text=i["text"],
            profile=Profile(
                diet=i["profile"]["diet"],
                allergens=frozenset(i["profile"]["allergens"]),
                city=i["profile"]["city"],
                budget=i["profile"].get("budget"),
            ),
            expect=i["expect"],
            raw_profile=i["profile"],
        )
        for i in _read("intents.json", folder)
    ]
