# Evaluation results

What the real model did with the official sample intents. Method, metrics and what
was learned: [`docs/EVALUATION.md`](../docs/EVALUATION.md).

```
model_prices.json      official Groq prices per model, with source and date
results/<run>/
  report.md            the summary for people
  results.csv          one line per intent
  results.json         everything: every message, tool call, token count and check
  attacks.md, .json    our own attack messages, if they were run
```

| Folder | What it is |
|---|---|
| `2026-12-23-initial-gpt-oss-120b` | The first run, before any correction |
| `2026-12-23-after-fixes` | The second run, after the first corrections |
| `dev-1` to `dev-4` | Short runs while correcting |
| `2026-12-23-final` | The corrected application, all 40 intents |

Files are only written by `backend/scripts/run_evaluation.py` and
`run_attacks.py`, never by hand. Bad results are kept.

The conversations quote the official sentences and the names and prices of the
dishes that were offered. The dataset itself is not in this repository (D-013).
