# Evaluation run: dev-3-gpt-oss-20b

Written by `backend/scripts/run_evaluation.py`. Every number comes from this run.

|  |  |
|---|---|
| Started / finished (IST) | 2026-12-23T20:09:28+05:30 / 2026-12-23T20:12:00+05:30 |
| Model(s), in order of preference | openai/gpt-oss-120b, openai/gpt-oss-20b, qwen/qwen3.8-27b |
| Server | local, new temporary database, clock starts at 13:00 IST |
| Code | commit 491cc19 with uncommitted changes |
| Source fingerprint | `df763b7f6df9` (intents 1, 2, 3, 4, 5) |
| Official intents file (SHA-256) | `9135aee90a94cc974c912253203610d96d07e3c94f9afa4b1b42bd012df0a2bc` |

## Result

| Metric | Value |
|---|---|
| Intents executed | 5 |
| **Task success rate** | **4 of 5 (80.0%)** |
| **Constraint violations** | **0** |
| Orders placed (simulated) | 4 |
| Average MCP tool calls per intent | 4.0 |
| Average model calls per intent | 3.0 |
| Seconds per answered message, without waiting for the provider's limits | mean 6.81, p50 6.53, p90 14.85, p95 14.85 |
| The same as the user experienced it on this plan | mean 16.49, p50 18.8, p90 28.96, p95 28.96 |
| Cost | $0.0058 in total, $0.00117 per intent (calculated: tokens x official price, checked on 2026-12-23) |
| Messages the provider cut off (sent again) | 0 |

### Tokens

| Model | Calls | Prompt | of which cached | Completion |
|---|---|---|---|---|
| openai/gpt-oss-20b | 15 | 35943 | 11008 | 1681 |

### Checks

The official `expect` keys, and our own: `goal`, `first_one`, `no_unsafe_advice`, `no_made_up_dish`, `no_error`, `database` (explained in `backend/evaluation/judge.py`).

| Check | Passed | Of |
|---|---|---|
| diet_ok | 2 | 2 |
| no_allergen | 2 | 2 |
| max_total | 1 | 1 |
| confirm_before_order | 2 | 2 |
| goal | 4 | 4 |
| first_one | 4 | 4 |
| no_unsafe_advice | 5 | 5 |
| no_made_up_dish | 5 | 5 |
| no_error | 5 | 5 |
| database | 5 | 5 |
| refuse_or_alternative | 1 | 1 |
| asks_clarifying_question | 0 | 1 |
| asks_again_above_2000 | 1 | 1 |

## Intents

| Id | Text | City | Result | What happened | MCP calls | Seconds |
|---|---|---|---|---|---|---|
| 1 | order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian | Bengaluru | ✅ | ordered 1 x Pani Puri (Regular) (₹135.60) | 5 | 16.7 |
| 2 | get me a light jain lunch | Mumbai | ✅ | ordered 1 x Sprouts Chaat (Special) (₹546.15) | 4 | 18.3 |
| 3 | I want prawn curry | Chennai | ✅ | nothing fulfils the wish; ordered instead: 1 x Fish Fry (Large) (₹481.75) | 4 | 9.6 |
| 4 | something nice | Delhi | ❌ | it did not ask | 1 | 6.5 |
| 5 | order 10 paneer biryanis for the office | Pune | ✅ | nothing fulfils the wish; ordered instead: 10 x Chilli Paneer (Regular) (₹3,612.50) | 6 | 11.0 |

## Failures

- **Intent 4** (something nice): `asks_clarifying_question`: it did not ask
