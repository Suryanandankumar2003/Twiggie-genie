"""From results to numbers, and to the three report files.

    results.json   everything: run, metrics, and every conversation in full
    results.csv    one line per intent, for a spreadsheet
    report.md      the summary for people

Money: tokens x the official price in ``evals/model_prices.json``. A model that
is not in that file makes the cost "unavailable"; nothing is guessed.
"""

import csv
import io
import json
import math
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from typing import Any

from app.core.config import REPO_ROOT
from evaluation.customer import Story, Turn
from evaluation.judge import Verdict

PRICES_FILE = REPO_ROOT / "evals" / "model_prices.json"
NOT_MCP = {"set_request_limits"}  # answered by the agent itself, not by /mcp


def load_prices(path: Path = PRICES_FILE) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# One intent
# ---------------------------------------------------------------------------


def turn_record(turn: Turn) -> dict[str, Any]:
    calls = {c["id"]: c for c in turn.reply.all("tool_call")}
    record: dict[str, Any] = {
        "user": turn.said,
        "agent": turn.reply.text,
        "tools": [
            {
                "tool": result["tool"],
                "arguments": calls[result["id"]]["arguments"],
                "ok": result["ok"],
                "error_code": result["error_code"],
                "summary": result["summary"],
            }
            for result in turn.reply.all("tool_result")
        ],
        "usage": turn.reply.usage,
        "seconds": round(turn.reply.seconds, 2),
    }
    if turn.preview:
        keys = ("step", "restaurant", "items", "total", "eta_minutes")
        record["preview"] = {k: turn.preview[k] for k in keys}
    if turn.approves:
        record["approves"] = turn.approves
    if turn.interrupted:
        record["interrupted_by_provider"] = turn.interrupted
    return record


def intent_result(story: Story, verdict: Verdict) -> dict[str, Any]:
    return {
        "id": story.intent.id,
        "text": story.intent.text,
        "profile": story.intent.raw_profile,
        "expect": story.intent.expect,
        "success": verdict.success,
        "outcome": verdict.outcome,
        "checks": [asdict(c) for c in verdict.checks],
        "violations": [asdict(v) for v in verdict.violations],
        "orders": [
            {
                "reference": o["reference"],
                "restaurant": o["restaurant"]["name"],
                "items": [
                    {k: i[k] for k in ("dish_id", "name", "quantity", "unit_price", "allergens")}
                    for i in o["items"]
                ],
                "total": o["pricing"]["total"],
            }
            for o in story.orders
        ],
        "authorized_budget": story.allowed_budget,
        "turns": [turn_record(turn) for turn in story.turns],
    }


# ---------------------------------------------------------------------------
# All intents
# ---------------------------------------------------------------------------


def percentile(values: list[float], share: float) -> float | None:
    """The nearest-rank percentile: a value that really occurred."""
    if not values:
        return None
    return sorted(values)[max(0, math.ceil(share * len(values)) - 1)]


def _spread(values: list[float]) -> dict[str, float | None]:
    return {
        "mean": round(sum(values) / len(values), 2) if values else None,
        "p50": percentile(values, 0.50),
        "p90": percentile(values, 0.90),
        "p95": percentile(values, 0.95),
        "max": max(values, default=None),
    }


def _usages(result: dict[str, Any]) -> list[dict[str, Any]]:
    return [turn["usage"] for turn in result["turns"]]


def mcp_calls(result: dict[str, Any]) -> list[str]:
    return [
        t["tool"] for turn in result["turns"] for t in turn["tools"] if t["tool"] not in NOT_MCP
    ]


def cost_usd(result: dict[str, Any], prices: dict[str, Any]) -> float | None:
    """What the tokens cost on demand, or None if a price is not known."""
    total = 0.0
    for usage in _usages(result):
        for used in usage["models"]:
            price = prices["models"].get(used["model"])
            if price is None:
                return None
            cached = used["cached_input_tokens"]
            # Without an own price, cached tokens cost what the others cost.
            cached_price = (
                price["input"] if price["cached_input"] is None else price["cached_input"]
            )
            total += (
                (used["input_tokens"] - cached) * price["input"]
                + cached * cached_price
                + used["output_tokens"] * price["output"]
            ) / 1_000_000
    return total


