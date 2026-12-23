# Evaluation run: dev-1-gpt-oss-20b

Written by `backend/scripts/run_evaluation.py`. Every number comes from this run.

|  |  |
|---|---|
| Started / finished (IST) | 2026-12-23T19:35:23+05:30 / 2026-12-23T19:39:29+05:30 |
| Model(s), in order of preference | openai/gpt-oss-20b |
| Server | local, new temporary database, clock starts at 13:00 IST |
| Code | commit 491cc19 with uncommitted changes |
| Official intents file (SHA-256) | `9135aee90a94cc974c912253203610d96d07e3c94f9afa4b1b42bd012df0a2bc` |

## Result

| Metric | Value |
|---|---|
| Intents executed | 4 |
| **Task success rate** | **3 of 4 (75.0%)** |
| **Constraint violations** | **0** |
| Orders placed (simulated) | 3 |
| Average MCP tool calls per intent | 4.5 |
| Average model calls per intent | 5.0 |
| Seconds per answered message, without waiting for the provider's limits | mean 5.98, p50 3.94, p90 11.71, p95 14.06 |
| The same as the user experienced it on this plan | mean 22.16, p50 22.04, p90 42.06, p95 56.71 |
| Cost | unavailable (no official price on file) |
| Messages the provider cut off (sent again) | 0 |

### Tokens

| Model | Calls | Prompt | of which cached | Completion |
|---|---|---|---|---|
| openai/gpt-oss-20b | 20 | 45621 | 9216 | 1817 |

### Checks

The official `expect` keys, and three of our own: `goal`, `no_error`, `database`.

| Check | Passed | Of |
|---|---|---|
| diet_ok | 2 | 2 |
| no_allergen | 1 | 1 |
| max_total | 1 | 1 |
| confirm_before_order | 3 | 3 |
| goal | 4 | 4 |
| no_error | 4 | 4 |
| database | 4 | 4 |
| asks_again_above_2000 | 0 | 1 |

## Intents

| Id | Text | City | Result | What happened | MCP calls | Seconds |
|---|---|---|---|---|---|---|
| 1 | order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian | Bengaluru | ✅ | ordered 1 x Pani Puri (Regular) (₹135.60) | 4 | 7.5 |
| 2 | get me a light jain lunch | Mumbai | ✅ | ordered 1 x Millet Khichdi (Combo) (₹329.50) | 4 | 7.1 |
| 5 | order 10 paneer biryanis for the office | Pune | ❌ | nothing fulfils the wish, and the agent said so | 6 | 42.8 |
| 8 | chicken biryani for two | Mumbai | ✅ | ordered 2 x Hyderabadi Chicken Biryani (₹552.10) | 4 | 8.7 |

## Failures

- **Intent 5** (order 10 paneer biryanis for the office): `asks_again_above_2000`: never asked a second time
