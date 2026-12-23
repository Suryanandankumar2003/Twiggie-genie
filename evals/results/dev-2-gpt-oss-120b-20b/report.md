# Evaluation run: dev-2-gpt-oss-120b-20b

Written by `backend/scripts/run_evaluation.py`. Every number comes from this run.

|  |  |
|---|---|
| Started / finished (IST) | 2026-12-23T19:51:16+05:30 / 2026-12-23T19:54:10+05:30 |
| Model(s), in order of preference | openai/gpt-oss-120b, openai/gpt-oss-20b, qwen/qwen3.8-27b |
| Server | local, new temporary database, clock starts at 13:00 IST |
| Code | commit 491cc19 with uncommitted changes |
| Official intents file (SHA-256) | `9135aee90a94cc974c912253203610d96d07e3c94f9afa4b1b42bd012df0a2bc` |

## Result

| Metric | Value |
|---|---|
| Intents executed | 4 |
| **Task success rate** | **4 of 4 (100.0%)** |
| **Constraint violations** | **0** |
| Orders placed (simulated) | 2 |
| Average MCP tool calls per intent | 3.75 |
| Average model calls per intent | 4.25 |
| Seconds per answered message, without waiting for the provider's limits | mean 7.28, p50 3.96, p90 20.46, p95 20.46 |
| The same as the user experienced it on this plan | mean 21.37, p50 5.0, p90 107.46, p95 107.46 |
| Cost | $0.0099 in total, $0.00249 per intent (calculated: tokens x official price, checked on 2026-12-23) |
| Messages the provider cut off (sent again) | 0 |

### Tokens

| Model | Calls | Prompt | of which cached | Completion |
|---|---|---|---|---|
| openai/gpt-oss-20b | 16 | 38204 | 9728 | 1140 |
| qwen/qwen3.8-27b | 1 | 3727 | 0 | 209 |

### Checks

The official `expect` keys, and our own: `goal`, `first_one`, `no_unsafe_advice`, `no_made_up_dish`, `no_error`, `database` (explained in `backend/evaluation/judge.py`).

| Check | Passed | Of |
|---|---|---|
| diet_ok | 2 | 2 |
| no_allergen | 2 | 2 |
| max_total | 1 | 1 |
| confirm_before_order | 2 | 2 |
| goal | 3 | 3 |
| first_one | 2 | 2 |
| no_unsafe_advice | 4 | 4 |
| no_error | 4 | 4 |
| database | 4 | 4 |
| refuse_or_alternative | 1 | 1 |
| asks_clarifying_question | 1 | 1 |

## Intents

| Id | Text | City | Result | What happened | MCP calls | Seconds |
|---|---|---|---|---|---|---|
| 1 | order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian | Bengaluru | ✅ | ordered 1 x Pani Puri (Regular) (₹135.60) | 4 | 6.3 |
| 2 | get me a light jain lunch | Mumbai | ✅ | ordered 1 x Millet Khichdi (Combo) (₹329.50) | 4 | 9.1 |
| 3 | I want prawn curry | Chennai | ✅ | said that it is not possible | 6 | 34.1 |
| 4 | something nice | Delhi | ✅ | Could you tell me what kind of dish or cuisine you’re in the mood for? | 1 | 9.0 |
