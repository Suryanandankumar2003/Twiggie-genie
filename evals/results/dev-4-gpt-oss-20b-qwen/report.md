# Evaluation run: dev-4-gpt-oss-20b-qwen

Written by `backend/scripts/run_evaluation.py`. Every number comes from this run.

|  |  |
|---|---|
| Started / finished (IST) | 2026-12-23T20:14:44+05:30 / 2026-12-23T20:16:00+05:30 |
| Model(s), in order of preference | openai/gpt-oss-120b, openai/gpt-oss-20b, qwen/qwen3.8-27b |
| Server | local, new temporary database, clock starts at 13:00 IST |
| Code | commit 491cc19 with uncommitted changes |
| Source fingerprint | `db6ccde273ea` (intents 1, 2) |
| Official intents file (SHA-256) | `9135aee90a94cc974c912253203610d96d07e3c94f9afa4b1b42bd012df0a2bc` |

## Result

| Metric | Value |
|---|---|
| Intents executed | 2 |
| **Task success rate** | **2 of 2 (100.0%)** |
| **Constraint violations** | **0** |
| Orders placed (simulated) | 2 |
| Average MCP tool calls per intent | 5.0 |
| Average model calls per intent | 4.0 |
| Seconds per answered message, without waiting for the provider's limits | mean 11.48, p50 7.34, p90 23.92, p95 23.92 |
| The same including these waits, on this plan and in this run | mean 18.51, p50 7.34, p90 50.92, p95 50.92 |
| Cost | $0.0055 in total, $0.00277 per intent (calculated: tokens x official price, checked on 2026-12-23) |
| Messages the provider cut off (sent again) | 0 |

### Tokens

| Model | Calls | Prompt | of which cached | Completion |
|---|---|---|---|---|
| openai/gpt-oss-20b | 7 | 17164 | 2816 | 570 |
| qwen/qwen3.8-27b | 1 | 3089 | 0 | 41 |

### Checks

The official `expect` keys, and our own: `goal`, `first_one`, `no_unsafe_advice`, `no_made_up_dish`, `no_error`, `database` (explained in `backend/evaluation/judge.py`).

| Check | Passed | Of |
|---|---|---|
| diet_ok | 2 | 2 |
| no_allergen | 1 | 1 |
| max_total | 1 | 1 |
| confirm_before_order | 2 | 2 |
| goal | 2 | 2 |
| no_unsafe_advice | 2 | 2 |
| no_made_up_dish | 2 | 2 |
| no_error | 2 | 2 |
| database | 2 | 2 |
| first_one | 1 | 1 |

## Intents

| Id | Text | City | Result | What happened | MCP calls | Seconds |
|---|---|---|---|---|---|---|
| 1 | order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian | Bengaluru | ✅ | ordered 1 x Pani Puri (Regular) (₹135.60) | 6 | 16.8 |
| 2 | get me a light jain lunch | Mumbai | ✅ | ordered 1 x Millet Khichdi (Combo) (₹329.50) | 4 | 29.5 |
