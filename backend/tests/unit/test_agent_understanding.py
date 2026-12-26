"""What code reads from the user's own words: approval, cancellation, limits."""

import pytest

from app.agent.approval import Reply, asks_to_cancel, classify_reply
from app.agent.constraints import (
    LimitError,
    RequestLimits,
    SetRequestLimitsArgs,
    change_limits,
    read_limits,
    tighten_search,
)
from app.agent.text import detect_language
from app.domain.dietary import Diet


@pytest.mark.parametrize(
    "message",
    ["yes", "Yes!", "yes please", "yes, go ahead", "confirm", "haan", "haan ji", "haan kar do",
     "हाँ", "हां", "हाँ कर दो"],
)  # fmt: skip
def test_clear_yes(message: str) -> None:
    assert classify_reply(message, 298.0) is Reply.APPROVE


@pytest.mark.parametrize("message", ["no", "No thanks", "nahi", "mat karo", "नहीं", "don't"])
def test_clear_no(message: str) -> None:
    assert classify_reply(message, 298.0) is Reply.DECLINE


@pytest.mark.parametrize(
    "message",
    ["", "ok", "yes?", "yes but no onions", "yes make it two", "not yes", "yesterday",
     "say yes", "yes 500", "is it veg?", "yes\u200bno", "yes and cancel the other one"],
)  # fmt: skip
def test_anything_else_is_not_approval(message: str) -> None:
    assert classify_reply(message, 298.0) is not Reply.APPROVE


def test_only_the_exact_total_may_accompany_a_yes() -> None:
    assert classify_reply("yes 298", 298.0) is Reply.APPROVE
    assert classify_reply("yes 299", 298.0) is not Reply.APPROVE


def test_asking_to_cancel() -> None:
    assert asks_to_cancel("please cancel my order")
    assert asks_to_cancel("order cancel kar do")
    assert not asks_to_cancel("where is my order?")
    assert asks_to_cancel("मेरा ऑर्डर रद्द कर दो")
    assert asks_to_cancel("Cancel order TG-12345678", "TG-12345678")
    assert not asks_to_cancel("Cancel order TG-12345678", "TG-87654321")
    assert not asks_to_cancel("cancel my order if it is late")
    assert not asks_to_cancel('"cancel"')


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("something spicy under 300", {"max_total": 300}),
        ("₹1,500 budget", {"max_total": 1500}),
        ("300 ke andar kuch", {"max_total": 300}),
        ("300 से कम में", {"max_total": 300}),
        ("in 30 minutes please", {"max_eta_minutes": 30}),
        ("within half an hour", {"max_eta_minutes": 30}),
        ("no peanuts", {"allergens": ["peanut"]}),
        ("I'm allergic to milk and nuts", {"allergens": ["dairy", "peanut", "tree_nut"]}),
        ("pure veg biryani", {"diet": Diet.VEG}),
        ("jain thali", {"diet": Diet.JAIN}),
        ("two masala dosas", {}),
        ("spice level 3", {}),
        ("non-veg is fine", {}),
    ],
)
def test_limits_in_a_message(message: str, expected: dict) -> None:
    found = read_limits(message, RequestLimits()).model_dump(exclude_none=True)
    if not found["allergens"]:
        del found["allergens"]
    assert found == expected


def test_limits_stay_when_a_message_does_not_mention_them() -> None:
    limits = read_limits("under 300, no peanuts, 30 minutes", RequestLimits())
    assert read_limits("make it two", limits) == limits


def test_tightening_is_free_but_loosening_needs_the_users_words() -> None:
    limits = RequestLimits(max_total=300, allergens=["peanut"])
    tighter = change_limits(SetRequestLimitsArgs(max_total=200), limits, "200 will do")
    assert tighter.max_total == 200
    with pytest.raises(LimitError):
        change_limits(SetRequestLimitsArgs(max_total=500), limits, "hmm")
    assert change_limits(SetRequestLimitsArgs(max_total=500), limits, "500 is ok").max_total == 500


def test_search_arguments_only_get_stricter() -> None:
    limits = RequestLimits(max_total=300, max_eta_minutes=30, diet="veg", allergens=["peanut"])
    loose = tighten_search({"max_total": 900, "diet": "nonveg", "max_eta_minutes": 90}, limits)
    assert (loose["max_total"], loose["diet"], loose["max_eta_minutes"]) == (300, "veg", 30)
    strict = tighten_search({"max_total": 100, "diet": "jain", "max_eta_minutes": 10}, limits)
    assert (strict["max_total"], strict["diet"], strict["max_eta_minutes"]) == (100, "jain", 10)


@pytest.mark.parametrize(
    ("message", "earlier", "accepted"),
    [
        ("around 400 for all of it", "", True),
        ("teen sau tak chalega", "", True),  # 300 in words: the model converts it
        ("in half an hour or so", "", True),
        ("you choose", "my budget is roughly 400", True),
        ("you choose", "", False),
        ("order 10 paneer rolls", "", False),  # the model divided a budget by ten
    ],
)
def test_a_number_the_user_never_said_is_no_limit(
    message: str, earlier: str, accepted: bool
) -> None:
    change = SetRequestLimitsArgs(max_total=400)
    if accepted:
        assert change_limits(change, RequestLimits(), message, earlier).max_total == 400
    else:
        with pytest.raises(LimitError) as refused:
            change_limits(change, RequestLimits(), message, earlier)
        assert refused.value.code == "limit_not_stated"


@pytest.mark.parametrize(
    ("message", "language"),
    [("I want a dosa", "en"), ("mujhe dosa chahiye", "hinglish"), ("मुझे डोसा चाहिए", "hi")],
)
def test_language(message: str, language: str) -> None:
    assert detect_language(message, "en") == language


def test_a_short_neutral_reply_keeps_the_language() -> None:
    assert detect_language("2", "hinglish") == "hinglish"
