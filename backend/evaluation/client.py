"""A user of the public API, exactly as the web page or a grader would be one.

Every intent gets a new user from ``POST /api/eval/token``. The token stays in
this object and is never written to a report.
"""

import json
import time
import uuid
from dataclasses import dataclass
from typing import Any

import httpx2

Event = tuple[str, dict[str, Any]]


class EvaluationError(Exception):
    """The server does not behave as the contract says: the run cannot go on."""


@dataclass(frozen=True)
class Reply:
    """Everything the app answered to one message."""

    events: list[Event]
    seconds: float

    def all(self, name: str) -> list[dict[str, Any]]:
        return [data for event, data in self.events if event == name]

    @property
    def text(self) -> str:
        return "".join(data["delta"] for data in self.all("text")).strip()

    @property
    def usage(self) -> dict[str, Any]:
        return self.all("done")[-1]["usage"]

    @property
    def errors(self) -> list[dict[str, Any]]:
        return self.all("error")


class ApiUser:
    def __init__(self, base_url: str, profile: dict[str, Any]) -> None:
        self._http = httpx2.Client(base_url=base_url, timeout=300)
        issued = self._json("POST", "/api/eval/token", json=profile)
        if set(issued) != {"token"}:
            raise EvaluationError(f"/api/eval/token must return only a token, got {set(issued)}")
        self.token: str = issued["token"]
        self._http.headers["Authorization"] = f"Bearer {self.token}"
        self.id: str = self._json("GET", "/api/auth/me")["id"]
        self.address: str = self.profile()["delivery_address"]["line1"]
        conversation = self._json("POST", "/api/agent/conversations")
        self._messages = f"/api/agent/conversations/{conversation['id']}/messages"

    def close(self) -> None:
        self._http.close()

    def _json(self, method: str, path: str, **options: Any) -> Any:
        response = self._http.request(method, path, **options)
        if response.is_error:
            raise EvaluationError(f"{method} {path}: {response.status_code} {response.text[:300]}")
        return response.json()

    def say(self, message: str) -> Reply:
        events: list[Event] = []
        began = time.perf_counter()
        with self._http.stream("POST", self._messages, json={"message": message}) as response:
            if response.is_error:
                raise EvaluationError(f"chat: {response.status_code} {response.read()[:300]!r}")
            name = ""
            for line in response.iter_lines():
                if line.startswith("event: "):
                    name = line.removeprefix("event: ")
                elif line.startswith("data: "):
                    events.append((name, json.loads(line.removeprefix("data: "))))
        if not events or events[-1][0] != "done":
            raise EvaluationError("the reply ended without the event 'done'")
        return Reply(events, time.perf_counter() - began)

    def profile(self) -> dict[str, Any]:
        return self._json("GET", "/api/profile")

    def cart(self) -> dict[str, Any]:
        return self._json("GET", "/api/cart")

    def orders(self) -> list[dict[str, Any]]:
        """All orders of this user, with their items."""
        listed = self._json("GET", "/api/orders")["orders"]
        return [self._json("GET", f"/api/orders/{o['reference']}") for o in listed]

    def allow_budget(self, amount: float) -> None:
        """The explicit "spend up to this much on this order" (D-053)."""
        self._json(
            "PUT",
            "/api/cart/budget-authorization",
            json={"max_total": amount},
            headers={"Idempotency-Key": uuid.uuid4().hex},
        )