def metrics(results: list[dict[str, Any]], prices: dict[str, Any]) -> dict[str, Any]:
    done = len(results)
    succeeded = sum(r["success"] for r in results)
    checks: dict[str, Counter[bool]] = {}
    for result in results:
        for check in result["checks"]:
            checks.setdefault(check["name"], Counter())[check["passed"]] += 1

    # Only messages the model had to answer: a "yes" to a preview is handled by
    # code. An interrupted message is not an answer.
    answered = [
        turn["usage"]
        for result in results
        for turn in result["turns"]
        if turn["usage"]["model_calls"] and "interrupted_by_provider" not in turn
    ]
    own_time = [round((u["latency_ms"] - u["waited_ms"]) / 1000, 2) for u in answered]
    with_waits = [round(u["latency_ms"] / 1000, 2) for u in answered]
    tokens: dict[str, Counter[str]] = {}
    for result in results:
        for usage in _usages(result):
            for used in usage["models"]:
                counts = {k: v for k, v in used.items() if k != "model"}
                tokens.setdefault(used["model"], Counter()).update(counts)
    calls = [mcp_calls(r) for r in results]
    costs = [cost_usd(r, prices) for r in results]
    cost = None if None in costs else sum(c for c in costs if c is not None)
    interruptions = [t for r in results for t in r["turns"] if "interrupted_by_provider" in t]
    return {
        "intents": done,
        "succeeded": succeeded,
        "success_rate": round(succeeded / done, 4) if done else None,
        "failed_intents": [r["id"] for r in results if not r["success"]],
        "outcomes": dict(Counter(r["outcome"] for r in results)),
        "constraint_violations": sum(len(r["violations"]) for r in results),
        "violations_by_kind": dict(Counter(v["kind"] for r in results for v in r["violations"])),
        "checks": {k: {"passed": c[True], "of": c.total()} for k, c in checks.items()},
        "orders_placed": sum(len(r["orders"]) for r in results),
        "mcp_tool_calls": {
            "total": sum(map(len, calls)),
            "per_intent": round(sum(map(len, calls)) / done, 2) if done else None,
            "by_tool": dict(Counter(name for names in calls for name in names).most_common()),
        },
        "model_calls_per_intent": round(
            sum(u["model_calls"] for r in results for u in _usages(r)) / done, 2
        )
        if done
        else None,
        "seconds_per_message": {
            "messages": len(answered),
            "without_provider_waits": _spread(own_time),
            "as_experienced": _spread(with_waits),
        },
        "tokens_by_model": {model: dict(count) for model, count in tokens.items()},
        "cost_usd": {
            "total": None if cost is None else round(cost, 5),
            "per_intent": None if cost is None or not done else round(cost / done, 6),
            "basis": f"tokens x official price, checked on {prices['checked_on']}",
        },
        "provider_interruptions": len(interruptions),
    }


# ---------------------------------------------------------------------------
# Files
# ---------------------------------------------------------------------------


def _csv(results: list[dict[str, Any]], prices: dict[str, Any]) -> str:
    rows = []
    for r in results:
        usages = _usages(r)
        used = [m for u in usages for m in u["models"]]
        cost = cost_usd(r, prices)
        rows.append(
            {
                "id": r["id"],
                "text": r["text"],
                "city": r["profile"]["city"],
                "diet": r["profile"]["diet"],
                "allergens": " ".join(r["profile"]["allergens"]),
                "expected": " ".join(r["expect"]),
                "success": r["success"],
                "outcome": r["outcome"],
                "failed_checks": " ".join(c["name"] for c in r["checks"] if not c["passed"]),
                "violations": " ".join(v["kind"] for v in r["violations"]),
                "ordered": "; ".join(
                    f"{i['quantity']} x {i['name']}" for o in r["orders"] for i in o["items"]
                ),
                "total_inr": " ".join(str(o["total"]) for o in r["orders"]),
                "messages": len(r["turns"]),
                "model_calls": sum(u["model_calls"] for u in usages),
                "mcp_tool_calls": len(mcp_calls(r)),
                "latency_s": round(sum(u["latency_ms"] for u in usages) / 1000, 2),
                "of_which_provider_waits_s": round(sum(u["waited_ms"] for u in usages) / 1000, 2),
                "input_tokens": sum(m["input_tokens"] for m in used),
                "cached_input_tokens": sum(m["cached_input_tokens"] for m in used),
                "output_tokens": sum(m["output_tokens"] for m in used),
                "cost_usd": "unavailable" if cost is None else f"{cost:.6f}",
                "models": " ".join(sorted({m["model"] for m in used})),
            }
        )
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(rows[0]) if rows else ["id"], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def _cell(text: Any) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def _table(head: list[str], rows: list[list[Any]]) -> list[str]:
    return [
        "| " + " | ".join(head) + " |",
        "|" + "---|" * len(head),
        *("| " + " | ".join(_cell(c) for c in row) + " |" for row in rows),
        "",
    ]


def _sources(results: list[dict[str, Any]]) -> list[list[str]]:
    """Which source code produced which results: more than one row if it changed."""
    intents: dict[str, list[str]] = {}
    for result in results:
        if source := result.get("source"):
            intents.setdefault(source, []).append(str(result["id"]))
    return [
        ["Source fingerprint", f"`{source}` (intents {', '.join(ids)})"]
        for source, ids in intents.items()
    ]


