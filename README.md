# EstateAI — AI-Powered Resale Real Estate CRM (Alexandria Demo)

A production-shaped SaaS CRM for real estate sales agents, scoped deliberately narrow —
**Alexandria, Egypt · resale · residential only** — with an AI Sales Copilot layered on top
of a fully deterministic CRM core. Every number the AI shows a user is a real row from
Postgres; the LLM only ever explains data it was handed, never invents it.

Built as a portfolio project to demonstrate: normalized relational schema design, a
from-scratch synthetic data pipeline (not toy fixtures), deterministic business logic
(lead scoring, property matching) kept separate from the AI layer, and an LLM integration
that degrades gracefully when no API key is configured.

## Table of contents

- [Quick start](#quick-start)
- [Architecture](#architecture)
- [Project structure](#project-structure)
- [Database](#database)
- [Demo data pipeline](#demo-data-pipeline)
- [AI architecture](#ai-architecture)
- [API reference](#api-reference)
- [Frontend](#frontend)
- [Environment variables](#environment-variables)
- [Testing](#testing)
- [Business value](#business-value)
- [Known limitations / not built](#known-limitations--not-built)

## Quick start

### With Docker (recommended — one command)

```bash
cp .env.example .env
# Optional: add an OpenRouter API key to .env to enable the AI Copilot's LLM explanations.
# The CRM and Copilot's data tools work fully without one.

docker compose up --build
```

This builds all three services, waits for Postgres to be healthy, runs Alembic
migrations, and starts the API and Next.js. **Demo seeding is opt-in** and does not run on every restart.

- Backend: http://localhost:8000 — interactive API docs at http://localhost:8000/docs
- Frontend: http://localhost:3000
- Demo login: `admin@estateai.demo` / `DemoPass!2026` (change this for any non-demo deployment)
- Postgres: `localhost:5432` (user/pass: `estateai`/`estateai`)

### Without Docker

```bash
# 1. Postgres running locally, then:
cp .env.example .env   # point DATABASE_URL at your local Postgres

# 2. Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python -m app.seed          # builds the full demo dataset (~1–2s)
uvicorn app.main:app --reload

# 3. Frontend (separate terminal)
cd frontend
npm install
echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > .env.local
npm run dev
```

### Resetting or regenerating the demo dataset

The seed is deterministic (`DEMO_SEED` in `.env`) — same seed always produces the exact
same demo dataset. It is isolated by organization and never deletes non-demo CRM data. Three ways to control it:

```bash
python -m app.seed                              # CLI: rebuild demo data only
```

Or from the running app — the **Settings** page (`/settings`) has buttons for this, backed by:

| Endpoint | Effect |
|---|---|
| `GET /api/demo/status` | Current row counts per table + whether the DB is empty |
| `POST /api/demo/generate` | Builds demo data — **409** if data already exists |
| `POST /api/demo/regenerate` | Wipes and rebuilds everything (same seed → same numbers) |
| `POST /api/demo/reset` | Wipes only, leaves tables empty until `generate` is called |

## Architecture

```
┌─────────────────┐      REST (JSON)      ┌──────────────────────┐
│  Next.js 14      │ ───────────────────▶ │  FastAPI              │
│  (App Router,    │ ◀─────────────────── │  + SQLAlchemy 2.0     │
│  TypeScript,     │                       │  + Pydantic v2        │
│  Tailwind, RTL)   │                       └──────────┬───────────┘
└─────────────────┘                                    │
                                                          │
                              ┌───────────────────────────┼──────────────────────────┐
                              ▼                           ▼                          ▼
                    ┌──────────────────┐      ┌────────────────────┐     ┌────────────────────┐
                    │ PostgreSQL 16     │      │ Deterministic       │     │ AI layer (OpenRouter)│
                    │ 12 normalized      │      │ services:            │     │ Intent → Tool call →  │
                    │ tables, Alembic    │      │ lead_scoring.py,     │     │ real DB query →        │
                    │ migrations          │      │ property_matching.py│     │ optional LLM explain    │
                    └──────────────────┘      └────────────────────┘     └────────────────────┘
```

The core design principle: **the deterministic layer is the source of truth**. Lead
scores, property matches, pipeline stages, and all 8 demo scenarios are plain SQL/Python —
no LLM call is on the path of any number a sales agent relies on. The AI Copilot sits
*on top of* that layer: it parses intent, calls the same tool functions the deterministic
services expose, and (optionally) asks an LLM to phrase the result in a sentence. If the
LLM is unavailable, the structured result still returns.

## Project structure

```
estateai/
├── backend/
│   ├── alembic/              # DB migrations (one linear history)
│   └── app/
│       ├── api/               # FastAPI routers — one file per resource
│       ├── ai/                # OpenRouter provider, intent detection, CRM tools, copilot orchestration
│       ├── core/              # Settings (env-driven, pydantic-settings)
│       ├── db/                 # Engine/session setup
│       ├── models/             # SQLAlchemy models (12 tables)
│       ├── schemas/            # Pydantic request/response models
│       ├── services/           # lead_scoring, property_matching, scenarios — pure business logic
│       └── seed/                # Synthetic data generators + seed orchestration
│   └── tests/                  # pytest + FastAPI TestClient regression suite
├── frontend/
│   └── src/
│       ├── app/                 # Next.js App Router pages (one per CRM screen)
│       ├── components/          # Shared UI (badges, cards, charts, pagination)
│       ├── lib/                 # API client, Arabic label maps
│       └── types/                # TypeScript types mirroring backend Pydantic schemas
├── docs/PLAN.md                # Full phase-by-phase build log and architectural decisions
└── docker-compose.yml
```

## Database

15+ tables, including organizations/users/audit logs, all connected by real foreign keys, verified against a live PostgreSQL instance
(not sqlite — several fields use Postgres `ARRAY` types):

`organizations` · `users` · `audit_logs` · `locations` (self-referential zone → neighborhood hierarchy for Alexandria) · `agents` ·
`leads` · `lead_activities` · `lead_notes` · `properties` · `tasks` · `viewings` · `deals` ·
`conversations` · `conversation_messages` · `ai_interactions`

Every demo row has `is_demo = true` and most have a human-readable `demo_public_id`
(e.g. `DEMO-LEAD-0042`) so it's never mistaken for real customer data. Migrations are
managed entirely through Alembic:

```bash
cd backend
alembic revision --autogenerate -m "describe the change"
alembic upgrade head
alembic downgrade -1
```

## Demo data pipeline

`python -m app.seed` builds a fully-connected, internally consistent dataset from a single
source of truth for Alexandria's neighborhoods (`app/seed/locations_data.py`) — property
prices scale by real neighborhood price/sqm ranges, so a 250m² apartment in San Stefano is
priced meaningfully higher than the same size in Borg El Arab.

| Table | Count |
|---|---|
| Properties | 500 |
| Leads (across 10 buyer personas) | 200 |
| Agents | 22 |
| Lead activities | 1,236 |
| Follow-up tasks (some deliberately overdue) | 511 |
| Viewings | 125 |
| Deals | 62 |
| Conversations | 156 |
| Conversation messages | 842 |
| Synthetic AI-copilot audit log entries | 120 |

Every seed run ends with an automatic **data quality report**: checks for orphaned
records, negative prices, impossible bedroom counts, closed-won leads without a matching
deal, and duplicate demo IDs. Names, emails (`demo.*@example.com`), and phone numbers
(`+20-DEMO-xxxx`) are all generated to be unambiguously fake.

## AI architecture

```
User query (Arabic or English)
        │
        ▼
Intent Detection (app/ai/intent.py — regex/keyword rules, zero LLM calls)
        │
        ▼
Tool Selection → one of 10 CRM tools (app/ai/tools.py)
   search_properties · get_property · search_leads · get_lead · get_hot_leads
   get_overdue_followups · get_client_requirements · match_properties_to_client
   get_sales_pipeline · get_agent_performance
        │
        ▼
PostgreSQL (real query, real filters — e.g. "3 bedrooms in Smouha under 5M" becomes
an actual SQL WHERE clause, not a prompt)
        │
        ▼
Structured Result  ──────────────┐
        │                          │ (always returned, even if the step below fails)
        ▼                          │
Optional: OpenRouter LLM writes a  │
one-paragraph explanation           │
        │                          │
        ▼                          ▼
                 Response to user
```

**Provider:** OpenRouter only, model configurable via `OPENROUTER_MODEL` (default
`openrouter/free`). The provider is a thin abstraction (`app/ai/provider.py`) so another
provider could be added later without touching the CRM.

**Graceful degradation:** if `OPENROUTER_API_KEY` is unset, or OpenRouter times out, rate
limits, or returns something malformed, the Copilot still returns the structured tool
result with a plain message — the CRM's data features never depend on the LLM being up.
Every copilot call is logged to `ai_interactions` for auditability.

**No hallucinated data:** the LLM is only ever shown data the deterministic tool layer
already fetched from Postgres. It cannot invent a property price, availability, or lead
detail that doesn't exist in the database — this is enforced structurally (the LLM prompt
only contains the tool's JSON result), not by asking it nicely.

**The 8 demo scenarios** (`app/services/scenarios.py`) reuse these same tool functions with
zero LLM involvement — useful for a fast, deterministic demo walkthrough:
hot leads today · 3-bed apartments in Smouha under 5M · overdue follow-ups · leads who
rejected on price · viewed-but-not-negotiated · best property matches for a given client ·
leads most likely to convert · agents ranked by conversion rate.

## API reference

Full interactive docs (OpenAPI/Swagger) are available at `/docs` in development. They are disabled in production. Summary of the resource surface:

| Resource | Endpoints |
|---|---|
| Leads | `GET/POST /api/leads`, `GET/PATCH/DELETE /api/leads/{id}` — filter by status, temperature, search, overdue |
| Properties | `GET/POST /api/properties`, `GET/PATCH/DELETE /api/properties/{id}` — filter by location, type, availability, sea view |
| Tasks | `GET/POST /api/tasks`, `GET/PATCH/DELETE /api/tasks/{id}` — filter by status, type, overdue |
| Pipeline | `GET /api/pipeline` — lead/deal counts and value per pipeline stage |
| Conversations | `GET /api/conversations`, `GET /api/conversations/{id}` — full message threads |
| Agents | `GET /api/agents`, `GET /api/agents/{id}`, `GET /api/agents/{id}/performance` |
| Users | `GET/POST /api/users`, `PATCH /api/users/{id}` — admin/manager visibility with admin mutations |
| Locations | `GET /api/locations` — Alexandria zone/neighborhood hierarchy |
| Dashboard | `GET /api/dashboard/summary` — stat cards, distributions, leaderboard, recent activity |
| Analytics | `GET /api/analytics/breakdown` — lead source, activity type, price range distributions |
| AI Copilot | `POST /api/copilot/query` — natural-language CRM queries |
| Authentication | `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me` — HttpOnly browser session |
| Commercial | `GET/PATCH /api/commercial/organization`, `PATCH /api/commercial/plan`, `PATCH /api/commercial/features`, `GET /api/commercial/usage`, `GET /api/commercial/export` |
| Demo mode | `GET /api/demo/status`, `POST /api/demo/generate|regenerate|reset`, `GET /api/demo/scenarios`, `POST /api/demo/scenarios/{key}` |

## Frontend

Next.js App Router, TypeScript, Tailwind, fully RTL (Arabic-first UI). Browser authentication uses an HttpOnly session cookie; access tokens are never stored in localStorage.
Every page fetches live data from the backend — nothing is hardcoded or mocked:

`/dashboard` · `/leads` · `/properties` · `/pipeline` (kanban) · `/tasks` (with a working
mark-as-done action) · `/conversations` (WhatsApp-style thread view) · `/ai-copilot` (chat
interface) · `/analytics` · `/settings` (demo data controls + scenario runner)

## Environment variables

See `.env.example` for the full annotated list. Key ones:

| Variable | Purpose | Default |
|---|---|---|
| `DATABASE_URL` | Postgres connection string | — |
| `OPENROUTER_API_KEY` | Enables AI Copilot LLM explanations. **Optional** — CRM works fully without it | empty |
| `OPENROUTER_MODEL` | Model to call | `openrouter/free` |
| `DEMO_SEED` | Deterministic seed for the synthetic dataset | `42` |
| `DEMO_PROPERTIES_COUNT` / `DEMO_LEADS_COUNT` / `DEMO_AGENTS_COUNT` | Dataset size knobs | `500` / `200` / `22` |
| `NEXT_PUBLIC_API_URL` | Frontend → backend URL | `http://localhost:8000` |
| `CORS_ALLOWED_ORIGINS` | Explicit browser origins | `http://localhost:3000` |
| `AUTO_SEED_DEMO` | Opt-in demo seeding | `false` |
| `ENABLE_DEMO_ADMIN` | Enables destructive demo controls | `true` in local example; must be false in production |

No secrets are committed to the repo; `.env` is gitignored. Browser authentication is cookie-based and production requires a strong `SECRET_KEY` plus explicit CORS origins.

## Testing

```bash
cd backend
alembic upgrade head
pytest -q
```

**Automated test suite:** covering: API contract tests for every resource, deterministic
lead-scoring logic, property-matching logic, the synthetic property generator (price
consistency, determinism, no negative values), the full demo-mode lifecycle (reset →
generate → conflict-on-regenerate → regenerate), all 8 scenarios, and the AI Copilot's
intent detection and grounding guarantees.

```bash
ruff check app/ tests/
black --check app/ tests/
```

Frontend:

```bash
cd frontend
npx tsc --noEmit
npm run build
```

## Business value

- **Sales agents** get one screen (`/ai-copilot`) to ask plain-language questions instead
  of manually filtering a spreadsheet — "which hot leads haven't been contacted in 3 days"
  becomes a single query, grounded in real data.
- **Lead scoring is explainable**, not a black-box LLM number — a manager can see exactly
  why a lead is scored 82 and "hot" (pipeline stage, timeline urgency, contact recency,
  overdue penalty), which matters for trust and for coaching agents.
- **Property matching is deterministic and auditable** — recommendations can be traced
  back to the exact filter/score logic, useful both for the agent and for future compliance
  requirements around automated recommendations.
- **The demo/reset/regenerate system** means this can be shown live to a room of
  stakeholders, reset in ~1.5 seconds, and shown again — without touching a spreadsheet or
  a seed script by hand.

## Known limitations / not built

Scoped out deliberately to keep the core solid, per the original plan:

- The SaaS foundation now includes per-user authentication, session revocation, RBAC, organization scoping, cross-tenant integrity guards, feature entitlements and resource limits. Billing provider integration, SSO/MFA and external identity lifecycle remain product-hardening work.
- No RAG/document ingestion pipeline (project brochures, price lists) — the original plan
  called for PostgreSQL + pgvector for this; not yet implemented, and the current
  `docker-compose.yml` runs plain `postgres:16-alpine` (no pgvector extension installed yet)
- No real external property data source connector (the `PropertyDataSource` interface
  supports CSV/JSON/synthetic today; a licensed API connector would slot in without
  touching the CRM, per the architecture in `app/seed/data_sources.py`)
- Single-tenant, single-currency (EGP), Alexandria-only by design — see `docs/PLAN.md` for
  the full phase-by-phase build log and every architectural decision made along the way.

## Author
**Ahmed Yakout**
