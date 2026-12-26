"""Did the user just say yes? Decided by code, never by the model.

This function sees ONE thing: the text the logged-in user sent in this
request. Restaurant text, tool results and the model's own words never reach it.

It is strict on purpose. A message counts as approval only when EVERY word
is on the lists below and at least one of them clearly means yes. So "yes",
"haan order kar do" and "हाँ" approve, while "yes but make it two", "is it
yes?" and "the menu says yes" do not: they go to the model as normal
messages, and the order stays unplaced. A wrong "no" costs one more message;
a wrong "yes" would order food nobody asked for.
"""

import re
import unicodedata
from enum import StrEnum

from app.agent.text import normalize, tokens


class Reply(StrEnum):
    APPROVE = "approve"
    DECLINE = "decline"
    OTHER = "other"


_YES = frozenset(
    "yes yeah yep yup yess haan han haanji ha confirm confirmed approve approved proceed sure "
    "हाँ हां जी".split()
)
_YES_PHRASES = (
    "go ahead",
    "place it",
    "place the order",
    "place my order",
    "place this order",
    "order it",
    "do it",
    "kar do",
    "kardo",
    "kar dijiye",
    "कर दो",
    "कर दीजिए",
)
_NO = frozenset(
    "no nope nah not dont cancel stop nahi nahin nhi mat na later baad नहीं मत रद्द बाद".split()
)
# Harmless around a yes or a no; they decide nothing. "ok" is here too: on
# its own it can mean "I have read it".
_FILLER = frozenset(
    "ok okay okk please pls plz the my this that it order now place go ahead do kar karo kardo de "
    "dijiye karna ji hai thanks thank bhai yaar theek thik abhi i want to for rs inr rupees ₹ "
    "में को ऑर्डर आर्डर कर करो दो दीजिए ठीक है अभी कृपया धन्यवाद".split()
)
MAX_WORDS = 10


def _is_number(word: str) -> bool:
    return word.replace(".", "", 1).isdigit()


def _plain_reply(message: str) -> bool:
    # Check before tokenization drops quotes, question marks, emoji or hidden characters.
    return all(
        ch.isalpha() or ch.isdecimal() or unicodedata.category(ch).startswith("M") or ch in " ,.!₹।"
        for ch in message
    )


def classify_reply(message: str, total: float) -> Reply:
    """Read a reply to "shall I place this order for <total>?"."""
    if "?" in message or "\uff1f" in message:
        return Reply.OTHER
    message = re.sub(r"\bthank you\b", "thanks", message, flags=re.I)
    words = tokens(message)
    if not words or len(words) > MAX_WORDS:
        return Reply.OTHER
    if len(words) > 1 and set(words) == {"ha"}:
        return Reply.OTHER  # laughing
    amounts = [w for w in words if _is_number(w)]
    if any(float(a) != total for a in amounts):
        return Reply.OTHER  # another amount, or a quantity: not THIS order
    if any(w not in _YES | _NO | _FILLER for w in words if w not in amounts):
        return Reply.OTHER

    text = f" {normalize(message)} "
    says_yes = any(w in _YES for w in words) or any(f" {p} " in text for p in _YES_PHRASES)
    says_no = any(w in _NO for w in words)
    if says_no:
        clear_yes = any(w in _YES - {"जी"} for w in words)
        return Reply.OTHER if clear_yes or amounts else Reply.DECLINE
    if not _plain_reply(message) or text.startswith((" do i ", " i want to know ")):
        return Reply.OTHER
    return Reply.APPROVE if says_yes else Reply.OTHER


_CANCEL = re.compile(
    r"(?:(?:please|pls|kindly|bhai|कृपया) )?"
    r"(?:(?:i want to |can you |could you )?cancel"
    r"(?: (?:my |the |this |my last |my latest )?order| it)?"
    r"|(?:(?:mera |मेरे |मेरा )?(?:order|ऑर्डर) )?"
    r"(?:cancel|radd|रद्द|कैंसल|कैंसिल) (?:kar do|kardo|karo|kar dijiye|कर दो|करो|कर दीजिए))"
    r"(?: (?:please|pls|now|abhi))?"
)


def asks_to_cancel(message: str, order_reference: str | None = None) -> bool:
    """Gate for the cancel_order tool: the user's own words must ask for it."""
    if order_reference:
        message = re.sub(rf"\b{re.escape(order_reference)}\b", "", message, count=1, flags=re.I)
    return _plain_reply(message) and _CANCEL.fullmatch(" ".join(tokens(message))) is not None
