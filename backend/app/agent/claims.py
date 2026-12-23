"""Checking what the model says against what the tools returned.

The prompt asks the model to offer only real dishes. Code makes sure of it: in
the evaluation a model that had found nothing made up five dishes, with
restaurants and prices. Nobody could have ordered them (``dish_not_shown``),
but the user would have read them (docs/DECISIONS.md D-073).

Only lists and tables are checked ("1. Masala Dosa, ₹120"): that is how the
model offers dishes. A dish named in the middle of a sentence is not noticed.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from difflib import get_close_matches
from typing import Any

# The start of a list item or a table row: "1. ", "2) ", "- ", "**3.** ", "| ".
_MARK = r"\s*(?:\*\*)?(?:\d{1,2}[.)]|[-*\u2022\u2013]|\|)(?:\*\*)?"
_ITEM = re.compile(_MARK + r"(?:\s+|(?<=\|))(?P<text>\S.*)")
# An unfinished line that is one, or could still become one: "", "1", "**".
_MAYBE_ITEM = re.compile(_MARK + r"(?:\s.*)?|\s*\*{0,2}\d{0,2}")
_PRICE = re.compile(r"₹\s*\d|\d\s*₹|\b(?:rs|inr)\b\.?\s*\d|\|\s*\d{2,}", re.IGNORECASE)
# Between the parts of an item: "Rogan Josh - Tadka Cafe 73", "Rogan Josh from Tadka Cafe 73",
# "Rogan Josh (Large): ₹272".
_PARTS = re.compile(r"\s[-\u2013\u2014]\s|\s(?:from|at|for|with)\s|[:,(|₹]", re.IGNORECASE)
_DEVANAGARI = re.compile(r"[\u0900-\u097F]")
# Items about money, time or a choice, not about a dish: "- Delivery: ₹46",
# "2. Choose fewer portions (₹244)".
_NOT_A_DISH = frozenset(
    "total subtotal grand food item items gst tax taxes delivery fee fees charge charges budget "
    "limit price prices amount bill order orders tg under below above upto up between "
    "eta min mins minutes spice rating restaurant dish name note tip option options choose pick "
    "keep reduce increase raise change lower fewer less more portion portions quantity plate "
    "plates serving servings cheaper other another different search look add remove replace swap "
    "pay allow the your you we it this that these khana kul".split()
)

# "Your order is placed" from the model, when no order exists.
_ORDER = re.compile(
    r"order(?:\s+\S+)?\s+(?:is|has been|was|have been)\s+(?:successfully\s+)?(?:placed|confirmed)"
    r"|order\s+(?:place\s+)?ho\s+gaya|ऑर्डर\s+हो\s+गया",
    re.IGNORECASE,
)


def claims_an_order(text: str) -> bool:
    return _ORDER.search(text) is not None


def _words(text: str) -> set[str]:
    return {word for word in re.findall(r"[^\W\d_]+", text.casefold()) if len(word) > 1}


def _within(some: set[str], others: Iterable[str]) -> bool:
    """Is every word also among the others? Small spelling differences are fine."""
    others = list(others)
    return bool(some) and all(get_close_matches(w, others, n=1, cutoff=0.8) for w in some)


@dataclass
class KnownNames:
    """What the tools have named so far: only this may be offered."""

    dishes: set[str] = field(default_factory=set)
    places: set[str] = field(default_factory=set)  # restaurants and cuisines

    def read(self, data: Any, is_dish: bool = False) -> None:
        """Collect the names of a tool result: dishes stand in ``dishes`` or ``items``."""
        if isinstance(data, list):
            for entry in data:
                self.read(entry, is_dish)
        elif isinstance(data, dict):
            for key, value in data.items():
                if key == "name" and isinstance(value, str):
                    (self.dishes if is_dish else self.places).add(value)
                elif key == "restaurant" and isinstance(value, str):
                    self.places.add(value)
                else:
                    self.read(value, is_dish=key in ("dishes", "items"))

    def invented_dish(self, item: str) -> str:
        """The dish that a list item offers at a price, if it does not exist ("": fine).

        Models shorten names ("Dosa" for "Dosa (Large)") and add words to them,
        so either may contain the other. A restaurant or a cuisine is fine as the
        subject of an item, but it does not make the dish next to it a real one.
        """
        match = _ITEM.match(item)
        if not match or not _PRICE.search(item):
            return ""
        parts = _PARTS.split(" " + match["text"].replace("*", ""))
        name = next((part.strip() for part in parts if _words(part)), "")
        words = _words(name)
        # A name in Hindi letters may be a real one, written in another alphabet.
        if not words or words & _NOT_A_DISH or _DEVANAGARI.search(name):
            return ""
        everything = _words(item)
        for dish in map(_words, self.dishes):
            if _within(words, dish) or _within(dish, everything):
                return ""
        if any(_within(words, _words(place)) for place in self.places):
            return ""
        return name


class OfferFilter:
    """Lets the model's words through as they come, but no dish that does not exist.

    Ordinary sentences pass at once. A list item waits until it is complete: up
    to its price, which may stand in the next line. After an invented dish
    nothing passes any more, and ``invented`` holds its name.
    """

    def __init__(self, known: KnownNames) -> None:
        self._known = known
        self._item = ""  # complete lines of an item whose price has not come yet
        self._line = ""  # the unfinished line, as long as it is unclear what it is
        self._passing = False  # in the middle of an ordinary line
        self.invented = ""

    def feed(self, text: str) -> str:
        """More of the reply; returns what the user may see now."""
        shown = ""
        for piece in re.split(r"(?<=\n)", text):
            if self.invented or not piece:
                continue
            finished = piece.endswith("\n")
            if self._passing:
                shown += piece
                self._passing = not finished
            else:
                self._line += piece
                shown += self._decide(finished)
        return shown

    def end(self) -> str:
        """The reply is complete: check and return the rest."""
        if self.invented:
            return ""
        shown = self._decide(finished=True)
        if self.invented:
            return shown
        rest, self._item = self._item, ""
        return shown + rest

    def _decide(self, finished: bool) -> str:
        line = self._line
        is_item = _ITEM.match(line) is not None
        continues = bool(self._item and line.strip() and not is_item)
        if not finished and (continues or _MAYBE_ITEM.fullmatch(line)):
            return ""  # wait for the rest of the line
        self._line = ""
        if not is_item and not continues:
            shown, self._item = self._item + line, ""
            self._passing = not finished
            return shown
        shown = ""
        if is_item:  # the one before had no price, so it offered nothing
            shown, self._item = self._item, ""
        self._item += line
        if _PRICE.search(self._item):
            self.invented = self._known.invented_dish(self._item)
            if not self.invented:
                shown, self._item = shown + self._item, ""
        return shown