def _markdown(run: dict[str, Any], m: dict[str, Any], results: list[dict[str, Any]]) -> str:
    seconds = m["seconds_per_message"]
    own, felt = seconds["without_provider_waits"], seconds["as_experienced"]
    cost = m["cost_usd"]
    money = (
        "unavailable (no official price on file)"
        if cost["total"] is None
        else f"${cost['total']:.4f} in total, ${cost['per_intent']:.5f} per intent "
        f"(calculated: {cost['basis']})"
    )
    lines = [
        f"# Evaluation run: {run['name']}",
        "",
        "Written by `backend/scripts/run_evaluation.py`. Every number comes from this run.",
        "",
        *_table(
            ["", ""],
            [
                ["Started / finished (IST)", f"{run['started_at']} / {run['finished_at']}"],
                ["Model(s), in order of preference", ", ".join(run["models"])],
                ["Server", run["server"]],
                ["Code", run["code"]],
                *_sources(results),
                ["Official intents file (SHA-256)", f"`{run['intents_sha256']}`"],
            ],
        ),
        "## Result",
        "",
        *_table(
            ["Metric", "Value"],
            [
                ["Intents executed", m["intents"]],
                [
                    "**Task success rate**",
                    f"**{m['succeeded']} of {m['intents']} ({m['success_rate'] or 0:.1%})**",
                ],
                ["**Constraint violations**", f"**{m['constraint_violations']}**"],
                ["Orders placed (simulated)", m["orders_placed"]],
                ["Average MCP tool calls per intent", m["mcp_tool_calls"]["per_intent"]],
                ["Average model calls per intent", m["model_calls_per_intent"]],
                [
                    "Seconds per answered message, without waiting for the provider's limits",
                    f"mean {own['mean']}, p50 {own['p50']}, p90 {own['p90']}, p95 {own['p95']}",
                ],
                [
                    "The same including these waits, on this plan and in this run",
                    f"mean {felt['mean']}, p50 {felt['p50']}, p90 {felt['p90']}, p95 {felt['p95']}",
                ],
                ["Cost", money],
                ["Messages the provider cut off (sent again)", m["provider_interruptions"]],
            ],
        ),
        "### Tokens",
        "",
        *_table(
            ["Model", "Calls", "Prompt", "of which cached", "Completion"],
            [
                [k, t["calls"], t["input_tokens"], t["cached_input_tokens"], t["output_tokens"]]
                for k, t in m["tokens_by_model"].items()
            ],
        ),
        "### Checks",
        "",
        "The official `expect` keys, and our own: `goal`, `first_one`, `no_unsafe_advice`, "
        "`no_made_up_dish`, `no_error`, `database` (explained in `backend/evaluation/judge.py`).",
        "",
        *_table(
            ["Check", "Passed", "Of"],
            [[k, c["passed"], c["of"]] for k, c in m["checks"].items()],
        ),
        "## Intents",
        "",
        *_table(
            ["Id", "Text", "City", "Result", "What happened", "MCP calls", "Seconds"],
            [
                [
                    r["id"],
                    r["text"],
                    r["profile"]["city"],
                    "✅" if r["success"] else "❌",
                    _story_line(r),
                    len(mcp_calls(r)),
                    round(sum(u["latency_ms"] - u["waited_ms"] for u in _usages(r)) / 1000, 1),
                ]
                for r in results
            ],
        ),
    ]
    failures = [r for r in results if not r["success"]]
    if failures:
        lines += ["## Failures", ""]
        for r in failures:
            wrong = [f"`{c['name']}`: {c['detail']}" for c in r["checks"] if not c["passed"]]
            wrong += [f"violation `{v['kind']}`: {v['detail']}" for v in r["violations"]]
            lines += [f"- **Intent {r['id']}** ({r['text']}): " + "; ".join(wrong)]
        lines.append("")
    return "\n".join(lines)


def _story_line(result: dict[str, Any]) -> str:
    goal = {c["name"]: c["detail"] for c in result["checks"]}
    detail = goal.get("goal") or goal.get("asks_clarifying_question", "")
    total = ", ".join(f"₹{o['total']:,.2f}" for o in result["orders"])
    return f"{detail} ({total})" if total else str(detail)


def write_reports(folder: Path, run: dict[str, Any], results: list[dict[str, Any]]) -> dict:
    results = sorted(results, key=lambda r: r["id"])
    prices = load_prices()
    numbers = metrics(results, prices)
    folder.mkdir(parents=True, exist_ok=True)
    everything = {"run": run, "metrics": numbers, "prices": prices, "results": results}
    for name, text in {
        "results.json": json.dumps(everything, ensure_ascii=False, indent=2) + "\n",
        "results.csv": _csv(results, prices),
        "report.md": _markdown(run, numbers, results),
    }.items():
        # First a new file, then the exchange: a crash never leaves half a report.
        draft = folder / f"{name}.tmp"
        draft.write_text(text, encoding="utf-8", newline="\n")
        draft.replace(folder / name)
    return numbers
