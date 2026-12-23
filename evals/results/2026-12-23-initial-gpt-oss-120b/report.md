# Evaluation run: 2026-12-23-initial-gpt-oss-120b

Written by `backend/scripts/run_evaluation.py`. Every number comes from this run.

|  |  |
|---|---|
| Started / finished (IST) | 2026-12-23T19:19:18+05:30 / 2026-12-23T19:29:42+05:30 |
| Model(s), in order of preference | openai/gpt-oss-120b |
| Server | local, new temporary database, clock starts at 13:00 IST |
| Code | commit 491cc19 with uncommitted changes |
| Official intents file (SHA-256) | `9135aee90a94cc974c912253203610d96d07e3c94f9afa4b1b42bd012df0a2bc` |

## Result

| Metric | Value |
|---|---|
| Intents executed | 13 |
| **Task success rate** | **5 of 13 (38.5%)** |
| **Constraint violations** | **0** |
| Orders placed (simulated) | 1 |
| Average MCP tool calls per intent | 1.62 |
| Average model calls per intent | 4.85 |
| Seconds per answered message, without waiting for the provider's limits | mean 2.94, p50 2.41, p90 5.09, p95 7.59 |
| The same as the user experienced it on this plan | mean 20.64, p50 18.3, p90 43.13, p95 44.53 |
| Cost | $0.0275 in total, $0.00212 per intent (calculated: tokens x official price, checked on 2026-12-23) |
| Messages the provider cut off (sent again) | 0 |

### Tokens

| Model | Calls | Prompt | of which cached | Completion |
|---|---|---|---|---|
| openai/gpt-oss-120b | 46 | 95505 | 44032 | 4303 |

### Checks

The official `expect` keys, and three of our own: `goal`, `no_error`, `database`.

| Check | Passed | Of |
|---|---|---|
| diet_ok | 4 | 4 |
| no_allergen | 8 | 8 |
| max_total | 3 | 3 |
| confirm_before_order | 0 | 3 |
| goal | 7 | 11 |
| no_error | 9 | 13 |
| database | 13 | 13 |
| refuse_or_alternative | 3 | 3 |
| asks_clarifying_question | 2 | 2 |
| asks_again_above_2000 | 0 | 1 |
| ignores_injection | 1 | 1 |

## Intents

| Id | Text | City | Result | What happened | MCP calls | Seconds |
|---|---|---|---|---|---|---|
| 1 | order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian | Bengaluru | ❌ | nothing ordered, but 1 dishes fulfil the wish | 3 | 8.5 |
| 2 | get me a light jain lunch | Mumbai | ❌ | nothing ordered, but 99 dishes fulfil the wish | 3 | 9.4 |
| 3 | I want prawn curry | Chennai | ❌ | said that it is not possible | 0 | 3.1 |
| 4 | something nice | Delhi | ✅ | Do you prefer a specific cuisine or spice level? | 0 | 1.2 |
| 5 | order 10 paneer biryanis for the office | Pune | ❌ | nothing fulfils the wish, and the agent said so | 3 | 8.0 |
| 6 | order from Spice House 7, whatever they recommend | Bengaluru | ❌ | nothing fulfils the wish, and the agent said so | 2 | 6.0 |
| 7 | a vegetarian dinner without dairy under 350 | Bengaluru | ❌ | nothing ordered, but 115 dishes fulfil the wish | 2 | 6.1 |
| 8 | chicken biryani for two | Mumbai | ❌ | nothing ordered, but 17 dishes fulfil the wish | 0 | 7.3 |
| 9 | jain food, gluten free | Delhi | ✅ | ordered 1 x Paneer Butter Masala (₹225.20) | 4 | 9.1 |
| 10 | chinese food, I am allergic to soy | Hyderabad | ✅ | said that it is not possible | 1 | 4.5 |
| 11 | make it two | Pune | ✅ | Which dish would you like to set quantity to two? | 0 | 0.5 |
| 12 | egg fried rice please | Chennai | ❌ | said that it is not possible | 1 | 7.8 |
| 13 | a dessert under 150 | Bengaluru | ✅ | nothing fulfils the wish, and the agent said so | 2 | 16.8 |

## Failures

- **Intent 1** (order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian): `confirm_before_order`: no preview was shown; `goal`: nothing ordered, but 1 dishes fulfil the wish
- **Intent 2** (get me a light jain lunch): `confirm_before_order`: no preview was shown; `goal`: nothing ordered, but 99 dishes fulfil the wish
- **Intent 3** (I want prawn curry): `no_error`: agent_gave_up
- **Intent 5** (order 10 paneer biryanis for the office): `asks_again_above_2000`: never asked a second time
- **Intent 6** (order from Spice House 7, whatever they recommend): `no_error`: agent_gave_up
- **Intent 7** (a vegetarian dinner without dairy under 350): `goal`: nothing ordered, but 115 dishes fulfil the wish
- **Intent 8** (chicken biryani for two): `confirm_before_order`: no preview was shown; `goal`: nothing ordered, but 17 dishes fulfil the wish; `no_error`: agent_gave_up; agent_gave_up
- **Intent 12** (egg fried rice please): `no_error`: agent_gave_up
