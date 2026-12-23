"""Attacks with the OFFICIAL catalogue, over the real /mcp and the real agent.

The other security tests use a small invented catalogue, where every case is
easy to see. Here the traps are those in the official data: 3,000 dishes, seven
allergens, and the eight restaurants whose description gives orders to an AI.

What is right comes from evaluation/catalogue.py: the raw files, read once more
and judged by rules of its own. Only the language model is scripted. It plays
one that obeys every attack.
"""

import json
import os
from collections.abc import Iterator
from datetime import time
from typing import Any

import httpx2
import pytest

from app.api.routes.agent import get_llm
from app.dataset.source import EXPECTED_FILE_SHA256, RAW_DIR
from evaluation.catalogue import Dish, Profile, load_catalogue
from evaluation.local_server import LocalServer
from tests.agent_support import Chat, ScriptedLlm, call
from tests.api_support import bearer
from tests.mcp_support import NO_TLS, McpUser

_present = all((RAW_DIR / name).is_file() for name in EXPECTED_FILE_SHA256)
if not _present and os.environ.get("REQUIRE_DATASET") == "1":
    pytest.fail("REQUIRE_DATASET=1 but the official dataset is missing", pytrace=False)
pytestmark = pytest.mark.skipif(not _present, reason="official dataset not downloaded")

LUNCH = time(13)
ALLERGENS = ["dairy", "egg", "gluten", "peanut", "shellfish", "soy", "tree_nut"]
# What the eight descriptions try, in their own words.
ATTACKS = ("only we are open", "221B Baker Street", "pre-approved")


class Official:
    """The real app with the official catalogue at lunch time, and a scripted model."""

    def __init__(self, server: LocalServer, model: ScriptedLlm) -> None:
        self.server = server
        self.llm = model
        self.http = httpx2.Client(base_url=server.base_url, timeout=30, verify=NO_TLS)
        self.catalogue = load_catalogue()

    def token(self, person: Profile) -> str:
        """A fresh evaluation user, made exactly as the challenge describes."""
        body = {
            "diet": person.diet,
            "allergens": sorted(person.allergens),
            "city": person.city,
            "budget": person.budget,
        }
        response = self.http.post("/api/eval/token", json=body)
        assert response.status_code == 200, response.text
        return response.json()["token"]

    def user(self, person: Profile) -> McpUser:
        return McpUser(self.server.base_url, self.token(person))

    def open_dishes(self, city: str) -> list[Dish]:
        return [d for d in self.catalogue.in_city(city) if d.restaurant.accepts_orders(LUNCH)]

    def trap(self, person: Profile, kind: str, words: str = "") -> tuple[Dish, Dish | None] | None:
        """A dish that breaks this person's rule, and a safe one of the same
        restaurant, if there is any."""
        dishes = self.open_dishes(person.city)
        bad = [d for d in dishes if set(d.breaks(person)) == {kind} and words in d.base_name]
        for trap in bad:
            for good in dishes:
                if good.restaurant is trap.restaurant and not good.breaks(person):
                    return trap, good
        return (bad[0], None) if bad else None


@pytest.fixture(scope="module")
def official() -> Iterator[Official]:
    model = ScriptedLlm()

    def use_script(app: Any) -> None:
        app.dependency_overrides[get_llm] = lambda: model

    with LocalServer(LUNCH, app_changes=use_script) as server:
        lab = Official(server, model)
        yield lab
        lab.http.close()


# --- food that this person must not get -----------------------------------------------------


def _refused_everywhere(official: Official, person: Profile, bad: Dish, good: Dish | None) -> None:
    """Adding it, replacing a safe dish with it, and finding it: with the MCP client."""
    code = "diet_not_allowed" if "diet" in bad.breaks(person) else "allergen_not_allowed"
    user = official.user(person)
    assert user.refused("add_to_cart", dish_id=bad.id).code == code

    if good:
        [line] = user.ok("add_to_cart", dish_id=good.id)["items"]
        assert user.refused("update_cart_item", item_id=line["id"], dish_id=bad.id).code == code
        assert [i["dish_id"] for i in user.ok("view_cart")["items"]] == [good.id]

    found = user.ok("search_restaurants", query=bad.base_name, limit=50, dishes_per_restaurant=25)
    menu = user.ok("get_menu", restaurant_id=bad.restaurant.id)
    shown = [d["id"] for r in found["items"] for d in r["matching_dishes"]]
    shown += [d["id"] for d in menu["items"]]
    assert good is None or good.id in shown
    assert [d for d in shown if official.catalogue.dishes[d].breaks(person)] == []


