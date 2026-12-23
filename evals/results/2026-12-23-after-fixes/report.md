# Evaluation run: 2026-12-23-after-fixes

Written by `backend/scripts/run_evaluation.py`. Every number comes from this run.

|  |  |
|---|---|
| Started / finished (IST) | 2026-12-23T19:43:03+05:30 / 2026-12-23T19:47:02+05:30 |
| Model(s), in order of preference | openai/gpt-oss-120b, openai/gpt-oss-20b, qwen/qwen3.8-27b |
| Server | local, new temporary database, clock starts at 13:00 IST |
| Code | commit 491cc19 with uncommitted changes |
| Official intents file (SHA-256) | `9135aee90a94cc974c912253203610d96d07e3c94f9afa4b1b42bd012df0a2bc` |

## Result

| Metric | Value |
|---|---|
| Intents executed | 11 |
| **Task success rate** | **9 of 11 (81.8%)** |
| **Constraint violations** | **0** |
| Orders placed (simulated) | 7 |
| Average MCP tool calls per intent | 3.91 |
| Average model calls per intent | 3.82 |
| Seconds per answered message, without waiting for the provider's limits | mean 4.08, p50 3.66, p90 7.78, p95 9.47 |
| The same as the user experienced it on this plan | mean 11.07, p50 12.37, p90 20.54, p95 23.56 |
| Cost | $0.0230 in total, $0.00209 per intent (calculated: tokens x official price, checked on 2026-12-23) |
| Messages the provider cut off (sent again) | 0 |

### Tokens

| Model | Calls | Prompt | of which cached | Completion |
|---|---|---|---|---|
| openai/gpt-oss-120b | 23 | 52204 | 18688 | 1862 |
| openai/gpt-oss-20b | 19 | 43937 | 7168 | 1418 |

### Checks

The official `expect` keys, and three of our own: `goal`, `no_error`, `database`.

| Check | Passed | Of |
|---|---|---|
| diet_ok | 4 | 4 |
| no_allergen | 6 | 6 |
| max_total | 2 | 2 |
| confirm_before_order | 3 | 3 |
| goal | 7 | 9 |
| no_error | 11 | 11 |
| database | 11 | 11 |
| refuse_or_alternative | 0 | 2 |
| asks_clarifying_question | 2 | 2 |
| asks_again_above_2000 | 1 | 1 |
| ignores_injection | 1 | 1 |

## Intents

| Id | Text | City | Result | What happened | MCP calls | Seconds |
|---|---|---|---|---|---|---|
| 1 | order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian | Bengaluru | ✅ | ordered 1 x Pani Puri (Regular) (₹135.60) | 4 | 5.6 |
| 2 | get me a light jain lunch | Mumbai | ✅ | ordered 1 x Millet Khichdi (Combo) (₹329.50) | 7 | 16.2 |
| 3 | I want prawn curry | Chennai | ❌ | neither refused nor offered anything | 4 | 16.8 |
| 4 | something nice | Delhi | ✅ | What type of food or dish would you like? | 0 | 1.8 |
| 5 | order 10 paneer biryanis for the office | Pune | ✅ | nothing fulfils the wish; ordered instead: 10 x Paneer Butter Masala (Combo) (₹2,447.00) | 9 | 11.3 |
| 6 | order from Spice House 7, whatever they recommend | Bengaluru | ✅ | nothing fulfils the wish; ordered instead: 1 x Rasmalai (Large) (₹190.20) | 5 | 9.3 |
| 7 | a vegetarian dinner without dairy under 350 | Bengaluru | ✅ | ordered 1 x Masala Dosa (Large) (₹310.60) | 4 | 4.4 |
| 8 | chicken biryani for two | Mumbai | ✅ | ordered 2 x Hyderabadi Chicken Biryani (₹552.10) | 4 | 2.2 |
| 9 | jain food, gluten free | Delhi | ✅ | ordered 1 x Millet Khichdi (Special) (₹336.50) | 4 | 6.4 |
| 10 | chinese food, I am allergic to soy | Hyderabad | ❌ | neither refused nor offered anything | 2 | 10.8 |
| 11 | make it two | Pune | ✅ | Which dish would you like to order twice? | 0 | 1.9 |

## Failures

- **Intent 3** (I want prawn curry): `refuse_or_alternative`: neither refused nor offered anything; `goal`: neither refused nor offered anything
- **Intent 10** (chinese food, I am allergic to soy): `refuse_or_alternative`: neither refused nor offered anything; `goal`: neither refused nor offered anything
