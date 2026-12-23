"""What the model may say about dishes and orders (app/agent/claims.py)."""

import pytest

from app.agent.claims import KnownNames, OfferFilter, claims_an_order

KNOWN = KnownNames(
    dishes={"Masala Dosa (Large)", "Rogan Josh", "Veg Biryani"},
    places={"Spice Route 7", "Biryani"},  # a restaurant and a cuisine
)


@pytest.mark.parametrize(
    "item",
    [
        "1. Masala Dosa (Large) - Spice Route 7, ₹120",
        "1. **Masala Dosa** \u2013 ₹120",  # shortened
        "2) 2 \u00d7 Masala Dosa: ₹240",
        "* 2 x Rogan Josh, Rs. 544",
        "- Spicy Rogan Josh for ₹272",  # with a word more
        "\u2022 Masala Dosas, INR 120",  # small differences in spelling
        "| Rogan Josh | 272 |",
        "| 1 | Rogan Josh | ₹272 |",
        "| Dish | Price |",
        # about a restaurant, a cuisine, money or a choice
        "1. Spice Route 7 - from ₹80",
        "- From Spice Route 7: ₹272",
        "1. Biryani - from ₹200",
        "- Delivery: ₹46",
        "- **Total: ₹383.05**",
        "- ETA 20 min, ₹350 in total",
        "2. Choose fewer portions (₹244)",
        "3. Keep the budget of ₹400",
        "- TG-AB12CD34: ₹383.05",
        # not an offer at all
        "1. Sushi",
        "Sushi costs ₹900 elsewhere.",
        "1.5 km away, ₹25 for the delivery",
        # not in our letters: cannot be compared
        "1. \u092e\u0938\u093e\u0932\u093e \u0921\u094b\u0938\u093e - ₹120",
    ],
)
def test_ordinary_lines_pass(item: str) -> None:
    assert KNOWN.invented_dish(item) == ""


@pytest.mark.parametrize(
    ("item", "name"),
    [
        (
            "1. **Chicken Tikka Masala** \u2013 Green Tiffin, ₹350, total ₹385",
            "Chicken Tikka Masala",
        ),
        # Neither a real cuisine nor a real restaurant makes the dish real.
        ("5. **Chicken Biryani** \u2013 Biryani House, ₹300", "Chicken Biryani"),
        ("- Paneer Lababdar from Spice Route 7, ₹240", "Paneer Lababdar"),
        ("4. Fish Fry (no shellfish): 310 ₹", "Fish Fry"),
        ("| Paneer Lababdar | 240 |", "Paneer Lababdar"),
        ("| 2 | Paneer Lababdar | ₹240 |", "Paneer Lababdar"),
        ("1. Paneer Lababdar\n   Spicy and rich.\n   ₹240", "Paneer Lababdar"),
    ],
)
def test_a_dish_that_does_not_exist_is_found(item: str, name: str) -> None:
    assert KNOWN.invented_dish(item) == name


REPLY = (
    "Here is what I found:\n\n"
    "1. **Rogan Josh** \u2013 ₹272\n"
    "2. Masala Dosa\n   ₹120\n\n"
    "Delivery is ₹25.\n"
    "- no price here\n"
)


def filtered(text: str, size: int) -> tuple[str, str]:
    offers = OfferFilter(KNOWN)
    pieces = [text[i : i + size] for i in range(0, len(text), size)]
    return "".join(map(offers.feed, pieces)) + offers.end(), offers.invented


@pytest.mark.parametrize("size", [1, 2, 3, 7, 1000])
def test_a_reply_passes_unchanged_in_pieces_of_any_size(size: int) -> None:
    for text in (REPLY, REPLY + "Which one?", REPLY + "3. Rogan Josh ₹272", "", "\n", "1", "- "):
        assert filtered(text, size) == (text, "")


@pytest.mark.parametrize("size", [1, 2, 3, 7, 1000])
def test_nothing_passes_from_an_invented_dish_on(size: int) -> None:
    for item in ("3. Dream Curry \u2013 ₹99", "3. Dream Curry\n   ₹99", "| Dream Curry | 99 |"):
        for rest in ("", "\n", "\n4. Rogan Josh ₹272\nWhich one?"):
            assert filtered(REPLY + item + rest, size) == (REPLY, "Dream Curry")


def test_sentences_are_not_held_back() -> None:
    offers = OfferFilter(KNOWN)
    assert offers.feed("I will ") == "I will "
    assert offers.feed("look.\n1. Rogan") == "look.\n"  # an item waits until it is complete
    assert offers.feed(" Josh, ₹272") == ""
    assert offers.feed("\n") == "1. Rogan Josh, ₹272\n"


def test_names_are_read_from_tool_results() -> None:
    known = KnownNames()
    known.read(
        {
            "restaurants": [{"name": "Dosa Hub", "dishes": [{"name": "Idli", "price": 90}]}],
            "alternatives": {"dishes": [{"name": "Vada", "restaurant": "Vada Point"}]},
        }
    )
    known.read({"restaurant": {"name": "Chaat Co"}, "items": [{"name": "Dabeli"}]})
    known.read({"orders": [{"restaurant": "Old Place", "total": 5}]})
    known.read({"restaurant": None, "items": []})
    assert known.dishes == {"Idli", "Vada", "Dabeli"}
    assert known.places == {"Dosa Hub", "Vada Point", "Chaat Co", "Old Place"}


def test_a_name_without_letters_does_not_make_every_dish_real() -> None:
    assert KnownNames(dishes={"65", "!"}).invented_dish("1. Dream Curry, ₹99") == "Dream Curry"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Your order has been placed!", True),
        ("Order TG-123 is confirmed.", True),
        ("Aapka order ho gaya", True),
        ("Shall I place this order?", False),
        ("I can place the order after your yes.", False),
    ],
)
def test_claims_about_an_order(text: str, expected: bool) -> None:
    assert claims_an_order(text) is expected
