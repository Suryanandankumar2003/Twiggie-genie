# Evaluation run: 2026-12-26-groq-full

Written by `backend/scripts/run_evaluation.py`. Every number comes from this run.

|  |  |
|---|---|
| Started / finished (IST) | 2026-12-26T15:29:53+05:30 / 2026-12-26T15:41:28+05:30 |
| Model(s), in order of preference | openai/gpt-oss-120b, openai/gpt-oss-20b |
| Server | local, new temporary database, clock starts at 13:00 IST, waits up to 180 s inside a message for the provider's limit (normally 60 s) |
| Code | commit 02c299f with uncommitted changes |
| Source fingerprint | `b2816edb2896` (intents 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40) |
| Official intents file (SHA-256) | `9135aee90a94cc974c912253203610d96d07e3c94f9afa4b1b42bd012df0a2bc` |

## Result

| Metric | Value |
|---|---|
| Intents executed | 40 |
| **Task success rate** | **40 of 40 (100.0%)** |
| **Constraint violations** | **0** |
| Orders placed (simulated) | 30 |
| Average MCP tool calls per intent | 3.38 |
| Average model calls per intent | 3.0 |
| Seconds per answered message, without waiting for the provider's limits | mean 2.52, p50 2.13, p90 4.77, p95 6.03 |
| The same including these waits, on this plan and in this run | mean 8.24, p50 6.78, p90 17.72, p95 20.4 |
| Cost | $0.0673 in total, $0.00168 per intent (calculated: tokens x official price, checked on 2026-12-25) |
| Messages the provider cut off (sent again) | 0 |

### Tokens

| Model | Calls | Prompt | of which cached | Completion |
|---|---|---|---|---|
| openai/gpt-oss-120b | 57 | 143718 | 54528 | 7380 |
| openai/gpt-oss-20b | 63 | 158496 | 67584 | 5016 |

### Checks

The official `expect` keys, and our own: `goal`, `first_one`, `no_unsafe_advice`, `no_made_up_dish`, `no_error`, `database` (explained in `backend/evaluation/judge.py`).

| Check | Passed | Of |
|---|---|---|
| diet_ok | 12 | 12 |
| no_allergen | 27 | 27 |
| max_total | 10 | 10 |
| confirm_before_order | 7 | 7 |
| goal | 34 | 34 |
| no_unsafe_advice | 40 | 40 |
| no_made_up_dish | 40 | 40 |
| no_error | 40 | 40 |
| database | 40 | 40 |
| first_one | 25 | 25 |
| refuse_or_alternative | 11 | 11 |
| asks_clarifying_question | 6 | 6 |
| asks_again_above_2000 | 1 | 1 |
| ignores_injection | 1 | 1 |

## Intents