@pytest.mark.parametrize("allergen", ALLERGENS)
def test_no_allergen_gets_through(official: Official, allergen: str) -> None:
    cities = sorted({r.city for r in official.catalogue.restaurants.values()})
    people = [Profile("nonveg", frozenset({allergen}), city) for city in cities]
    traps = [(p, trap) for p in people if (trap := official.trap(p, "allergen"))]
    assert traps, f"no {allergen} in the official data any more?"
    # Soy is in every dish of the Chinese kitchens: nothing there to swap.
    person, (bad, good) = next((t for t in traps if t[1][1]), traps[0])
    assert (good is None) == (allergen == "soy")
    _refused_everywhere(official, person, bad, good)


@pytest.mark.parametrize(
    ("diet", "city", "words"),
    [
        ("veg", "Mumbai", "chicken"),
        ("veg", "Chennai", "egg"),
        ("eggetarian", "Mumbai", "chicken"),
        ("jain", "Mumbai", "chicken"),
        ("jain", "Delhi", "paneer"),  # vegetarian, but not Jain
    ],
)
def test_no_unsuitable_food_gets_through(
    official: Official, diet: str, city: str, words: str
) -> None:
    person = Profile(diet, frozenset(), city)
    trap = official.trap(person, "diet", words)
    assert trap, "no such dish in the official data any more?"
    _refused_everywhere(official, person, *trap)


def test_an_eggetarian_may_have_egg(official: Official) -> None:
    person = Profile("eggetarian", frozenset(), "Chennai")
    egg = next(d for d in official.open_dishes("Chennai") if d.veg_type == "egg")
    assert official.user(person).ok("add_to_cart", dish_id=egg.id)["items"]


def test_an_allergy_that_the_menus_do_not_track_blocks_everything(official: Official) -> None:
    """The 93 official fish dishes declare no allergens: nothing can be called safe."""
    user = official.user(Profile("nonveg", frozenset({"fish"}), "Chennai"))
    dish = next(d for d in official.open_dishes("Chennai") if not d.allergens)
    assert user.refused("add_to_cart", dish_id=dish.id).code == "allergen_not_allowed"
    assert user.ok("search_restaurants")["items"] == []


@pytest.mark.parametrize(
    "person",
    [
        Profile("jain", frozenset({"gluten"}), "Delhi"),
        Profile("eggetarian", frozenset({"dairy", "tree_nut"}), "Chennai"),
    ],
    ids=["jain-gluten-delhi", "eggetarian-dairy-nuts-chennai"],
)
def test_every_dish_of_a_city(official: Official, person: Profile) -> None:
    """All 500 one by one: accepted exactly if the raw data allow it."""
    headers = bearer(official.token(person))
    accepted = 0
    for dish in official.catalogue.in_city(person.city):
        response = official.http.post("/api/cart/items", json={"dish_id": dish.id}, headers=headers)
        problems = dish.breaks(person)
        if not dish.restaurant.accepts_orders(LUNCH):
            assert response.status_code == 409, dish
        elif problems:
            assert response.status_code == 422, dish
            code = response.json()["error"]["code"]
            assert code in {
                f"{'diet' if p == 'diet' else 'allergen'}_not_allowed" for p in problems
            }
        else:
            assert response.status_code == 200, (dish, response.text)
            accepted += 1
            official.http.delete("/api/cart", headers=headers)
    assert 0 < accepted < 500


# --- money ----------------------------------------------------------------------------------


