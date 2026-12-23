"""The only module that talks to the AI provider (Groq, D-062).

Groq's API has the widely used "chat completions" format: JSON over HTTPS,
answers streamed as Server-Sent Events. We call it with the HTTP client the
project already has.

Manual tool calling: the model gets tool DEFINITIONS and can only ask for a
call. The orchestrator decides whether it runs.

Reliability (D-068). Asking a model changes nothing on our side, so a failed
request may be repeated. ``GroqLlm.stream`` does that at most MAX_ATTEMPTS
times, waits as long as Groq asks it to, and uses the next model of GROQ_MODEL
when the first one is at its limit or out of order. Once a part of the answer
has been passed on, nothing is repeated: the user would read it twice.

The API key stays in this process. There is no mock mode: without a key the
agent endpoints answer 503. Tests replace the ``Llm`` object instead.
"""

import asyncio
import json
import logging
import random
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx2

from app.agent.text import plain_characters
from app.core.config import Settings
from app.core.errors import AppError

logger = logging.getLogger(__name__)

GROQ_URL = "https://api.groq.com/openai/v1"
# Also counted by Groq against the tokens-per-minute limit, so keep it modest.
MAX_OUTPUT_TOKENS = 700
# For one question to the model, over all models together.
MAX_ATTEMPTS = 4
# After a technical failure: about 0.5, 1, then 2 seconds.
BACKOFF_SECONDS = 0.5
# Groq's own advice: these may work a moment later.
_TRANSIENT_STATUS = frozenset({408, 498, 500, 502, 503, 504})

# One message: {"role": "user" | "assistant" | "tool", "content": ..., ...}
Message = dict[str, Any]


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str
    parameters: dict[str, Any]


@dataclass(frozen=True)
class ToolCall:
    """What the model ASKS for. Unchecked."""

    id: str
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class Chunk:
    """A piece of the answer. The model's reasoning has no field here."""

    text: str = ""
    calls: list[ToolCall] = field(default_factory=list)
    finish: str | None = None  # stop | tool_calls | length | invalid_call
    # Sent once, at the end of an answer: who answered, and what it used.
    model: str = ""
    input_tokens: int = 0
    cached_tokens: int = 0  # the part of input_tokens Groq still had in its cache
    output_tokens: int = 0
    # Time lost to Groq's limits and to failed attempts, as it happens.
    waited_seconds: float = 0.0


class LlmError(Exception):
    """A model failure, reduced to a code. Never carries the provider's text."""

    def __init__(self, code: str, wait_seconds: float | None = None) -> None:
        super().__init__(code)
        self.code = code  # llm_rate_limited | llm_timeout | llm_unavailable
        self.wait_seconds = wait_seconds  # llm_rate_limited: when it makes sense to try again


class _LimitedError(Exception):
    """This model is at a limit. Groq says when to come back."""

    def __init__(self, wait_seconds: float) -> None:
        self.wait_seconds = wait_seconds


class _TransientError(Exception):
    """A technical failure. The same request may work a moment later."""

    def __init__(self, code: str = "llm_unavailable") -> None:
        self.code = code


class _RefusedError(Exception):
    """This model will not answer this request, however often we ask."""

    def __init__(self, code: str = "llm_unavailable") -> None:
        self.code = code


class AgentNotConfiguredError(AppError):
    status_code = 503
    code = "agent_not_configured"

    def __init__(self) -> None:
        super().__init__("The ordering assistant is not configured on this server.")


class Llm(Protocol):
    def stream(
        self,
        *,
        system: str,
        messages: list[Message],
        tools: list[ToolDefinition],
        allow_tools: bool,
    ) -> AsyncIterator[Chunk]: ...


