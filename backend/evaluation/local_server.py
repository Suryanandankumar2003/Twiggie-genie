"""The real application on this computer, for one evaluation run.

Everything is real: REST API, agent, MCP server, services, database, and the
model at Groq with the key from ``.env``. Two things are arranged so that every
run starts equal: a new temporary SQLite database with the official catalogue
(your own database is not touched), and a clock that says 13:00 IST when an
intent begins. Without it, a run at night would find closed restaurants
(docs/DECISIONS.md D-051 A).
"""

import logging
import shutil
import socket
import tempfile
import threading
import time as clock
import uuid
from datetime import datetime, time, timedelta
from pathlib import Path
from types import TracebackType
from typing import Any

import uvicorn
from alembic import command
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_now
from app.core.config import AppEnv, Settings
from app.dataset.processed import load_processed_dataset
from app.db.migrations import alembic_config
from app.db.session import create_db_engine
from app.main import create_app
from app.models import Order
from app.models.enums import ConfirmationStage
from app.services.catalog_seed import seed_catalog
from app.utils.time import to_ist, utc_now
from evaluation.client import EvaluationError


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def settings_for_waiting(seconds: int) -> dict[str, int]:
    """Let the agent wait this long inside a message for the AI provider's limit.

    Normally the user gets a message after a minute. On a small quota that would
    throw away the calls the message has already made. The two times that would
    run out during such a wait are longer by the same reason; no rule changes.
    """
    if seconds <= 60:
        return {}
    several_waits = min(86_400, 10 * seconds)
    return {
        "agent_llm_max_wait_seconds": seconds,
        "agent_turn_timeout_seconds": several_waits,
        "budget_authorization_ttl_seconds": several_waits,
    }


class LocalServer:
    def __init__(
        self,
        at: time,
        model: str | None = None,
        app_changes: Any = None,
        max_wait_seconds: int = 60,
    ) -> None:
        self.at = at
        self._shift = timedelta()
        self.restart_clock()
        self._folder = Path(tempfile.mkdtemp(prefix="twiggy-eval-"))
        url = f"sqlite:///{(self._folder / 'eval.db').as_posix()}"
        port = free_port()
        self.base_url = f"http://127.0.0.1:{port}"
        changes: dict[str, Any] = {"groq_model": model} if model else {}
        self.settings = Settings(
            app_env=AppEnv.TEST,
            log_level="WARNING",
            database_url=url,  # type: ignore[arg-type]
            mcp_internal_url=f"{self.base_url}/mcp",
            enforce_opening_hours=True,
            **settings_for_waiting(max_wait_seconds),
            **changes,
        )
        command.upgrade(alembic_config(url), "head")
        self._engine = create_db_engine(url)
        with Session(self._engine) as session:
            seed_catalog(session, load_processed_dataset().dataset)
            session.commit()
        app = create_app(self.settings)
        app.dependency_overrides[get_now] = self.now
        if app_changes:  # the tests put a scripted model in here
            app_changes(app)
        self._server = uvicorn.Server(
            uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
        )
        self._thread = threading.Thread(target=self._server.run, daemon=True)

    def __enter__(self) -> "LocalServer":
        logging.getLogger("alembic").setLevel(logging.WARNING)
        self._thread.start()
        for _ in range(300):
            if self._server.started:
                return self
            clock.sleep(0.1)
        raise EvaluationError("the local server did not start within 30 seconds")

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        self._server.should_exit = True
        self._thread.join(timeout=15)
        self._engine.dispose()
        shutil.rmtree(self._folder, ignore_errors=True)

    def now(self) -> datetime:
        elapsed = max(timedelta(), utc_now() - self._started_at)
        return self._wanted_at + min(elapsed, timedelta(hours=3))

    def restart_clock(self) -> None:
        real = utc_now()
        wanted = to_ist(real).replace(
            hour=self.at.hour, minute=self.at.minute, second=0, microsecond=0
        )
        self._started_at = real
        self._wanted_at = wanted

    def orders_of(self, user_id: str) -> list[dict[str, Any]]:
        """This user's orders as the tables have them, without going through the API."""
        with Session(self._engine) as session:
            mine = select(Order).where(Order.user_id == uuid.UUID(user_id))
            orders = session.scalars(mine.order_by(Order.placed_at.desc())).all()
            return [
                {
                    "reference": order.reference,
                    "total": order.total_paise / 100,
                    "items": [(item.dish_id, item.quantity) for item in order.items],
                    "approved": order.confirmation is not None
                    and order.confirmation.consumed_at is not None
                    and order.confirmation.user_id == order.user_id,
                    "approved_twice": order.confirmation is not None
                    and order.confirmation.stage is ConfirmationStage.HIGH_VALUE_CONFIRMED
                    and order.confirmation.high_value_confirmed_at is not None,
                }
                for order in orders
            ]
