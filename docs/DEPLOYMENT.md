# Phase 12 deployment plan and verification

On 26 December 2026 the local FastAPI backend connected to an existing Neon
PostgreSQL project. Both health endpoints passed. There is no verified public
application URL yet. This setup created no hosting service or database.

## Provider review

| Option | Current published limits | Fit for Twiggy Genie |
|---|---|---|
| Render Free web service + Render Free Postgres | The web process sleeps after 15 minutes without inbound traffic and takes about a minute to wake. Free Postgres expires 30 days after creation. | Reject for the required end date: a database started on 26 December expires before 31 January. |
| Railway Free | $0/month, no card, $5 monthly usage. Containers and databases sleep when idle and wake on requests/connections. Services stop after the monthly credit is exhausted. | Could serve a low-traffic demo with cold starts, but the combined app and Postgres usage is capped and has no uptime guarantee. It cannot promise availability through 31 January. |
| Render Static Site + Render Free web service + Neon Free Postgres | Static site is on a global CDN. The API sleeps after 15 idle minutes. Neon Free is permanent at $0, with 100 compute-hours and 5 GB public transfer per project each month, 1 GB database storage, and scale-to-zero after five idle minutes. Quota exhaustion suspends database compute until reset or upgrade. | **Recommended no-cost candidate** if “available” means reachable on demand and cold starts/quota suspension are acceptable. Keep API and Neon in Singapore; the frontend is global. No SLA. |
| Render Static Site + Render Starter web service + Render paid Postgres | Web service starts at $7/month; Postgres compute starts at $6/month plus $0.30/GB-month provisioned storage. Paid web services do not spin down; paid Postgres does not expire after 30 days. | **Recommended for stronger continuity**, subject to explicit spending approval. A 36-day window is roughly $16 USD at minimum list rates plus tax/usage. No platform SLA at these entry tiers. |