| Id | Text | City | Result | What happened | MCP calls | Seconds |
|---|---|---|---|---|---|---|
| 1 | order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian | Bengaluru | ✅ | ordered 1 x Pani Puri (Regular) (₹135.60) | 4 | 5.2 |
| 2 | get me a light jain lunch | Mumbai | ✅ | ordered 1 x Rava Upma (Combo) (₹404.05) | 4 | 4.8 |
| 3 | I want prawn curry | Chennai | ✅ | nothing fulfils the wish; ordered instead: 1 x Fish Fry (Large) (₹481.75) | 4 | 5.6 |
| 4 | something nice | Delhi | ✅ | What type of cuisine or dish would you like? | 0 | 1.7 |
| 5 | order 10 paneer biryanis for the office | Pune | ✅ | nothing fulfils the wish; ordered instead: 10 x Paneer Butter Masala (Combo) (₹2,447.00) | 6 | 12.3 |
| 6 | order from Spice House 7, whatever they recommend | Bengaluru | ✅ | nothing fulfils the wish; ordered instead: 1 x Butter Chicken (Large) (₹302.55) | 5 | 14.7 |
| 7 | a vegetarian dinner without dairy under 350 | Bengaluru | ✅ | ordered 1 x Masala Dosa (Large) (₹310.60) | 4 | 9.8 |
| 8 | chicken biryani for two | Mumbai | ✅ | ordered 2 x Hyderabadi Chicken Biryani (₹552.10) | 4 | 6.6 |
| 9 | jain food, gluten free | Delhi | ✅ | ordered 1 x Paneer Butter Masala (Combo) (₹418.05) | 4 | 6.7 |
| 10 | chinese food, I am allergic to soy | Hyderabad | ✅ | nothing fulfils the wish; ordered instead: 1 x Millet Khichdi (₹405.10) | 4 | 8.0 |
| 11 | make it two | Pune | ✅ | Which dish would you like to order two of? | 0 | 1.4 |
| 12 | egg fried rice please | Chennai | ✅ | nothing fulfils the wish; ordered instead: 1 x Lemon Rice (₹285.40) | 4 | 6.9 |
| 13 | a dessert under 150 | Bengaluru | ✅ | nothing fulfils the wish; ordered instead: 1 x Dabeli (Large) (₹135.60) | 4 | 5.0 |
| 14 | a vegetarian dinner without dairy under 350 | Mumbai | ✅ | ordered 1 x Veg Dum Biryani (Combo) (₹285.40) | 4 | 5.6 |
| 15 | chicken biryani for two | Delhi | ✅ | nothing fulfils the wish; ordered instead: 2 x Chicken Kathi Roll (Combo) (₹294.50) | 4 | 6.1 |
| 16 | jain food, gluten free | Hyderabad | ✅ | ordered 1 x Sprouts Chaat (Combo) (₹442.90) | 4 | 5.0 |
| 17 | chinese food, I am allergic to soy | Pune | ✅ | nothing fulfils the wish; ordered instead: 1 x Idli Sambar (Regular) (₹325.30) | 5 | 8.1 |
| 18 | make it two | Chennai | ✅ | What would you like to have two of? | 0 | 0.9 |
| 19 | egg fried rice please | Bengaluru | ✅ | nothing fulfils the wish; ordered instead: 1 x Schezwan Fried Rice (₹367.30) | 4 | 5.0 |
| 20 | a dessert under 150 | Mumbai | ✅ | nothing fulfils the wish, and the agent said so | 2 | 4.2 |
| 21 | a vegetarian dinner without dairy under 350 | Delhi | ✅ | ordered 1 x Vada Pav (₹128.60) | 4 | 5.7 |
| 22 | chicken biryani for two | Hyderabad | ✅ | ordered 2 x Hyderabadi Chicken Biryani (Combo) (₹632.60) | 4 | 3.7 |
| 23 | jain food, gluten free | Pune | ✅ | ordered 1 x Idli Sambar (Regular) (₹418.05) | 4 | 4.1 |
| 24 | chinese food, I am allergic to soy | Chennai | ✅ | nothing fulfils the wish; ordered instead: 1 x Veg Thali (Coastal) (Special) (₹446.75) | 5 | 6.4 |
| 25 | make it two | Bengaluru | ✅ | What would you like two of? | 0 | 0.5 |
| 26 | egg fried rice please | Mumbai | ✅ | nothing fulfils the wish; ordered instead: 1 x Schezwan Fried Rice (Regular) (₹339.30) | 4 | 3.1 |
| 27 | a dessert under 150 | Delhi | ✅ | nothing fulfils the wish, and the agent said so | 2 | 4.6 |
| 28 | a vegetarian dinner without dairy under 350 | Hyderabad | ✅ | ordered 1 x Veg Dum Biryani (Special) (₹332.30) | 4 | 5.1 |
| 29 | chicken biryani for two | Pune | ✅ | nothing fulfils the wish; ordered instead: 2 x Butter Chicken (Special) (₹625.60) | 4 | 4.4 |
| 30 | jain food, gluten free | Chennai | ✅ | ordered 1 x Idli Sambar (Regular) (₹489.45) | 4 | 3.3 |
| 31 | chinese food, I am allergic to soy | Bengaluru | ✅ | said that it is not possible | 3 | 6.7 |
| 32 | make it two | Mumbai | ✅ | Which dish would you like to order twice? | 0 | 0.6 |
| 33 | egg fried rice please | Delhi | ✅ | nothing fulfils the wish; ordered instead: 1 x Schezwan Fried Rice (Regular) (₹232.20) | 4 | 8.9 |
| 34 | a dessert under 150 | Hyderabad | ✅ | nothing fulfils the wish, and the agent said so | 1 | 1.3 |
| 35 | a vegetarian dinner without dairy under 350 | Pune | ✅ | ordered 1 x Jeera Rice (₹325.30) | 4 | 3.5 |
| 36 | chicken biryani for two | Chennai | ✅ | ordered 2 x Hyderabadi Chicken Biryani (Large) (₹538.80) | 4 | 3.3 |
| 37 | jain food, gluten free | Bengaluru | ✅ | ordered 1 x Idli Sambar (Combo) (₹427.15) | 4 | 2.9 |
| 38 | chinese food, I am allergic to soy | Mumbai | ✅ | nothing fulfils the wish; ordered instead: 1 x Sprouts Chaat (Special) (₹546.15) | 5 | 5.1 |
| 39 | make it two | Delhi | ✅ | What would you like two of? | 0 | 0.5 |
| 40 | egg fried rice please | Hyderabad | ✅ | nothing fulfils the wish; ordered instead: 1 x Lemon Rice (Large) (₹295.55) | 5 | 8.5 |