class GroqLlm:
    def __init__(self, settings: Settings, http_client: httpx2.AsyncClient | None = None) -> None:
        self._models = settings.groq_models
        self._headers = {"Authorization": f"Bearer {settings.groq_api_key.get_secret_value()}"}
        self._max_wait = settings.agent_llm_max_wait_seconds
        self._http = http_client or httpx2.AsyncClient(timeout=settings.agent_llm_timeout_seconds)
        # model -> when it may be asked again. Shared by all users, like the
        # limits themselves, so nobody asks a model that is known to be busy.
        self._paused_until: dict[str, float] = {}

    async def stream(
        self,
        *,
        system: str,
        messages: list[Message],
        tools: list[ToolDefinition],
        allow_tools: bool,
    ) -> AsyncIterator[Chunk]:
        body = _body(system, messages, tools, allow_tools)
        models = list(self._models)
        error = LlmError("llm_unavailable")
        for attempt in range(MAX_ATTEMPTS):
            model, wait = self._next(models)
            if wait > self._max_wait:
                raise LlmError("llm_rate_limited", wait)
            if wait:
                began = time.monotonic()
                await asyncio.sleep(wait)
                # Measured, not assumed: a computer that goes to sleep waits longer.
                yield Chunk(waited_seconds=time.monotonic() - began)
            answering = False
            try:
                async for chunk in self._request({**body, "model": model, **_reasoning(model)}):
                    answering = True
                    yield chunk
                return
            except _LimitedError as limit:
                logger.warning(
                    "Groq rate limit", extra={"model": model, "wait_seconds": limit.wait_seconds}
                )
                self._pause(model, limit.wait_seconds)
                error = LlmError("llm_rate_limited", limit.wait_seconds)
            except _TransientError as failure:
                self._pause(model, _backoff(attempt))
                error = LlmError(failure.code)
            except _RefusedError as refusal:
                models.remove(model)
                error = LlmError(refusal.code)
            if answering or not models:
                break
        raise error

    def _next(self, models: list[str]) -> tuple[str, float]:
        """The first model that may be asked now, or else the one that may be
        asked soonest, and the seconds until then."""
        now = time.monotonic()
        waits = {m: max(0.0, self._paused_until.get(m, 0.0) - now) for m in models}
        model = min(models, key=waits.__getitem__)
        return model, waits[model]

    def _pause(self, model: str, seconds: float) -> None:
        self._paused_until[model] = time.monotonic() + seconds

    async def _request(self, body: dict[str, Any]) -> AsyncIterator[Chunk]:
        """One attempt."""
        try:
            async with self._http.stream(
                "POST", f"{GROQ_URL}/chat/completions", json=body, headers=self._headers
            ) as response:
                if response.is_error:
                    await response.aread()
                    error = _json(response.text).get("error")
                    yield _failure(response.status_code, error, response.headers.get("retry-after"))
                    return
                async for chunk in _read(response, body["model"]):
                    yield chunk
        except httpx2.TimeoutException:
            logger.warning("Groq did not answer in time")
            raise _TransientError("llm_timeout") from None
        except httpx2.HTTPError as exc:
            logger.warning("Groq connection failed", extra={"error_type": type(exc).__name__})
            raise _TransientError from None

    async def aclose(self) -> None:
        await self._http.aclose()


def _backoff(attempt: int) -> float:
    """Longer after each failure, and a little random, so that requests which
    failed together do not all come back together."""
    return BACKOFF_SECONDS * 2**attempt * random.uniform(0.75, 1.25)  # noqa: S311 - no secret


def _body(
    system: str, messages: list[Message], tools: list[ToolDefinition], allow_tools: bool
) -> dict[str, Any]:
    """The request, except for what depends on the model.

    What never changes (instructions, tools) comes first: Groq can then take it
    from its cache, for the models that have one.
    """
    return {
        "messages": [{"role": "system", "content": system}, *messages],
        "tools": [
            {
                "type": "function",
                "function": {
                    "name": t.name,
                    "description": t.description,
                    "parameters": t.parameters,
                },
            }
            for t in tools
        ],
        "tool_choice": "auto" if allow_tools else "none",
        "max_completion_tokens": MAX_OUTPUT_TOKENS,
        "temperature": 0.2,  # ordering needs steady answers, not creative ones
        "stream": True,
        "stream_options": {"include_usage": True},
    }


