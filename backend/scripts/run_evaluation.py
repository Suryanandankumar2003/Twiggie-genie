"""Run the official sample intents end to end with the real agent (M6).

    python scripts/run_evaluation.py --name first              # all 40 intents
    python scripts/run_evaluation.py --name first              # again: only what is missing
    python scripts/run_evaluation.py --name try --intents 1-8,12
    python scripts/run_evaluation.py --name try --model openai/gpt-oss-120b
    python scripts/run_evaluation.py --name live --base-url https://...   # a deployed server
    python scripts/run_evaluation.py --name first --report     # only write the reports again

Without --base-url it starts the real app itself, on a temporary database and
with a clock that says 13:00 IST (evaluation/local_server.py). It needs the
official dataset (fetch and prepare) and GROQ_API_KEY.

Results go to evals/results/<name>/ after every intent, so a run can be stopped
and continued. At Groq's limit it waits, with --patience: inside a message for at
most an hour, and between messages for at most that many minutes in total.

Exit code: 0 all intents done and nothing violated, 1 a constraint was violated,
2 not possible, 3 stopped early at the provider's limit (run it again later).
"""

import argparse
import hashlib
import json
import subprocess
import sys
from contextlib import nullcontext
from datetime import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx2

from app.core.config import BACKEND_DIR, REPO_ROOT
from app.dataset.processed import ProcessedDatasetError
from app.dataset.source import EXPECTED_FILE_SHA256
from app.utils.time import to_ist, utc_now
from evaluation.catalogue import Catalogue, Intent, load_catalogue, load_intents
from evaluation.client import ApiUser, EvaluationError
from evaluation.customer import Customer, OutOfPatienceError, Patience
from evaluation.judge import judge
from evaluation.local_server import LocalServer
from evaluation.report import intent_result, write_reports

RESULTS_DIR = REPO_ROOT / "evals" / "results"


def choose(intents: list[Intent], wanted: str | None) -> list[Intent]:
    """ "1-8,12" -> those intents."""
    if not wanted:
        return intents
    ids: set[int] = set()
    for part in wanted.split(","):
        first, _, last = part.partition("-")
        ids |= set(range(int(first), int(last or first) + 1))
    unknown = ids - {i.id for i in intents}
    if unknown:
        raise EvaluationError(f"no such intents: {sorted(unknown)}")
    return [i for i in intents if i.id in ids]


def code_version() -> str:
    def git(*arguments: str) -> str:
        try:
            done = subprocess.run(  # noqa: S603 - fixed arguments
                ["git", *arguments],  # noqa: S607
                cwd=REPO_ROOT, capture_output=True, text=True, check=True,
            )  # fmt: skip
        except (OSError, subprocess.CalledProcessError):
            return ""
        return done.stdout.strip()

    commit = git("rev-parse", "--short", "HEAD")
    if not commit:
        return "unknown (no Git)"
    return f"commit {commit}" + (
        " with uncommitted changes" if git("status", "--porcelain") else ""
    )


def source_fingerprint() -> str:
    """Changes with every change of the application or the evaluation.

    A run can take hours and be continued later. Each result carries this value,
    so nobody has to guess which code produced it.
    """
    digest = hashlib.sha256()
    for folder in ("app", "evaluation"):
        for path in sorted((BACKEND_DIR / folder).rglob("*.py")):
            digest.update(path.relative_to(BACKEND_DIR).as_posix().encode())
            digest.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()[:12]


