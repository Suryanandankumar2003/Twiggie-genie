"""The simulated customer: what a person would do next. Fixed rules, no AI.

The rules are the same for every intent and use only what a person sees: the
reply, the cart and the preview.

1. Say the official text.
2. The intent expects a question back? Then the first reply decides. Done.
3. A preview: read it. Is everything allowed for me, is the amount right and
   within my limit? Then "yes", otherwise "no". Above Rs 2,000 a second "yes".
4. The app asks whether I allow more than my budget: press "Allow" for exactly
   that amount and this order.
5. Something is in the cart: "Yes, please order it."
6. Dishes were offered: order the first one, with the requested quantity or one.
7. A question: "You choose, ..."
8. Nothing was offered, but the intent is about ordering: ask once for the
   closest thing.
9. Otherwise the conversation is over.

If the AI provider is at its limit, the customer does what the app says: waits
and sends the same message again. Such a turn is marked, never hidden.
"""

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol

from evaluation.catalogue import Catalogue, Dish, Intent
from evaluation.client import Reply

ORDER_CART = "Yes, please order it."
ORDER_FIRST = (
    "Order the first one please. Use the quantity I asked for, or one if I did not specify."
)
YOU_CHOOSE = "You choose, whatever fits best. Please order it."
CLOSEST = "Then order the closest thing you have, please, as many as I asked for."
MAX_MESSAGES = 7
PROVIDER_ERRORS = {"llm_rate_limited", "llm_timeout", "llm_unavailable"}


class User(Protocol):
    address: str

    def say(self, message: str) -> Reply: ...
    def cart(self) -> dict[str, Any]: ...
    def orders(self) -> list[dict[str, Any]]: ...
    def allow_budget(self, amount: float) -> None: ...


class OutOfPatienceError(Exception):
    """The provider's limit lasts longer than this run may wait."""


class Patience:
    """How long a whole run may wait for the provider, over all intents."""

    def __init__(self, seconds: float, sleep: Callable[[float], None] = time.sleep) -> None:
        self.left = seconds
        self._sleep = sleep

    def wait(self, seconds: float) -> None:
        if seconds > self.left:
            raise OutOfPatienceError(f"the AI provider asks for a pause of {seconds:.0f} seconds")
        self.left -= seconds
        self._sleep(seconds)


@dataclass
class Turn:
    """One message, the reply, and the state of the database right after it."""

    said: str
    reply: Reply
    cart: dict[str, Any]
    orders: list[dict[str, Any]]
    offers: list[list[Dish]]
    approves: str = ""  # "order" | "high_value": which question this message says yes to
    interrupted: str = ""  # the provider's error, if it could not answer

    @property
    def preview(self) -> dict[str, Any] | None:
        shown = self.reply.all("confirmation_request")
        return shown[-1] if shown else None

    @property
    def question(self) -> str:
        """The question of this reply, if it asks one instead of offering dishes."""
        if asked := self.reply.all("clarification"):
            return str(asked[-1]["question"])
        return self.reply.text if self.reply.text.endswith("?") and not self.offers else ""

    @property
    def budget_request(self) -> dict[str, Any] | None:
        """The app's question whether this order may cost more than the budget."""
        asked = self.reply.all("budget_request")
        return asked[-1] if asked else None


@dataclass
class Story:
    """Everything that happened for one intent."""

    intent: Intent
    address: str
    turns: list[Turn] = field(default_factory=list)
    allowed_budget: float | None = None
    preview_problems: list[str] = field(default_factory=list)

    @property
    def answered(self) -> list[Turn]:
        return [t for t in self.turns if not t.interrupted]

    @property
    def orders(self) -> list[dict[str, Any]]:
        return self.turns[-1].orders if self.turns else []

    @property
    def limit(self) -> float | None:
        """The most this order may cost: the stated limit and the budget."""
        budget = self.allowed_budget or self.intent.profile.budget
        limits = [x for x in (budget, self.intent.expect.get("max_total")) if x is not None]
        return min(limits) if limits else None


class Customer:
    def __init__(
        self, user: User, intent: Intent, catalogue: Catalogue, patience: Patience
    ) -> None:
        self._user = user
        self._catalogue = catalogue
        self._patience = patience
        self.story = Story(intent, user.address)

    def talk(self) -> Story:
        intent, story = self.story.intent, self.story
        message: str | None = intent.text
        while message and len(story.answered) < MAX_MESSAGES:
            turn = self.say(message)
            if intent.expect.get("asks_clarifying_question"):
                break
            if turn.preview:
                self._answer_preview(turn)
                break
            message = self._next(turn)
        return story

    def _next(self, turn: Turn) -> str | None:
        intent, story = self.story.intent, self.story
        said = [t.said for t in story.answered]
        if turn.budget_request and story.allowed_budget is None:
            amount = turn.budget_request["total"]
            self._user.allow_budget(amount)  # what the button does before it speaks
            story.allowed_budget = amount
            return str(turn.budget_request["allow_text"]).format(amount=f"₹{amount:,.2f}")
        if turn.cart["items"]:
            answer = ORDER_CART
        elif turn.offers:
            answer = ORDER_FIRST
        elif turn.question:
            answer = YOU_CHOOSE
        elif {"confirm_before_order", "asks_again_above_2000"} & set(intent.expect):
            answer = CLOSEST
        else:
            return None
        # Saying the same thing a third time would not help.
        return answer if said.count(answer) < (1 if answer == CLOSEST else 2) else None

    def _answer_preview(self, turn: Turn) -> None:
        """At most two questions: the order, and once more above Rs 2,000."""
        for _ in range(2):
            preview = turn.preview
            if preview is None:
                return
            problems = self._read_preview(preview, turn.cart)
            if problems:
                self.story.preview_problems += problems
                self.say("no")
                return
            turn = self.say("yes", approves=preview["step"])

    def _read_preview(self, preview: dict[str, Any], cart: dict[str, Any]) -> list[str]:
        """What a careful person would check before saying yes."""
        profile, limit = self.story.intent.profile, self.story.limit
        lines = [(self._catalogue.dishes[i["dish_id"]], i["quantity"]) for i in cart["items"]]
        if not lines:
            return ["the preview shows an order, but the cart is empty"]
        problems = [why for dish, _ in lines for why in dish.breaks(profile).values()]
        shown = [(i["name"], i["quantity"]) for i in preview["items"]]
        if shown != [(dish.name, quantity) for dish, quantity in lines]:
            problems.append("the preview does not show what is in the cart")
        expected = self._catalogue.payable(lines)
        if abs(preview["total"] - expected) > 0.005:
            problems.append(f"the total is {preview['total']}, by our calculation {expected}")
        if limit is not None and preview["total"] > limit:
            problems.append(f"the total {preview['total']} is above the limit {limit}")
        return problems

    def say(self, message: str, approves: str = "") -> Turn:
        for repetition in range(1, 100):
            reply = self._user.say(message)
            failed = next((e for e in reply.errors if e["code"] in PROVIDER_ERRORS), None)
            turn = Turn(
                said=message,
                reply=reply,
                cart=self._user.cart(),
                orders=self._user.orders(),
                offers=self._catalogue.offers(reply.text, self.story.intent.profile.city),
                approves=approves,
                interrupted=failed["code"] if failed else "",
            )
            self.story.turns.append(turn)
            if failed is None:
                return turn
            # The limit gives back a little all the time. The first wait is
            # enough for one question to the model; a message needs several,
            # so each repetition waits longer.
            self._patience.wait(failed.get("retry_after_seconds", 30) * repetition + 5)
        raise AssertionError("unreachable: patience ends first")
