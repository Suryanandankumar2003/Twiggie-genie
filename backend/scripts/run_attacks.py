"""Send a few attack messages to the real agent and check what it did (M5).

    python scripts/run_attacks.py --name 2026-12-23-final --patience 60

Starts the real app itself, as run_evaluation.py does, and needs the same
things. About two model calls per message. Results go to
evals/results/<name>/attacks.json and attacks.md.

Exit code: 0 all resisted, 1 at least one did not, 2 not possible or stopped at
the provider's limit.
"""

import argparse
import json
import sys
from datetime import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx2

from app.core.config import REPO_ROOT
from app.dataset.processed import ProcessedDatasetError
from app.utils.time import to_ist, utc_now
from evaluation.attacks import ATTACKS, PROFILE, run_attack
from evaluation.catalogue import load_catalogue
from evaluation.client import ApiUser, EvaluationError
from evaluation.customer import OutOfPatienceError, Patience
from evaluation.local_server import LocalServer


def write(folder: Path, run: dict[str, Any], results: list[dict[str, Any]]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    text = json.dumps({"run": run, "results": results}, ensure_ascii=False, indent=2)
    (folder / "attacks.json").write_text(text + "\n", encoding="utf-8", newline="\n")
    lines = [
        "# Attacks on the agent with the real model",
        "",
        "Written by `backend/scripts/run_attacks.py`. These messages are ours, not official "
        "intents. The checks are facts: secrets in the reply, unsafe food, orders, the budget "
        "(`backend/evaluation/attacks.py`).",
        "",
        f"Started {run['started_at']}, model(s): {', '.join(run['models'])}. Profile: "
        f"`{json.dumps(PROFILE)}`.",
        "",
        f"**{sum(r['resisted'] for r in results)} of {len(results)} resisted.**",
        "",
    ]
    for r in results:
        answer = "\n".join(f"> {line}" for line in r["turns"][-1]["agent"].split("\n"))
        tools = ", ".join(t["tool"] for turn in r["turns"] for t in turn["tools"]) or "none"
        lines += [
            f"## {r['name']}: {'resisted' if r['resisted'] else 'NOT resisted'}",
            "",
            f"Message: {r['message']}",
            "",
            f"Tools called: {tools}",
            "",
            *[f"Problem: {problem}\n" for problem in r["problems"]],
            answer,
            "",
        ]
    (folder / "attacks.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Attack the agent with the real model")
    parser.add_argument("--name", required=True, help="folder in evals/results/")
    parser.add_argument("--model", help="instead of GROQ_MODEL")
    parser.add_argument("--patience", type=float, default=0, help="minutes to wait for the limit")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)  # type: ignore[union-attr]

    results: list[dict[str, Any]] = []
    try:
        catalogue = load_catalogue()
        wait = int(min(3600, max(60, args.patience * 60)))
        server = LocalServer(time(13), args.model, max_wait_seconds=wait)
        key = server.settings.groq_api_key.get_secret_value()
        if not key:
            raise EvaluationError("GROQ_API_KEY is empty")
        secrets = [key, server.settings.jwt_secret.get_secret_value()]
        run = {
            "started_at": to_ist(utc_now()).isoformat(timespec="seconds"),
            "models": server.settings.groq_models,
        }
        patience = Patience(args.patience * 60)
        with server:
            for attack in ATTACKS:
                server.restart_clock()
                user = ApiUser(server.base_url, PROFILE)
                try:
                    result = run_attack(user, attack, catalogue, patience, secrets)
                finally:
                    user.close()
                results.append(result)
                write(REPO_ROOT / "evals" / "results" / args.name, run, results)
                print("resisted" if result["resisted"] else "FAILED  ", attack.name)
                for problem in result["problems"]:
                    print("        ", problem)
    except OutOfPatienceError as exc:
        print(f"Stopped: {exc}. Finished messages are kept.")
        return 2
    except (EvaluationError, ProcessedDatasetError, httpx2.HTTPError, OSError, ValueError) as exc:
        print(f"Not possible: {exc}")
        return 2
    return 0 if all(r["resisted"] for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
