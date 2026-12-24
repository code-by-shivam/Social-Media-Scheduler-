# SocialPilot — Social Media Scheduler & Campaign Management Platform

SocialPilot is a multi-tenant social media scheduling, campaign management, analytics, and team collaboration platform built as a monorepo with a **React 19 + Vite** frontend, a **FastAPI** modular-monolith backend, **PostgreSQL 17**, **Redis 7.4**, **Celery** workers, and an **Nginx** reverse proxy gateway.

---

## Key Features

- **Authentication & Sessions:** Email/password (Argon2id) and Google OAuth 2.0 (OIDC + PKCE) with short-lived in-memory JWTs, `HttpOnly` refresh cookies, token rotation with reuse detection, and Redis-backed rate limiting.
- **Multi-Tenant Organizations & Hierarchical RBAC:** Workspace-scoped `OWNER`, `ADMIN`, and `MEMBER` roles, a `64`-permission catalog across `12` categories, reusable permission templates, single-use 24-hour invitation links, and append-only audit logs.
- **Social Account Integrations (Composio):** Connect and manage LinkedIn, Instagram, Facebook Pages, X/Twitter, and Pinterest accounts with OAuth state/nonce verification and member-level account assignments.
- **Post Composer, Approvals & Media:** Draft revisions, multi-target selection, approval workflows, and Cloudinary media support.
- **Scheduling, Publishing Engine & Recurrence:** Immediate (`Publish Now`), timezone-aware scheduled (`UTC` + organization IANA timezone with DST validation), and recurring (`DAILY`, `WEEKLY`, `MONTHLY`) posts backed by a PostgreSQL outbox, Redis per-account sequential locks, and automatic retry backoff.
- **Content Calendar:** Interactive FullCalendar v7 (Month, Week, Day, List) + mobile agenda view, drag-and-drop rescheduling with conflict warnings, and real-time WebSocket sync.
- **Campaign Management:** Organic campaign lifecycles (`DRAFT`, `PLANNED`, `ACTIVE`, `PAUSED`, `COMPLETED`, `ARCHIVED`), Celery Beat transitions, pause/resume job holding, and single-campaign post association.
- **Analytics & Reporting:** Platform capability registry (`N/A` for unsupported metrics—never fabricated), Redis-cached snapshots, and formula-sanitized **PDF**, **CSV**, and **XLSX** report exports.
- **Real-Time Notifications:** In-app notification center with 90-day retention, WebSocket delivery (`/api/v1/ws/notifications`), automated reminders, and per-user category preferences.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 19, Vite 6, Tailwind CSS, shadcn/ui, React Router, Zustand, TanStack Query, React Hook Form, Zod 4, Axios, FullCalendar v7, Recharts |
| **Backend** | Python 3.12, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2.x (async), Psycopg 3, Alembic, PyJWT, `pwdlib[argon2]`, ReportLab, OpenPyXL |
| **Workers & Integrations** | Celery 5, Redis 7.4 (Broker, Result Backend, Pub/Sub, Locks, Cache), Composio SDK, Cloudinary |
| **Infrastructure & Proxy** | Docker, Docker Compose, PostgreSQL 17, Nginx 1.27 |
| **Testing** | Pytest, `pytest-asyncio`, Coverage.py, HTTPX, Vitest, React Testing Library, Playwright, Locust |

---

## Project Structure