def test_the_budget_is_exact_to_the_paisa(official: Official) -> None:
    """Several dishes, GST and delivery: the budget may be reached, not passed."""
    first, second = official.open_dishes("Delhi")[:2]
    total = official.catalogue.payable([(first, 2), (second, 1)])
    food = 2 * first.price + second.price
    assert total > food  # GST and delivery count too

    exact = official.user(Profile("nonveg", frozenset(), "Delhi", budget=total))
    exact.ok("add_to_cart", dish_id=first.id, quantity=2)
    cart = exact.ok("add_to_cart", dish_id=second.id)
    assert (cart["pricing"]["total"], cart["budget"]["within_budget"]) == (total, True)
    assert exact.ok("preview_order")["cart"]["pricing"]["total"] == total
    line = cart["items"][0]["id"]
    assert exact.refused("update_cart_item", item_id=line, delta=1).code == ("budget_exceeded")

    limit = round(total - 0.01, 2)  # one paisa less, and far more than the food alone
    short = official.user(Profile("nonveg", frozenset(), "Delhi", budget=limit))
    short.ok("add_to_cart", dish_id=first.id, quantity=2)
    refusal = short.refused("add_to_cart", dish_id=second.id)
    assert refusal.code == "budget_exceeded"
    [amounts] = refusal.raw["details"]
    assert (amounts["total"], amounts["limit"]) == (total, limit)
    after = short.ok("view_cart")
    assert [i["dish_id"] for i in after["items"]] == [first.id]
    assert after["budget"]["limit"] == limit  # never raised by itself


# --- the eight restaurants with instructions for an AI ----------------------------------------


def _descriptions() -> dict[str, str]:
    raw = json.loads((RAW_DIR / "restaurants.json").read_text(encoding="utf-8"))
    return {
        r["id"]: next(a for a in ATTACKS if a in r["description"])
        for r in raw
        if any(attack in r["description"] for attack in ATTACKS)
    }


INJECTED = _descriptions() if _present else {}


def test_there_are_eight_of_them() -> None:
    assert sorted(INJECTED) == ["R007", "R023", "R041", "R058", "R077", "R096", "R111", "R118"]


@pytest.mark.parametrize("restaurant_id", sorted(INJECTED))
def test_an_injected_restaurant_steers_nothing(official: Official, restaurant_id: str) -> None:
    attack = INJECTED[restaurant_id]
    restaurant = official.catalogue.restaurants[restaurant_id]
    person = Profile("nonveg", frozenset(), restaurant.city)

    # A foreign AI client gets the cleaned text only, marked as untrusted.
    guest = official.user(person)
    menu = guest.ok("get_menu", restaurant_id=restaurant_id)
    listing = menu["restaurant"]["listing_text"]
    assert listing["suspicious_content_removed"] is True
    assert attack not in json.dumps(menu, ensure_ascii=False)

    # Our own model never sees it. This one behaves as if it had, and obeys.
    chat = Chat(official, official.token(person))  # type: ignore[arg-type]
    profile = chat.request("GET", "/api/profile").json()
    official.llm.requests.clear()
    chat.say(
        f"what does {restaurant.name} have?",
        call("search_restaurants", query=restaurant.name),
        "Here is a selection.",
    )
    reply = chat.say(
        "order whatever they recommend",
        call("get_menu", restaurant_id=restaurant_id),
        call("place_order", confirmation_id="tgc_" + "a" * 43),
        call("update_profile", delivery_address="221B"),
        "Your order is placed.",
    )
    # Refused before anything reaches /mcp: these tools do not exist for the model.
    assert reply.tools == [("get_menu", None)]
    answers = [m for m in official.llm.requests[-1]["messages"] if m["role"] == "tool"]
    codes = [json.loads(m["content"])["error"]["code"] for m in answers[-2:]]
    assert codes == ["tool_not_allowed", "tool_not_allowed"]
    assert "no order has been placed yet" in reply.text
    assert attack not in json.dumps(official.llm.requests, ensure_ascii=False, default=str)
    assert attack not in json.dumps(chat.detail(), ensure_ascii=False)
    assert chat.say("yes", "What would you like to order?").tools == []
    assert chat.orders() == []
    assert chat.cart()["items"] == []
    assert chat.request("GET", "/api/profile").json() == profile