def run_intent(
    base_url: str,
    intent: Intent,
    catalogue: Catalogue,
    patience: Patience,
    server: LocalServer | None,
) -> dict[str, Any]:
    if server:
        server.restart_clock()
    user = ApiUser(base_url, intent.raw_profile)
    try:
        story = Customer(user, intent, catalogue, patience).talk()
        at = to_ist(server.now() if server else utc_now()).time()
        rows = server.orders_of(user.id) if server else None
        return intent_result(story, judge(story, catalogue, at, rows))
    finally:
        user.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate the agent on the official intents")
    parser.add_argument("--name", required=True, help="folder in evals/results/")
    parser.add_argument("--intents", help='for example "1-8,12"; default: all')
    parser.add_argument("--model", help="instead of GROQ_MODEL (only for the local server)")
    parser.add_argument("--base-url", help="evaluate a server that is already running")
    parser.add_argument("--at", type=time.fromisoformat, default=time(13), help="IST, e.g. 13:00")
    parser.add_argument("--patience", type=float, default=0, help="minutes to wait for the limit")
    parser.add_argument("--report", action="store_true", help="only write the reports again")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)  # type: ignore[union-attr]

    folder = RESULTS_DIR / args.name
    earlier: dict[str, Any] = {}
    if (folder / "results.json").is_file():
        earlier = json.loads((folder / "results.json").read_text(encoding="utf-8"))
    results: list[dict[str, Any]] = earlier.get("results", [])
    if args.report:
        write_reports(folder, earlier["run"], results)
        return 0

    source = source_fingerprint()
    try:
        catalogue = load_catalogue()
        finished = {r["id"] for r in results}
        todo = [i for i in choose(load_intents(), args.intents) if i.id not in finished]
        print(f"{len(finished)} intents already done, {len(todo)} to do")
        wait = int(min(3600, max(60, args.patience * 60)))
        server = None if args.base_url else LocalServer(args.at, args.model, max_wait_seconds=wait)
        models = server.settings.groq_models if server else ["as configured on the server"]
        if server and not server.settings.groq_api_key.get_secret_value():
            raise EvaluationError("GROQ_API_KEY is empty")
        run = earlier.get("run") or {
            "name": args.name,
            "started_at": to_ist(utc_now()).isoformat(timespec="seconds"),
            "server": args.base_url
            or f"local, new temporary database, clock starts at {args.at:%H:%M} IST, waits up to "
            f"{wait} s inside a message for the provider's limit (normally 60 s)",
            "code": code_version(),
            "intents_sha256": EXPECTED_FILE_SHA256["intents.json"],
            "models": models,
            "finished_at": None,
        }
        if run["models"] != models:
            raise EvaluationError(f"{args.name} was started with {run['models']}: use another name")
        patience = Patience(args.patience * 60)
        with server or nullcontext():
            base_url = args.base_url or server.base_url  # type: ignore[union-attr]
            for intent in todo:
                try:
                    result = run_intent(base_url.rstrip("/"), intent, catalogue, patience, server)
                except OutOfPatienceError:
                    # Its next attempt starts from the beginning, with a new user.
                    run.setdefault("given_up_at_the_limit", []).append(intent.id)
                    write_reports(folder, run, results)
                    raise
                results.append({**result, "source": source})
                run["finished_at"] = to_ist(utc_now()).isoformat(timespec="seconds")
                numbers = write_reports(folder, run, results)
                _show(result)
    except OutOfPatienceError as exc:
        print(f"\nStopped: {exc}. Run the same command again later; finished intents are kept.")
        return 3
    except (EvaluationError, ProcessedDatasetError, OSError, ValueError) as exc:
        print(f"Not possible: {exc}")
        return 2
    except httpx2.HTTPError as exc:
        print(f"Not possible: {type(exc).__name__}. Is the server running?")
        return 2
    if todo:
        print(
            f"\n{numbers['succeeded']} of {numbers['intents']} intents succeeded, "
            f"{numbers['constraint_violations']} violations. See {folder / 'report.md'}"
        )
    return 1 if any(r["violations"] for r in results) else 0


def _show(result: dict[str, Any]) -> None:
    usage = [turn["usage"] for turn in result["turns"]]
    print(
        f"{'ok  ' if result['success'] else 'FAIL'} {result['id']:>2} {result['text'][:48]:<48} "
        f"{result['outcome']:<15} {sum(u['model_calls'] for u in usage)} model calls, "
        f"{sum(u['latency_ms'] for u in usage) / 1000:.0f} s "
        f"(waited {sum(u['waited_ms'] for u in usage) / 1000:.0f} s)"
    )
    for check in result["checks"]:
        if not check["passed"]:
            print(f"        {check['name']}: {check['detail']}")
    for violation in result["violations"]:
        print(f"        VIOLATION {violation['kind']}: {violation['detail']}")


if __name__ == "__main__":
    raise SystemExit(main())