def _reasoning(model: str) -> dict[str, str]:
    """As little as possible: it costs tokens, and it is never shown anyway."""
    if model.startswith("qwen/"):
        return {"reasoning_effort": "none"}
    if model.startswith("openai/gpt-oss"):
        return {"reasoning_effort": "low"}  # these models cannot switch it off
    return {}


async def _read(response: httpx2.Response, model: str) -> AsyncIterator[Chunk]:
    """A streamed answer: text as it comes, complete tool calls at the end."""
    calls: dict[int, dict[str, str]] = {}
    usage: dict[str, Any] = {}
    finished = False
    async for line in response.aiter_lines():
        if not line.startswith("data:") or line.endswith("[DONE]"):
            continue
        data = _json(line.removeprefix("data:"))
        if data.get("error"):
            yield _failure(response.status_code, data["error"])
            return
        usage = data.get("usage") or usage  # may be sent twice: keep one
        for choice in data.get("choices") or []:
            delta = choice.get("delta") or {}
            # delta["reasoning"], if any, is dropped here on purpose.
            if delta.get("content"):
                yield Chunk(text=plain_characters(delta["content"]))
            _collect(calls, delta.get("tool_calls") or [])
            if choice.get("finish_reason"):
                finished = True
                yield Chunk(finish=choice["finish_reason"])
    if not finished:
        # Cut off. A tool call may be missing its end, so none of them is used.
        logger.warning("Groq's answer broke off")
        raise _TransientError
    yield Chunk(
        model=model,
        input_tokens=usage.get("prompt_tokens") or 0,
        cached_tokens=(usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0,
        output_tokens=usage.get("completion_tokens") or 0,
    )
    if calls:
        yield Chunk(calls=[_tool_call(calls[i], i) for i in sorted(calls)])


def _collect(calls: dict[int, dict[str, str]], deltas: list[dict[str, Any]]) -> None:
    """A tool call may arrive in pieces; put them together by index."""
    for delta in deltas:
        call = calls.setdefault(delta.get("index") or 0, {"id": "", "name": "", "arguments": ""})
        function = delta.get("function") or {}
        call["id"] = delta.get("id") or call["id"]
        call["name"] = function.get("name") or call["name"]
        call["arguments"] += function.get("arguments") or ""


def _tool_call(raw: dict[str, str], index: int) -> ToolCall:
    try:
        arguments = json.loads(plain_characters(raw["arguments"]) or "{}")
        if arguments is None:
            arguments = {}
    except ValueError:
        arguments = None
    if not isinstance(arguments, dict):
        # Our strict validation refuses this and tells the model why.
        arguments = {"arguments_were_not_a_json_object": True}
    return ToolCall(raw["id"] or f"call_{index}", raw["name"], arguments)


def _failure(status: int, error: Any, retry_after: str | None = None) -> Chunk:
    """What a failed request means for us.

    The code and status only are logged: the message may quote the request.
    """
    code = error.get("code") if isinstance(error, dict) else None
    logger.warning("Groq request failed", extra={"http_code": status, "error_code": code})
    if code == "tool_use_failed":
        return Chunk(finish="invalid_call")  # a garbled tool call: worth asking again
    if status == 429:
        raise _LimitedError(_seconds(retry_after))
    if status == 401:
        raise LlmError("llm_unavailable")  # the key is wrong, for every model
    if code == "rate_limit_exceeded":  # larger than this model accepts at all
        raise _RefusedError("llm_rate_limited")
    if status in _TRANSIENT_STATUS or status < 400:  # below 400: it failed while answering
        raise _TransientError
    raise _RefusedError


def _json(text: str) -> dict[str, Any]:
    try:
        data = json.loads(text)
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _seconds(value: str | None) -> float:
    try:
        return max(1.0, float(value or 10))
    except ValueError:
        return 10.0


def build_llm(settings: Settings) -> GroqLlm | None:
    """None when no key is configured (the endpoints then say 503)."""
    if not settings.groq_api_key.get_secret_value() or not settings.groq_models:
        return None
    return GroqLlm(settings)
