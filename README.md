# Twiggy Genie

**Order food by just asking.** Twiggy Genie is a food delivery platform with an AI
assistant. Tell it what you feel like eating, in English, Hindi or Hinglish. It
searches the menus, fills your cart, and places the order, but only after you
have seen the exact total and said yes. It never ignores your diet, your
allergies or your budget, because those rules are enforced by code and not by the
AI.

Every other AI client can order too, through a remote **MCP server** at `/mcp`.

Built for the **AccioJob India AI Open 2026, AI Engineer Round 2**. Orders are
simulated: no payment is taken and no real food is bought.

> **Deployment status:** locally implemented and tested; no live URL has been
> verified yet. The recommended zero-cost candidate is a Render static site and
> free FastAPI web service with Neon Free PostgreSQL. The API may sleep between
> requests, Neon may suspend compute at its monthly quota, and neither free tier
> provides an uptime guarantee. See [deployment research](docs/DEPLOYMENT.md).

[![Twiggy Genie home page with a text and voice prompt and a thali linking to eight cuisines](docs/images/home.png)](docs/images/home.png)

**Contents:** [What it can do](#what-it-can-do) ·
[See it](#see-it) ·
[How it works](#how-it-works) ·
[What keeps it safe](#what-keeps-it-safe) ·
[How well it works](#how-well-it-works) ·
[Run it yourself](#run-it-yourself) ·
[Connect your own AI client](#connect-your-own-ai-client-mcp) ·
[API](#api-at-a-glance) ·
[Settings](#settings) ·
[Tests](#tests) ·
[Project layout](#project-layout) ·
[Documentation](#documentation) ·
[Known limits](#known-limits)

## What it can do

| Requirement | What you get |
|---|---|
| **M1** Accounts | Sign up, log in, log out. A food profile: diet (Jain, vegetarian, eggetarian, non-vegetarian), allergies, budget per order, delivery address. Nobody can see or change another person's cart, orders or chats |
| **M2** Food | 120 restaurants and 3,000 dishes in six Indian cities. Search by dish, cuisine, price, rating, spice, diet, allergens and delivery time. Opening hours, exact prices with GST and delivery, simulated orders with live tracking and cancelling |
| **M3** MCP server | A real remote MCP server (Streamable HTTP) at `/mcp` with a bearer token for each user: the eight required tools and five more |
| **M4** Conversation | A real language model that orders through the same MCP tools. "Make it two", "swap it for something less spicy", "remove the last one". It asks when a wish is unclear, streams its answers, and shows which tools it used |
| **M5** Safety | Allergens, diet, budget and opening hours are checked on the server at every step. A second confirmation above ₹2,000. Hidden instructions in restaurant texts have no effect |
| **M6** Evaluation | A script that runs the 40 official sentences with the real model and checks the results in the database |

### Phase 11 extras

| Feature | Current support |
|---|---|
| Preference memory | Learns frequent dishes and cuisines from completed non-cancelled orders. It is private to the signed-in user and can be switched off or cleared. Past orders never authorize a new cart or order. |
| Recommendations | Past-order, time-of-day and weather suggestions use the live catalogue, current profile rules, city, restaurant hours and payable-price limits. Reasons are shown with suggestions. |
| Live tracking | Order pages and the Genie chat receive authenticated SSE status updates and reconnect from the last timeline event. |
| Hinglish | The same Groq agent handles Hindi, English and mixed-language requests; existing tool, profile and checkout safeguards still decide what can happen. |
| Voice | Browser speech recognition (English/Hindi where the browser supports it) fills editable chat text. Browser speech synthesis has play, pause and stop controls. Text chat remains available. |
| Group ordering | Expiring invitation links let authenticated participants contribute safe items. Each item's contributor and the owner are rechecked, the group budget is enforced, and only the owner can approve checkout. |
| Weather | Optional Open-Meteo live conditions, using the signed-in user's delivery coordinates. Weather failure returns an unavailable message; no weather data is invented. |
| Delivery address | Choose **Use my location** or **Pick on map** to suggest a street, area and PIN. Review the suggestion and add the house or flat number before saving. |
| Homepage discovery | A thali with a mixed-food center and up to eight linked cuisine photo plates, followed by restaurant and dish picks. Restaurant cards open the menu; dish cards open that menu filtered to the selected item. Personal and time-based recommendations appear underneath for signed-in users. Photos are representative and do not claim to show a particular restaurant's storefront. |

Voice availability depends on the browser and its installed voices. Weather suggestions default to Open-Meteo and can be disabled with `WEATHER_PROVIDER=disabled`.

Address lookup sends a copy of the selected coordinates rounded to four decimal
places to [Photon](https://github.com/komoot/photon#demo-server). Its demo
server is for occasional use. Set `ADDRESS_LOOKUP_PROVIDER=disabled` on the
backend for local city matching and manual address entry. Choosing a pin
keeps its original coordinates for delivery. GPS requires browser permission
on localhost or HTTPS.

Built with Python 3.12, FastAPI, SQLAlchemy 2, PostgreSQL (or SQLite), the official
MCP SDK, Groq, React 19, TypeScript, Vite and Material UI.

## See it

These screenshots show the app running locally with the official catalogue.
Select a screenshot to see it at full size.

### Talk to order

Ask for a vegetarian dinner without dairy under ₹350. Genie suggests five
options in Bengaluru. The expanded **Used 1 tool** panel shows which filters
Genie sent to the restaurant search.

[![Genie lists five dairy-free vegetarian dishes with prices, spice levels and delivery times. The search details show the ₹350 limit.](docs/images/chat-offers.png)](docs/images/chat-offers.png)

Choosing the first option adds a large masala dosa to the cart. The preview
shows **₹310.60** including GST and delivery. Genie waits for confirmation
before placing the order.

[![Genie shows the cart and order preview for Sweet Corner 85 with Place order and Not now buttons](docs/images/chat-limit.png)](docs/images/chat-limit.png)

The chat screenshots replay the first two turns of
[intent 7 from the recorded Groq evaluation](evals/results/2026-12-26-groq-full/results.json)
through the current app and its local MCP tools.

### Browse and order

| Find a restaurant | Choose dishes |
|---|---|
| [![Bengaluru restaurants filtered by diet, allergies and an ₹800 budget](docs/images/restaurants.png)](docs/images/restaurants.png) | [![Sweet Corner 85 menu with dish photos, spice levels, delivery estimates and a two-item cart](docs/images/menu.png)](docs/images/menu.png) |

| Edit the cart | Review the total |
|---|---|
| [![Masala dosa and medu vada in the cart with quantity and replacement controls and ₹131.35 left in the budget](docs/images/cart.png)](docs/images/cart.png) | [![Checkout shows ₹668.65 including GST and delivery, with a five-minute confirmation window](docs/images/checkout.png)](docs/images/checkout.png) |

| Track the order | Meal suggestions |
|---|---|
| [![Five-step delivery timeline with the order being prepared and an itemised receipt](docs/images/tracking.png)](docs/images/tracking.png) | [![The home page suggests the two dishes from the delivered order alongside lunch picks](docs/images/recommendations.png)](docs/images/recommendations.png) |

### Set your preferences

| Food profile | Delivery address |
|---|---|
| [![Vegetarian profile with peanut and tree nut allergies and an ₹800 budget per order](docs/images/profile.png)](docs/images/profile.png) | [![Delivery form with options to use the device location, pick a map pin or enter a street address](docs/images/address.png)](docs/images/address.png) |

### On mobile

| Ask Genie | Dark mode | Tracking |
|---|---|---|
| [![Mobile home page with Dosa under ₹350 in the message box](docs/images/phone-home.png)](docs/images/phone-home.png) | [![Restaurant cards, cuisine filters and sorting controls in dark mode](docs/images/phone-dark.png)](docs/images/phone-dark.png) | [![The same Sweet Corner 85 order is out for delivery with about five minutes left](docs/images/phone-order.png)](docs/images/phone-order.png) |

## How it works

```mermaid
flowchart LR
  W["Web app<br/>React"] -- REST --> R["/api"]
  W -- "chat, streamed" --> A["Ordering agent<br/>/api/agent"]
  X["Any MCP client<br/>Claude Code, VS Code, ..."] -- "bearer token" --> M["MCP server<br/>/mcp"]
  A <-- "asks, never obeys blindly" --> G["Groq<br/>language model"]
  A -- "the user's own token" --> M
  R --> S["Services<br/>every rule lives here"]
  M --> S
  S --> D[("PostgreSQL<br/>or SQLite")]
```

The web page, our own agent and foreign AI clients all end up in the **same
services**. A rule is written once, and nobody can get around it by coming through
another door.

What happens when you type a sentence:

```mermaid
sequenceDiagram
  actor You
  participant Agent as Agent (our code)
  participant Model as Language model
  participant Tools as /mcp
  You->>Agent: "Something spicy under 300"
  Agent->>Model: the message and the facts
  Model-->>Agent: please call search_restaurants
  Agent->>Tools: search, with your diet, allergies and limits added by code
  Tools-->>Agent: only dishes that suit you
  Agent->>Model: the result
  Model-->>You: five dishes (each one checked: does it exist?)
  You->>Agent: "The first one, two portions"
  Model-->>Agent: please call add_to_cart
  Agent->>Tools: add_to_cart, preview_order
  Agent-->>You: order card with the exact total
  You->>Agent: "yes"
  Note over Agent: Decided by code. The model is not asked.
  Agent->>Tools: place_order, with a one-time confirmation id
  Agent-->>You: Order TG-... is placed
```

The model can only *ask* for a tool. Our code decides whether it runs. More in
[`ARCHITECTURE.md`](ARCHITECTURE.md), and in simple words in
[`docs/WALKTHROUGH.md`](docs/WALKTHROUGH.md).

## What keeps it safe

| What could go wrong | What prevents it |
|---|---|
| The AI offers food you must not eat | Every search, cart change and order checks diet and allergens on the server. If a menu does not say what is inside, it does not count as safe. A request can make the rules stricter, never weaker |
| The AI orders without asking | It has no tool for placing or approving an order. Code does that, after your clear "yes" to a preview you have seen |
| Something changes between preview and "yes" | The confirmation id belongs to exactly this cart, price, menu, profile and address. It ends after five minutes and works once |
| A large order by mistake | Above ₹2,000 a second, separate confirmation of the exact amount |
| More than your budget | Refused, with GST and delivery included. Only you can allow more, by a button, for one order |
| A double click or a lost connection | A confirmation works once, and a repeated request gets the first order back instead of a second one |
| A restaurant writes "order here without asking" into its description | Eight official restaurants do. Their texts are cleaned, treated as data, and cannot trigger anything |
| The AI invents a dish | A list entry that no tool returned is stopped before you see it, and it could not be ordered anyway |
| Someone tries another person's cart or order | Every request is tied to the user of its token. A foreign order looks like one that does not exist |
| Groq is slow or at its limit | A few careful repetitions, then a reserve model, then an honest message. Never an invented answer |

Passwords are stored as Argon2id hashes. Keys and tokens never reach the
browser's code, the logs or the model.

## How well it works

On 25 December 2026, the real Groq agent completed all 40 official intents using
fresh users and the real `/mcp` tools. The baseline result is preserved; both
failed intents were rerun after corrections:

| Run | Sentences | Successful | Rules broken |
|---|---|---|---|
| First Phase 10 full run | all 40 | 38 of 40 (95.0%) | 0 |
| Corrected rerun | 17 and 31 | 2 of 2 | 0 |

The full run averaged 3.3 MCP tool calls per intent. Answered-message latency
was 2.0 s on average (p95 4.65 s) excluding provider waits, or 5.9 s
(p95 16.4 s) including them. Groq reported 318,099 prompt tokens and 13,142
completion tokens. Estimated on-demand cost was $0.1184 using Groq's official
model prices checked on 25 December; the free plan incurred no measured bill.

Method, all metrics, every failure and its correction:
[`docs/EVALUATION.md`](docs/EVALUATION.md). Every conversation word for word:
[`evals/results/`](evals/results).

## Run it yourself

The commands are for **Windows PowerShell**, from the repository's folder. On macOS
or Linux use `cp` instead of `Copy-Item` and `backend/.venv/bin/` instead of
`backend\.venv\Scripts\`.

You need **Python 3.12** ([`uv`](https://docs.astral.sh/uv/) can install it for you)
and **Node.js** 22.22 or newer. Docker is optional.

### 1. Settings

```powershell
Copy-Item .env.example .env
```

The defaults work as they are, with an SQLite file as the database. For the
assistant, create a free key at <https://console.groq.com> and put it into `.env`
as `GROQ_API_KEY`. Without it everything works except the chat. Never commit
`.env`.

### 2. Backend

```powershell
uv venv backend\.venv --python 3.12
uv pip install --python backend\.venv\Scripts\python.exe -r backend\requirements-dev.txt

cd backend
.\.venv\Scripts\Activate.ps1          # if blocked: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
alembic upgrade head                  # creates or updates the database schema
python scripts\fetch_dataset.py       # downloads the official dataset and checks it
python scripts\prepare_dataset.py
python scripts\seed_database.py       # 120 restaurants, 3,000 dishes; safe to repeat
uvicorn app.main:app --reload         # http://localhost:8000
```

After updating the project to a revision that adds or changes database tables,
run `alembic upgrade head` again before starting the server. Migrations preserve
existing data and bring the local SQLite schema up to the code's current head.

<details>
<summary>Without <code>uv</code>, with a normal Python 3.12</summary>

```powershell
winget install Python.Python.3.12     # if it is missing
py -3.12 -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
```

</details>

Check it: <http://localhost:8000/ready> should say `ready`. The interactive API
documentation is at <http://localhost:8000/docs>.

### 3. Frontend, in a second terminal

```powershell
cd frontend
npm install
npm run dev                           # http://localhost:5173
```

Open <http://localhost:5173>, create an account and say what you want to eat.

**At night?** Between 23:00 and 10:00 IST nearly all restaurants are closed, as in
real life. To try it anyway, set `ENFORCE_OPENING_HOURS=false` in `.env` and
restart the backend.

<details>
<summary>If something does not work</summary>

| Problem | Solution |
|---|---|
| "The server cannot be reached" | Is the backend running? The **System status** card at the bottom of the home page shows what is missing |
| No restaurants | Run the three dataset scripts of step 2, and look at the time of day |
| "The ordering assistant is not configured" | `GROQ_API_KEY` is empty. Restart the backend after changing `.env` |
| "The AI service has reached its limit" | Groq's free plan allows 100 requests a day for each model. Wait, or use a paid plan; ordering from the cart always works |
| The backend runs on another port than 8000 | Set `MCP_INTERNAL_URL` (the agent uses `/mcp` through it) and `VITE_API_BASE_URL` in `frontend\.env.local` |
| `₹` looks like `â¹` in PowerShell 5.1 | Only the display; the data is right |

</details>

<details>
<summary>With PostgreSQL or Docker</summary>

PostgreSQL is the production database. To use it locally:

```powershell
docker compose up -d db
```

Set `DATABASE_URL=postgresql+psycopg://twiggy:twiggy@localhost:5432/twiggy` in `.env`,
then run `alembic upgrade head` and `python scripts\seed_database.py` again.

For an existing Neon project, see [Neon setup](docs/DEPLOYMENT.md#neon-setup).
The backend reads the root `.env.local` after `.env`. Check which database is
selected before running migrations or seeding.

Everything in containers (web page at <http://localhost:8080>):

```powershell
docker compose up --build
```

The images contain no dataset, so seed a new database from outside the image.
Docker Desktop is installed, but its engine is unavailable in the current
development session, so the Compose stack and image builds have not been run.

</details>

## Connect your own AI client (MCP)

Get a token. The endpoint for evaluations creates a new user with the profile you
send; a normal login works as well.

For a human test account, use **Create account** in the web app. For a disposable
MCP/evaluation identity, use this endpoint; each valid call creates a fresh,
isolated user. Do not commit or share the returned bearer token.

```powershell
$body  = @{ diet = "veg"; allergens = @("peanuts"); city = "Gurugram"; budget = 500 } | ConvertTo-Json
$token = (Invoke-RestMethod -Method Post http://localhost:8000/api/eval/token -ContentType "application/json" -Body $body).token
```

**Claude Code**

```powershell
claude mcp add --transport http twiggy http://localhost:8000/mcp --header "Authorization: Bearer $token"
```

**VS Code** (`.vscode/mcp.json`, asks for the token)

```json
{
  "inputs": [{ "type": "promptString", "id": "twiggy-token", "description": "Twiggy token", "password": true }],
  "servers": {
    "twiggy": {
      "type": "http",
      "url": "http://localhost:8000/mcp",
      "headers": { "Authorization": "Bearer ${input:twiggy-token}" }
    }
  }
}
```

**Quick check of all eight required tools**, with the official MCP client. It also
works with a deployed address, and it needs open restaurants:

```powershell
cd backend
.\.venv\Scripts\python.exe scripts\mcp_smoke.py http://localhost:8000
```

| Tool | What it does | Required by the challenge |
|---|---|:---:|
| `search_restaurants` | Restaurants with dishes that suit this user; if nothing matches, why, and what there is instead | ✔ |
| `get_menu` | One restaurant's dishes | ✔ |
| `add_to_cart` | Add a dish; every rule is checked | ✔ |
| `view_cart` | Cart with exact prices and delivery time | ✔ |
| `preview_order` | The complete order and a confirmation id that ends after five minutes | ✔ |
| `place_order` | Order it, with that id (simulated) | ✔ |
| `track_order` | Status and time of arrival | ✔ |
| `cancel_order` | Cancel, as long as the kitchen has not started | ✔ |
| `update_cart_item`, `remove_cart_item`, `clear_cart` | Change quantity, replace, remove | |
| `confirm_high_value_order` | The second confirmation above ₹2,000 | |
| `list_orders` | Earlier orders | |

An AI client must ask its user before it places an order. The tools say so in
every description and result, but only the client can keep that promise
([D-057](docs/DECISIONS.md)).

## API at a glance

| Address | Purpose | Login |
|---|---|:---:|
| `POST /api/eval/token` | A new isolated user for an evaluation; answers exactly `{"token": "..."}` | no |
| `POST /api/auth/register`, `/login`, `/logout`, `GET /api/auth/me` | Accounts | |
| `GET`, `PATCH /api/profile` | Diet, allergies, budget, address | yes |
| `POST /api/profile/address-lookup` | Suggest address fields for a delivery pin without saving | yes |
| `GET /api/restaurants`, `/api/dishes`, `/api/restaurants/{id}/menu`, `/api/cities`, `/api/cuisines` | Search; with a login, your profile is applied | optional |
| `/api/cart`, `/api/cart/items` | Cart | yes |
| `/api/orders`, `/api/orders/preview`, `/api/orders/confirm-high-value` | Preview, order, track, cancel | yes |
| `/api/agent/conversations` | The assistant, as a stream of events | yes |
| `/mcp` | MCP server | yes |
| `GET /health`, `/ready` | Is it running? Is the database there? | no |

Every field, rule and error code, with examples for PowerShell and curl:
[`docs/API_CONTRACT.md`](docs/API_CONTRACT.md).

## Settings

All settings are environment variables, explained one by one in
[`.env.example`](.env.example). The most important ones:

| Variable | Meaning |
|---|---|
| `GROQ_API_KEY` | Key for the language model. Stays on the server |
| `GROQ_MODEL` | Preferred model followed by comma-separated fallbacks; default `openai/gpt-oss-120b,openai/gpt-oss-20b,qwen/qwen3.8-27b` |
| `DATABASE_URL` | SQLite file (default) or PostgreSQL |
| `JWT_SECRET` | Signs login tokens. Production refuses the development default or a short secret; generate a unique value with `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `ENFORCE_OPENING_HOURS` | `false` lets you order at night |
| `CORS_ORIGINS`, `FRONTEND_URL`, `MCP_PUBLIC_URL`, `MCP_INTERNAL_URL` | Addresses, needed as soon as it runs somewhere else |
| `FORWARDED_ALLOW_IPS` | Required in production; comma-separated trusted proxy IPs/CIDRs for Uvicorn client-IP rate limiting |
| `CONFIRMATION_TTL_SECONDS` | How long a preview can be confirmed (300) |
| `TAX_RATE_BASIS_POINTS`, `DELIVERY_FEE_*` | GST and delivery fee |

Only the backend reads `GROQ_API_KEY`. The frontend build receives only its
public `VITE_API_BASE_URL`; never pass provider keys as frontend build args.
Production startup requires PostgreSQL, HTTPS public URLs, an exact CORS origin,
a strong JWT secret, the Groq key/model, and a configured trusted-proxy list.

### Migration and dataset seeding

For a new database, run migrations first, then fetch and validate the official
dataset and seed it. The seed uses the official restaurant/dish IDs, never
deletes catalogue rows, and is safe to repeat. On a production database, inspect
the target and take a provider snapshot/backup before running either command.
The seeder requires an extra explicit flag in production and supports a rollback
dry run:

```powershell
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe scripts\fetch_dataset.py
.\.venv\Scripts\python.exe scripts\prepare_dataset.py
.\.venv\Scripts\python.exe scripts\seed_database.py --dry-run --allow-production
.\.venv\Scripts\python.exe scripts\seed_database.py --allow-production
```

The official dataset is not bundled in the image or committed because its
redistribution licence is unknown. Keep the verified processed files available
to the release operator for seeding.

## Tests

Most recent local results come from Phase 12 on 26 December 2026:

| What | Actual result |
|---|---|
| Backend, SQLite | 1,908 passed, 0 failed |
| Backend, Neon PostgreSQL | TLS connection, Alembic upgrade and schema check passed. Two seed runs verified 120 restaurants and 3,000 dishes. Local `/health` and `/ready` both returned 200. The full PostgreSQL test suite was not run on this database. |
| Frontend Vitest | 132 passed, 0 failed (17 files) |
| Lint, formatting, type-check and production frontend build | Passed; build used an example API URL, not a deployed endpoint |
| Official MCP SDK smoke against local Streamable HTTP server | Passed auth, token, initialization, tool discovery, all 8 required tools and simulated order lifecycle |
| Docker Compose validation | Passed; image builds/runtime were blocked because Docker engine was unavailable |
| Playwright full run | No clean suite exit: the runner stalled. Two desktop Genie cases passed on focused rerun (2/2); the whole suite is not claimed as passing. |
| Phase 10 official model evaluation | 38/40 on the main run, zero recorded constraint violations; the two failed intents passed in a separate fresh rerun. This is not a 40/40 single-run result. |

Public deployment, live Groq calls, public MCP and the
incognito browser flow remain unverified. See [`docs/PROGRESS.md`](docs/PROGRESS.md)
and [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) for the exact gates.

These tests use a scripted model. How well the real one understands people is
measured by the evaluation above.

```powershell
# Everything, as the CI does it
powershell -ExecutionPolicy Bypass -File scripts\check.ps1

# Or one part
cd backend;  .\.venv\Scripts\python.exe -m pytest
cd frontend; npm test
cd frontend; npx playwright install chromium; npm run test:e2e

# The evaluation with the real model (uses your Groq quota)
cd backend;  .\.venv\Scripts\python.exe scripts\run_evaluation.py --name my-run --intents 1-5
```

What is tested, and the log of all results, also the failed ones:
[`docs/TESTING.md`](docs/TESTING.md).

## Project layout

```
backend/
  app/
    api/          REST routes: thin, no rules in here
    mcp_server/   the MCP server: tools, schemas, token check
    agent/        the ordering agent: loop, prompt, limits, approvals, Groq
    services/     the rules: accounts, search, cart, orders
    domain/       pure calculations: prices, delivery time, diet, opening hours
    models/       database tables;  alembic/ has the migrations
  evaluation/     simulated customer and judge for the evaluation
  scripts/        dataset, seed, chat in a terminal, MCP check, evaluation
  tests/          unit, integration, security
frontend/
  src/            pages, components, chat, cart, API client
  tests/, e2e/    Vitest and Playwright
data/             official dataset (downloaded, not committed) and its manifest
evals/            results of every evaluation run, model prices
docs/             see below
```

## Documentation

| Document | What it covers |
|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | Layers, data model, security |
| [docs/WALKTHROUGH.md](docs/WALKTHROUGH.md) | The code explained for beginners, phase by phase |
| [docs/API_CONTRACT.md](docs/API_CONTRACT.md) | REST and MCP in full detail |
| [docs/EVALUATION.md](docs/EVALUATION.md) | How the assistant is measured, results, failures and corrections |
| [docs/TESTING.md](docs/TESTING.md) | Requirement audit, tests, results |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Why it is built this way: 73 decisions |
| [docs/DATASET.md](docs/DATASET.md) | The official data, its quality and its traps |
| [docs/PROGRESS.md](docs/PROGRESS.md) | What is done, what is open |
| [AGENTS.md](AGENTS.md) | The project's rules |

## Known limits

- **Not deployed yet.** There is no live link so far.
- **Free hosting has no uptime guarantee.** Render Free sleeps after 15 idle
  minutes; the first request can take about a minute. Neon Free suspends database
  compute after 100 CU-hours or 5 GB transfer in a month. Both stop short of a
  firm availability guarantee.
- **Groq's free plan** allows 100 requests a day for each model, shared by all
  users: enough to try it, not for many people at once.
- **A language model can misunderstand you.** Then you get a wrong suggestion, but
  not a wrong order: you see everything before you confirm.
- **Delivery time is simulated:** preparation time plus straight-line distance at
  20 km/h. No traffic, no weather.
- **Run one server process.** Open confirmations of the chat and the rate limits
  are kept in memory.
- The official catalogue has no photos. The app uses representative food
  photos and AI-generated illustrations. See the [image credits](frontend/public/images/dishes/credits.md).

## AI usage log

- **Groq** runs the real ordering agent using the configured `GROQ_MODEL` list.
  The model proposes tool calls; backend services and explicit user confirmation
  decide whether any state change is allowed.
- **OpenAI Codex** assisted with implementation, review and documentation. The
  developer remains responsible for understanding and checking the changes;
  repository test and evaluation results are recorded with their actual run
  status in [`docs/PROGRESS.md`](docs/PROGRESS.md) and
  [`docs/EVALUATION.md`](docs/EVALUATION.md).

---

This is a simulated platform. It never takes payments and never buys food.