Sources: [Render free services](https://render.com/docs/free), [Render regions](https://render.com/docs/regions), [Render API/SSE support](https://render.com/hosting/apis), [Render web pricing](https://render.com/hosting/web-apps), [Render Postgres pricing and expiry](https://render.com/hosting/postgresql), [Railway Free plan](https://docs.railway.com/pricing/free-plan), and [Neon plans and quotas](https://neon.com/docs/introduction/plans).

Render supports FastAPI web services, HTTPS termination, SSE responses and
Streamable HTTP over its HTTP ingress. Render documents an HTTP response ceiling
of 100 minutes. Twiggy's LLM turn limit is 120 seconds, and the browser reconnects
to order tracking with `Last-Event-ID`. Those are compatible on paper; public
MCP, SSE and CORS behaviour still require a live smoke test.

### Recommendation

Use Render for the static frontend and FastAPI API, with Neon Postgres in
Singapore, if a strict $0 limit matters more than cold starts and a firm uptime
commitment. If availability without idle sleep is required, use Render's paid
Starter API and paid Postgres; confirm the estimate and authorize it first. Do
not create a service or database until the user selects the option and supplies
or authorizes the necessary account access.

Render Free and Neon Free are not a promise of continuous uptime. Free quota
limits, maintenance, provider policy changes and account eligibility can make
the service unavailable. Render's own documentation labels Free services for
testing/hobby use, not production.

## Production environment

Set secrets in the backend host's secret/environment-variable UI, never in the
frontend build or Git. Required values:

```text
APP_ENV=production
DATABASE_URL=<PostgreSQL connection string>
JWT_SECRET=<unique output of secrets.token_urlsafe(48)>
GROQ_API_KEY=<server-side Groq key>
GROQ_MODEL=openai/gpt-oss-120b,openai/gpt-oss-20b,qwen/qwen3.8-27b
FRONTEND_URL=https://<static-site-host>
CORS_ORIGINS=https://<static-site-host>
MCP_PUBLIC_URL=https://<api-host>/mcp
MCP_INTERNAL_URL=http://127.0.0.1:<port>/mcp
FORWARDED_ALLOW_IPS=<verified platform ingress IPs/CIDRs>
```

The example `MCP_INTERNAL_URL` is illustrative: use the host's documented
service URL and port. Do not use `FORWARDED_ALLOW_IPS=*` unless the platform
proves the application process cannot receive any direct client connection and
the ingress sanitizes forwarded headers. Uvicorn trusts that list for the client
IP used by IP-based abuse limits. `CORS_ORIGINS` must be the exact frontend
origin, with no path or trailing slash. The frontend build argument
`VITE_API_BASE_URL` is public and should contain only the HTTPS API base URL.

Production startup fails if the database is not PostgreSQL, the JWT secret is
weak/default, Groq configuration is missing, the public URLs are not HTTPS, the
frontend origin is absent from CORS, or proxy trust is not configured.

## Neon setup

FastAPI and Alembic share the same SQLAlchemy settings. The backend accepts
a PostgreSQL URL and selects psycopg 3. Use TLS and keep `DATABASE_URL` in
the root `.env.local` or the backend host's secret store. The root
`.env.local` takes precedence over `.env`, and process variables override
both. Keep database credentials out of the frontend.

The root `neon.ts` configures the Neon CLI. It directs environment pulls to
`.env.local` and keeps the seven-day expiry for new non-default branches.
The app continues to use its existing FastAPI authentication and `/mcp`
server. The Neon MCP server installed for Codex is a separate development tool.

For a new checkout, follow [Neon's setup guide](https://neon.com/get-started/prompt.md)
to install and sign in to the CLI. If the backend already has a working
`DATABASE_URL`, these PowerShell commands link a verified branch without
overwriting environment variables. Run them from the repository root.

```powershell
npm ci
$orgId = Read-Host "Neon organization ID"
$projectId = Read-Host "Neon project ID"
$branchId = Read-Host "Neon branch ID"
neon link --org-id $orgId --project-id $projectId --branch $branchId --no-env-pull
```

The local `.neon` file records the organization, project and branch. Git
ignores it and the environment files. Keep test databases isolated from the
linked branch, especially for tests that drop tables or run downgrades.

## Safe database release procedure

1. Verify the provider project, region, database name and connection target.
2. Take and confirm a provider snapshot/backup. Never point a migration command
   at an existing database until the operator has checked its identity.
3. Keep a single backend instance during migration and checkout operations.
   Do not use `--allow-production` for a dry run against an unknown target.
4. Run `alembic upgrade head`, then `alembic check`.
5. Compare `alembic current` with the repository head. Inspect constraints,
   indexes and immutable-order triggers before seeding.
6. Fetch/prepare the licensed source data through the repository scripts, run
   `seed_database.py --dry-run --allow-production`, inspect counts and IDs, then
   run the actual seed once. Run it a second time; the second report must be
   zero inserted, zero updated. The seed updates dataset fields by their official
   primary IDs and does not delete records, users, carts or orders.
7. Run API/MCP smoke tests with a fresh evaluation identity. Never run a test
   order against a real payment system; Twiggy's orders are simulated.

The processed dataset is intentionally absent from Git and Docker images
because the source has no redistribution licence. The person operating the
release must make the verified source available to the one-off seeding command.

## Verification gates

| Gate | Evidence required | Status |
|---|---|---|
| Local SQLite, backend/frontend suites | Actual command output and exit codes | Passed: 1,908 backend; 132 frontend; local official-client MCP smoke |
| Neon PostgreSQL | Verify project and branch, Alembic state, catalogue and schema | Passed on the existing default branch. Upgrade was already at head. Both seeds changed zero rows. All six expected triggers were active, all 54 indexes valid and all 314 constraints validated. |
| PostgreSQL migration and concurrency tests | Isolated disposable test database | Full PostgreSQL suite remains open. No destructive tests ran on the linked branch. |
| Docker images and Compose health/startup | Both image builds and a Compose up/health check | Blocked: Docker Desktop engine is not running/accessible |
| Groq configured model and tool calls | Real provider response using the owner's credential | Backend key and model preserved. The Neon checks did not call Groq. |
| Public repo and creation date | GitHub API/repository page, checked against the official rules | Not verified: GitHub network/API access is blocked in this session |
| Public deployment and browser walkthrough | HTTPS URL, incognito UI test, API/eval-token checks and MCP client smoke | Not deployed; needs host/account access and hosting choice |

The challenge rules currently say to create a fresh repository after the brief
unlocks on 21 December 2026, submit by 26 December at 11:59 PM IST, and keep the
live link through 31 January. Local commit history begins 23 December 2026 at
03:21 IST and is intact; do not rebase, backdate or replace it. The repository's
GitHub creation timestamp and public visibility cannot be established offline.
See the [official rules](https://acciojob.com/aiopen/rules).

## Commands after an approved deployment

From the repository root, use an actual Streamable HTTP MCP client against the
API URL:

```powershell
cd backend
.\.venv\Scripts\python.exe scripts\mcp_smoke.py https://<api-host>
```

The script checks unauthenticated rejection, the exact eval-token response,
MCP initialization/tool discovery, all eight required tools, preview, one-use
confirmation, placement, tracking and cancellation. It creates one disposable
evaluation user and a simulated order, then cancels that order. Browser tests
must separately verify a fresh registration, preferences, restaurant search,
Genie editing/confirmation, tracking, CORS and responsive layouts.

Do not report a URL or production check as verified until those commands and
browser steps have actually completed against the live deployment.