```text
Social-Media-Scheduler/
├── backend/                    # FastAPI modular monolith, Alembic migrations, Celery workers, Pytest suites
│   ├── alembic/                # Linear Alembic migration history (head: d4e5f6a7b8c9)
│   ├── app/
│   │   ├── api/v1/             # API v1 router & health endpoints
│   │   ├── core/               # Settings, logging, security, event loop config
│   │   ├── db/                 # SQLAlchemy Base & async session management
│   │   ├── infrastructure/     # Redis, rate limiter, Cloudinary & local storage
│   │   ├── integrations/       # Composio & per-platform publishing/analytics adapters
│   │   ├── modules/            # Domain modules (auth, organizations, permissions, audit, social_accounts, posts, publishing, calendar, campaigns, analytics, notifications)
│   │   └── worker/             # Celery app, queues, Beat schedule & tasks
│   ├── tests/                  # Backend unit & integration tests (57 tests)
│   ├── Dockerfile
│   └── .env.example
├── frontend/                   # React 19 + Vite 6 SPA
│   ├── src/
│   │   ├── components/         # UI & domain components
│   │   ├── hooks/              # TanStack Query & feature hooks
│   │   ├── lib/                # QueryClient & utilities
│   │   ├── pages/              # Lazy-loaded route pages
│   │   ├── routes/             # React Router configuration
│   │   ├── services/           # Axios API clients
│   │   ├── stores/             # Zustand state stores
│   │   └── tests/              # Vitest + RTL test suites (42 tests)
│   ├── Dockerfile
│   └── .env.example
├── nginx/                      # Nginx reverse proxy & WebSocket gateway config
├── docs/                       # Consolidated technical documentation
│   ├── ARCHITECTURE.md         # System architecture & Mermaid diagrams
│   ├── API.md                  # REST (135 endpoints) & WebSocket reference
│   ├── DATABASE.md             # PostgreSQL schema (40 tables) & ER diagram
│   ├── DEPLOYMENT.md           # Docker setup, backup/restore & readiness
│   ├── TESTING.md              # QA, regression & Playwright E2E report
│   └── PERFORMANCE.md          # Optimization benchmarks & Locust load tests
├── docker-compose.yml          # Full local/staging multi-container stack
├── docker-compose.prod.yml     # Production hardening override
├── .env.example                # Root Docker Compose environment template
├── SECURITY.md                 # Security controls, scan results & open items
└── CHANGELOG.md                # Verified bug fixes, security & perf changes
```

---

## Environment Configuration

All `.env.example` templates contain placeholders only. Never commit real `.env` files or secrets.

1. **Root Docker environment (`.env`):**
   ```bash
   cp .env.example .env
   ```
   Configure `POSTGRES_PASSWORD`, `REDIS_PASSWORD`, `JWT_SECRET_KEY` (>=32 chars in production), and ports (`NGINX_PORT`, `POSTGRES_PORT`, `REDIS_PORT`).

2. **Backend environment (`backend/.env`):**
   ```bash
   cp backend/.env.example backend/.env
   ```
   Configure `DATABASE_URL`, `REDIS_URL`, `JWT_SECRET_KEY`, and optional third-party credentials (`GOOGLE_CLIENT_ID`/`SECRET`, `COMPOSIO_API_KEY` + platform auth config IDs, `CLOUDINARY_*`).

3. **Frontend environment (`frontend/.env`):**
   ```bash
   cp frontend/.env.example frontend/.env
   ```

---

## Docker Setup (Recommended)

Start the full stack (`postgres`, `redis`, `migrate`, `backend`, `frontend`, `nginx`, `celery_worker`, `celery_beat`, `celery_analytics_worker`):

```bash
# Validate and build
docker compose config --quiet
docker compose build

# Start all services
docker compose up -d

# Check container health
docker compose ps
```

- **Application Gateway:** `http://localhost:8088` (configurable via `NGINX_PORT`)
- **API Health Check:** `http://localhost:8088/api/v1/health`
- **Stop Services (preserving volumes):** `docker compose down`

For production overrides (`docker-compose.prod.yml`), backup/restore commands, and staging readiness blockers, see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

---

## Local Development (Without Full Docker App Stack)

If you prefer running FastAPI and Vite locally against Dockerized PostgreSQL & Redis:

1. **Start PostgreSQL & Redis:**
   ```bash
   docker compose up -d postgres redis
   ```

2. **Backend (`backend/`):**
   ```bash
   cd backend
   uv sync --all-groups
   uv run alembic upgrade head
   uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000 --loop app.core.loop:selector_loop_factory
   ```
   - API Docs (non-production): `http://localhost:8000/docs` and `http://localhost:8000/redoc`

3. **Frontend (`frontend/`):**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
   - Frontend Dev Server: `http://localhost:5173`

---

## Documentation

- [System Architecture & Diagrams](docs/ARCHITECTURE.md)
- [REST & WebSocket API Reference](docs/API.md)
- [Database Schema & ER Diagram](docs/DATABASE.md)
- [Docker Deployment, Backup & Readiness](docs/DEPLOYMENT.md)
- [Testing & QA Guide](docs/TESTING.md)
- [Performance & Load Testing](docs/PERFORMANCE.md)
- [Security Policy & Verification Summary](SECURITY.md)
- [Changelog](CHANGELOG.md)
