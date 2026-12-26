"""SSE snapshots of an order's append-only status timeline."""

import asyncio
import json
from collections.abc import AsyncIterator, Callable
from datetime import datetime

from app.core.config import Settings
from app.core.tokens import TokenError
from app.db.session import session_scope
from app.services import order_service
from app.services.auth_service import user_from_token

POLL_SECONDS = 3


def _snapshot(
    token: str, reference: str, settings: Settings, clock: Callable[[], datetime]
) -> dict | None:
    """Recheck the bearer token on every poll, including logout and expiry."""
    with session_scope() as session:
        try:
            user = user_from_token(session, token, settings)
        except TokenError:
            return None
        order = order_service.get_order(session, user, reference, clock())
        return order.model_dump(mode="json")


async def stream_order(
    token: str,
    reference: str,
    settings: Settings,
    last_event_id: int,
    clock: Callable[[], datetime],
) -> AsyncIterator[str]:
    cursor = last_event_id
    while True:
        snapshot = await asyncio.to_thread(_snapshot, token, reference, settings, clock)
        if snapshot is None:
            return
        count = len(snapshot["timeline"])
        if count > cursor:
            cursor = count
            yield f"id: {cursor}\nevent: order_status\ndata: {json.dumps(snapshot)}\n\n"
        else:
            yield ": keep-alive\n\n"
        if snapshot["is_terminal"]:
            return
        await asyncio.sleep(POLL_SECONDS)
