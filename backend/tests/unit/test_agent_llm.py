"""The Groq adapter, with only the network faked."""

import asyncio
import json
from collections.abc import Callable, Iterator
from typing import Any

import httpx2
import pytest

from app.agent import llm as llm_module
from app.agent.llm import Chunk, GroqLlm, LlmError, ToolCall, ToolDefinition, build_llm
from app.core.config import Settings

KEY = "test-key-that-must-not-leak"
Handler = Callable[[httpx2.Request], httpx2.Response]


@pytest.fixture
def settings(make_settings: Callable[..., Settings]) -> Settings:
    return make_settings(groq_api_key=KEY, groq_model="qwen/test")


@pytest.fixture(autouse=True)
def waits(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Record the waits instead of waiting. The clock moves on by the same time."""
    seen: list[float] = []

    async def sleep(seconds: float) -> None:
        seen.append(seconds)

    monkeypatch.setattr(llm_module.asyncio, "sleep", sleep)
    monkeypatch.setattr(llm_module.time, "monotonic", lambda: 1000.0 + sum(seen))
    return seen


def _run(
    settings: Settings, handler: Handler, allow_tools: bool = True, questions: int = 1
) -> list[Chunk]:
    async def go() -> list[Chunk]:
        async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler)) as http:
            llm = GroqLlm(settings, http)
            chunks = []
            for _ in range(questions):
                stream = llm.stream(
                    system="Be kind.",
                    messages=[{"role": "user", "content": "hi"}],
                    tools=[ToolDefinition("view_cart", "Show it", {"type": "object"})],
                    allow_tools=allow_tools,
                )
                chunks += [chunk async for chunk in stream]
            return chunks

    return asyncio.run(go())


class Provider:
    """Answers from a list, per model, and notes which model was asked."""

    def __init__(self, **answers: list[httpx2.Response | Exception]) -> None:
        self.answers: dict[str, Iterator[httpx2.Response | Exception]] = {
            model: iter(replies) for model, replies in answers.items()
        }
        self.asked: list[str] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        model = json.loads(request.content)["model"]
        self.asked.append(model)
        answer = next(self.answers[model])
        if isinstance(answer, Exception):
            raise answer
        return answer


def _sse(*events: dict[str, Any]) -> httpx2.Response:
    body = "".join(f"data: {json.dumps(e)}\n\n" for e in events) + "data: [DONE]\n\n"
    return httpx2.Response(200, text=body, headers={"content-type": "text/event-stream"})


def _delta(finish: str | None = None, **delta: Any) -> dict[str, Any]:
    return {"choices": [{"index": 0, "delta": delta, "finish_reason": finish}]}


def _call(arguments: str, **rest: Any) -> dict[str, Any]:
    return {"index": 0, "function": {"arguments": arguments, **rest}}


def test_request_and_streamed_reply(settings: Settings) -> None:
    seen: list[httpx2.Request] = []
    usage = {
        "prompt_tokens": 7,
        "completion_tokens": 3,
        "prompt_tokens_details": {"cached_tokens": 5},
    }

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return _sse(
            _delta(role="assistant", reasoning="SECRET REASONING"),
            _delta(content="One "),
            _delta(content="moment"),
            _delta(tool_calls=[{**_call('{"quan', name="view_cart"), "id": "c1"}]),
            _delta(tool_calls=[_call('tity": 2}')]),
            {**_delta("tool_calls"), "usage": usage},
            {"choices": [], "usage": usage},
        )

    chunks = _run(settings, handler)
    [request] = seen
    assert str(request.url) == "https://api.groq.com/openai/v1/chat/completions"
    assert request.headers["authorization"] == f"Bearer {KEY}"
    body = json.loads(request.content)
    assert body["model"] == "qwen/test"
    assert body["messages"][0] == {"role": "system", "content": "Be kind."}
    assert body["tools"][0]["function"]["name"] == "view_cart"
    assert body["tool_choice"] == "auto"

    assert "".join(c.text for c in chunks) == "One moment"
    assert "SECRET" not in str(chunks)
    assert [c for chunk in chunks for c in chunk.calls] == [
        ToolCall("c1", "view_cart", {"quantity": 2})
    ]
    assert [
        (c.model, c.input_tokens, c.cached_tokens, c.output_tokens) for c in chunks if c.model
    ] == [("qwen/test", 7, 5, 3)]


def test_special_spaces_and_hyphens_become_ordinary_ones(settings: Settings) -> None:
    """Found by the evaluation: gpt-oss writes "Rogan Josh" with U+202F. The app did
    not recognise the dish in its list any more, and "the first one" was another."""
    chunks = _run(
        settings,
        lambda _: _sse(
            _delta(content="1. Rogan\u202fJosh (non\u2011veg), \u20b9272"),
            _delta(tool_calls=[_call('{"query": "rogan\u00a0josh"}', name="search_restaurants")]),
            _delta("tool_calls"),
        ),
    )
    assert "".join(c.text for c in chunks) == "1. Rogan Josh (non-veg), \u20b9272"
    [found] = [c for chunk in chunks for c in chunk.calls]
    assert found.arguments == {"query": "rogan josh"}


def test_the_last_step_forbids_tools(settings: Settings) -> None:
    choices = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        choices.append(json.loads(request.content)["tool_choice"])
        return _sse(_delta("stop", content="x"))

    _run(settings, handler, allow_tools=False)
    assert choices == ["none"]


@pytest.mark.parametrize("arguments", ["{broken", "[1]", '"text"'])
def test_arguments_that_are_not_an_object_are_marked(settings: Settings, arguments: str) -> None:
    reply = _sse(_delta("tool_calls", tool_calls=[_call(arguments, name="view_cart")]))
    [call] = [c for chunk in _run(settings, lambda _r: reply) for c in chunk.calls]
    assert call.arguments == {"arguments_were_not_a_json_object": True}


def test_a_garbled_tool_call_can_be_asked_again(settings: Settings) -> None:
    error = {"error": {"code": "tool_use_failed", "message": "x"}}
    for reply in (httpx2.Response(400, json=error), _sse(error)):
        assert _run(settings, lambda _r, reply=reply: reply)[-1].finish == "invalid_call"


# ---------------------------------------------------------------------------
# Reliability: limits, failures, broken answers, a second model
# ---------------------------------------------------------------------------


def _limited(retry_after: str) -> httpx2.Response:
    return httpx2.Response(429, headers={"retry-after": retry_after}, json={})


def _hello() -> httpx2.Response:
    return _sse(_delta("stop", content="Hi"))


def _text(chunks: list[Chunk]) -> str:
    return "".join(c.text for c in chunks)


def test_a_short_rate_limit_is_waited_out(settings: Settings, waits: list[float]) -> None:
    replies = [_limited("7"), _hello()]
    chunks = _run(settings, lambda _r: replies.pop(0))
    assert (waits, _text(chunks)) == ([7.0], "Hi")
    assert sum(c.waited_seconds for c in chunks) == 7.0


def test_the_wait_is_measured_and_not_assumed(
    settings: Settings, waits: list[float], monkeypatch: pytest.MonkeyPatch
) -> None:
    async def an_hour_too_long(seconds: float) -> None:  # the computer went to sleep
        waits.append(seconds + 3600)

    monkeypatch.setattr(llm_module.asyncio, "sleep", an_hour_too_long)
    replies = [_limited("7"), _hello()]
    chunks = _run(settings, lambda _r: replies.pop(0))
    assert sum(c.waited_seconds for c in chunks) == 3607.0


@pytest.mark.parametrize(("retry_after", "expected"), [("5", [5.0] * 3), ("3000", [])])
def test_a_long_rate_limit_is_an_error(
    settings: Settings, waits: list[float], retry_after: str, expected: list[float]
) -> None:
    with pytest.raises(LlmError) as caught:
        _run(settings, lambda _r: _limited(retry_after))
    assert (caught.value.code, waits) == ("llm_rate_limited", expected)
    assert caught.value.wait_seconds == float(retry_after)


def test_how_long_a_message_may_wait_is_a_setting(settings: Settings, waits: list[float]) -> None:
    """The evaluation waits longer, so that the calls of a message are not lost."""
    settings.agent_llm_max_wait_seconds = 1000
    replies = [_limited("900"), _hello()]
    assert _text(_run(settings, lambda _r: replies.pop(0))) == "Hi"
    assert waits == [900]
    settings.agent_llm_max_wait_seconds = 0
    waits.clear()
    with pytest.raises(LlmError) as caught:
        _run(settings, lambda _r: _limited("1"))
    assert (caught.value.code, waits) == ("llm_rate_limited", [])


def _failures() -> list[Any]:
    broken_off = _sse(_delta(tool_calls=[_call('{"quantity": 2}', name="view_cart")]))
    return [
        *(httpx2.Response(status, json={}) for status in (408, 498, 500, 502, 503, 504)),
        httpx2.ReadTimeout("slow"),
        httpx2.ConnectError("no route"),
        httpx2.RemoteProtocolError("closed"),
        _sse({"error": {"code": "over_capacity", "message": "x"}}),
        broken_off,  # no finish_reason: the call may be incomplete
        _sse(),
    ]


@pytest.mark.parametrize("failure", _failures(), ids=lambda f: getattr(f, "status_code", None))
def test_a_technical_failure_is_tried_again_after_a_moment(
    settings: Settings, waits: list[float], failure: httpx2.Response | Exception
) -> None:
    provider = Provider(**{"qwen/test": [failure, _hello()]})
    chunks = _run(settings, provider)
    assert _text(chunks) == "Hi"
    assert not [c for c in chunks if c.calls]
    [wait] = waits
    assert 0.3 < wait < 0.7


def test_attempts_are_bounded_and_the_waits_grow(settings: Settings, waits: list[float]) -> None:
    for failure, code in (
        (lambda: httpx2.Response(503, json={}), "llm_unavailable"),
        (lambda: httpx2.ReadTimeout("slow"), "llm_timeout"),
    ):
        waits.clear()
        provider = Provider(**{"qwen/test": [failure() for _ in range(10)]})
        with pytest.raises(LlmError) as caught:
            _run(settings, provider)
        assert caught.value.code == code
        assert len(provider.asked) == llm_module.MAX_ATTEMPTS == 4
        assert len(waits) == 3
        assert waits == sorted(waits)
        assert sum(waits) < 5


def test_nothing_is_repeated_once_the_user_has_seen_a_part(settings: Settings) -> None:
    provider = Provider(**{"qwen/test": [_sse(_delta(content="Your order")), _hello()]})
    seen: list[Chunk] = []

    async def go() -> None:
        async with httpx2.AsyncClient(transport=httpx2.MockTransport(provider)) as http:
            stream = GroqLlm(settings, http).stream(
                system="", messages=[], tools=[], allow_tools=False
            )
            async for chunk in stream:
                seen.append(chunk)

    with pytest.raises(LlmError) as caught:
        asyncio.run(go())
    assert caught.value.code == "llm_unavailable"
    assert (_text(seen), len(provider.asked)) == ("Your order", 1)


@pytest.fixture
def two_models(make_settings: Callable[..., Settings]) -> Settings:
    return make_settings(groq_api_key=KEY, groq_model="first, second,")


@pytest.mark.parametrize("retry_after", ["20", "3000"])
def test_the_second_model_steps_in_without_a_wait(
    two_models: Settings, waits: list[float], retry_after: str
) -> None:
    provider = Provider(first=[_limited(retry_after)], second=[_hello(), _hello()])
    chunks = _run(two_models, provider, questions=2)
    assert _text(chunks) == "HiHi"
    # The next question does not ask the busy model again.
    assert provider.asked == ["first", "second", "second"]
    assert waits == []
    assert {c.model for c in chunks if c.model} == {"second"}


def test_the_first_model_is_used_again_when_it_is_free(
    two_models: Settings, waits: list[float]
) -> None:
    provider = Provider(first=[_limited("20"), _hello()], second=[_limited("50")])
    assert _text(_run(two_models, provider)) == "Hi"
    assert provider.asked == ["first", "second", "first"]
    assert waits == [20.0]  # the shorter wait of the two


def test_all_models_at_their_limit_names_the_shortest_wait(two_models: Settings) -> None:
    provider = Provider(first=[_limited("3000")], second=[_limited("900")])
    with pytest.raises(LlmError) as caught:
        _run(two_models, provider)
    assert (caught.value.code, caught.value.wait_seconds) == ("llm_rate_limited", 900.0)


def test_a_model_that_is_gone_is_replaced(two_models: Settings) -> None:
    gone = httpx2.Response(404, json={"error": {"code": "model_not_found", "message": "x"}})
    provider = Provider(first=[gone], second=[_hello()])
    assert _text(_run(two_models, provider)) == "Hi"
    provider = Provider(first=[gone], second=[httpx2.Response(400, json={})])
    with pytest.raises(LlmError):
        _run(two_models, provider)
    assert provider.asked == ["first", "second"]


def test_a_request_too_large_for_the_plan_is_not_repeated(settings: Settings) -> None:
    error = {"error": {"code": "rate_limit_exceeded", "message": "Request too large"}}
    provider = Provider(**{"qwen/test": [httpx2.Response(413, json=error)]})
    with pytest.raises(LlmError) as caught:
        _run(settings, provider)
    assert (caught.value.code, caught.value.wait_seconds) == ("llm_rate_limited", None)


@pytest.mark.parametrize("status", [401, 403, 413, 500, 503])
def test_provider_errors_become_codes_without_their_text(
    settings: Settings, caplog: pytest.LogCaptureFixture, status: int
) -> None:
    error = {"error": {"code": "invalid_api_key", "message": f"bad key {KEY}"}}
    with pytest.raises(LlmError) as caught:
        _run(settings, lambda _r: httpx2.Response(status, json=error))
    assert caught.value.code == "llm_unavailable"
    assert KEY not in caplog.text + str(caught.value)


def test_a_wrong_key_is_not_tried_with_every_model(two_models: Settings) -> None:
    provider = Provider(first=[httpx2.Response(401, json={})])
    with pytest.raises(LlmError):
        _run(two_models, provider)
    assert provider.asked == ["first"]


def test_no_key_means_no_client(make_settings: Callable[..., Settings]) -> None:
    assert build_llm(make_settings(groq_api_key="")) is None
    assert build_llm(make_settings(groq_api_key=KEY, groq_model=" , ")) is None
    assert build_llm(make_settings(groq_api_key=KEY)) is not None
