# SocialPilot

SocialPilot is a Social Media Scheduler & Campaign Management Platform built as a monorepo with a React + Vite frontend, a FastAPI backend, and Dockerized PostgreSQL and Redis infrastructure.

## Technology Stack

### Frontend
- **Framework:** React.js (JavaScript) + Vite
- **Styling & UI:** Tailwind CSS, shadcn/ui, Lucide React, Sonner
- **Routing & State:** React Router, Zustand, TanStack Query
- **Forms & Validation:** React Hook Form, Zod
- **HTTP & Charts:** Axios, Recharts

### Backend & Infrastructure
- **Framework:** FastAPI (Python 3.12)
- **Package Manager:** uv
- **Server & Config:** Uvicorn, Pydantic, Pydantic Settings
- **Database:** PostgreSQL 17 (Docker), SQLAlchemy 2.x (async), Psycopg 3, Alembic
- **Cache / Broker:** Redis 7.4 (Docker), redis-py (`redis.asyncio`)
- **Testing:** Pytest, HTTPX

## Project Structure

```text
Social-Media-Scheduler/
├── frontend/          # React + Vite application
├── backend/           # FastAPI modular monolith + Alembic
├── docker-compose.yml # PostgreSQL 17 & Redis 7.4 containers
├── .env.example       # Docker Compose environment template
├── .gitignore
└── README.md
```

## Environment Configuration

1. **Docker Infrastructure (root `.env`):**
   ```bash
   cp .env.example .env
   ```
   Set `POSTGRES_PASSWORD` and `REDIS_PASSWORD` (and adjust `POSTGRES_PORT` / `REDIS_PORT` if ports `5432` or `6379` are already in use on your host).

2. **Backend (`backend/.env`):**
   ```bash
   cd backend
   cp .env.example .env
   ```
   Ensure `DATABASE_URL` and `REDIS_URL` match the credentials and ports configured in the root `.env`.

3. **Frontend (`frontend/.env`):**
   ```bash
   cd frontend
   cp .env.example .env
   ```

## Docker Infrastructure (PostgreSQL & Redis)

Start PostgreSQL and Redis in the background:
```bash
docker compose up -d
```

Check container status and health:
```bash
docker compose ps
```

Stop infrastructure services safely (preserves named volumes and data):
```bash
docker compose stop
# or remove containers without deleting volumes:
docker compose down
```

### Default Local Connection Details
- **PostgreSQL:** `localhost:5432` (or configured `POSTGRES_PORT`), database `socialpilot_db`, user `socialpilot_user`
- **Redis:** `localhost:6379` (or configured `REDIS_PORT`), password-authenticated with AOF persistence and `noeviction` policy

## Local Development

### Backend

```bash
cd backend
uv sync
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000 --loop app.core.loop:selector_loop_factory
```

*(Note: `--loop app.core.loop:selector_loop_factory` ensures `SelectorEventLoop` is used on Windows, which is required by Psycopg 3 in async mode.)*

- **API Base URL:** `http://localhost:8000/api/v1`
- **Health Check:** `GET http://localhost:8000/api/v1/health`
- **Readiness Check:** `GET http://localhost:8000/api/v1/health/ready` (verifies PostgreSQL + Redis, returns HTTP 503 if unavailable)
- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`

Run backend tests:
```bash
cd backend
uv run pytest
```

### Alembic Migration Workflow

Check current migration state and database connectivity:
```bash
cd backend
uv run alembic current
```

Generate a new migration (once models are added in future steps):
```bash
uv run alembic revision --autogenerate -m "describe_change"
```

Apply or revert migrations:
```bash
uv run alembic upgrade head
uv run alembic downgrade -1
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

- **Frontend URL:** `http://localhost:5173`
- **Tests, Lint & Build:** `npm test`, `npm run lint`, and `npm run build`

---

## Authentication Architecture (Step 03)

SocialPilot uses a hybrid stateless/stateful authentication model:

- **Access Tokens:** Short-lived JWTs (default 15 minutes, HS256, signed with `PyJWT`) stored exclusively in frontend application memory (`Zustand`). Never persisted to `localStorage` or `sessionStorage`.
- **Refresh Tokens:** High-entropy opaque tokens (`{session_id}.{random_secret}`) hashed with SHA-256 in PostgreSQL (`user_sessions`) and delivered via `HttpOnly` cookies (`SameSite=Lax` in local development).
- **Refresh Token Rotation & Reuse Detection:** Every `/api/v1/auth/refresh` call rotates the refresh token inside a `SELECT ... FOR UPDATE` database lock. Replaying a previously rotated or revoked token revokes the entire `token_family_id` and records a `REFRESH_TOKEN_REUSE_DETECTED` audit event.
- **Session Validity Cache:** Revoked sessions are immediately invalidated in Redis (`session:valid:{session_id}`) so previously issued access tokens are rejected before their 15-minute expiration.
- **Password Hashing:** Argon2id via `pwdlib[argon2]`.
- **Rate Limiting:** Atomic Redis Lua-script counters for registration, login (per account+IP and per IP), OAuth initiation, and token refresh, returning HTTP `429` with `Retry-After`.
- **Audit Logging:** Append-only PostgreSQL `auth_audit_logs` table recording authentication events without storing passwords, tokens, or secrets.

### Database Tables & Migrations

Models managed by Alembic:
- `users`
- `oauth_accounts`
- `user_sessions`
- `auth_audit_logs`

Run migrations:
```bash
cd backend
uv run alembic upgrade head
```

### Authentication Environment Variables (`backend/.env`)

See `backend/.env.example` for all variables, including:
- `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `JWT_ISSUER`, `JWT_AUDIENCE`
- `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS`
- `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI`
- `AUTH_COOKIE_SECURE`, `AUTH_COOKIE_SAMESITE`, `CSRF_TRUSTED_ORIGINS`, `TRUSTED_PROXIES`
- `LOGIN_MAX_ATTEMPTS`, `LOGIN_RATE_LIMIT_WINDOW_SECONDS`, and related rate-limit thresholds

> **Production Note:** In `APP_ENV=production`, `JWT_SECRET_KEY` must be at least 32 characters without placeholder markers, and `AUTH_COOKIE_SECURE` must be `true`.

### Google Cloud Console OAuth Setup

1. Open [Google Cloud Console](https://console.cloud.google.com/) and create or select a project.
2. Configure the **OAuth consent screen** (External or Internal) with scopes `openid`, `email`, and `profile`.
3. Create **OAuth 2.0 Client ID** credentials (Web application):
   - **Authorized JavaScript origins:** `http://localhost:5173`
   - **Authorized redirect URIs:** `http://localhost:8000/api/v1/auth/google/callback`
4. Copy the Client ID and Client Secret into `backend/.env`:
   ```env
   GOOGLE_CLIENT_ID=your-client-id.apps.googleusercontent.com
   GOOGLE_CLIENT_SECRET=your-client-secret
   GOOGLE_REDIRECT_URI=http://localhost:8000/api/v1/auth/google/callback
   ```
5. If Google credentials are not configured, email/password authentication remains fully functional and the Google Sign-In button displays an unavailable state.

### Authentication API Endpoints (`/api/v1/auth`)

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/v1/auth/providers` | Check enabled OAuth providers |
| `POST` | `/api/v1/auth/register` | Public user registration |
| `POST` | `/api/v1/auth/login` | Email and password login |
| `POST` | `/api/v1/auth/refresh` | Rotate refresh token and issue new access token |
| `POST` | `/api/v1/auth/logout` | Log out from current device |
| `POST` | `/api/v1/auth/logout-all` | Log out from all devices |
| `GET` | `/api/v1/auth/me` | Current authenticated user profile |
| `GET` | `/api/v1/auth/google` | Initiate Google OIDC login (PKCE + state + nonce) |
| `GET` | `/api/v1/auth/google/callback` | Google OIDC callback handler |
| `POST` | `/api/v1/auth/google/link` | Initiate Google linking for authenticated user |
| `GET` | `/api/v1/auth/sessions` | List active sessions for current user |
| `DELETE` | `/api/v1/auth/sessions/{session_id}` | Revoke a specific session |
| `POST` | `/api/v1/auth/change-password` | Change password and revoke other sessions |

### Current Authentication Limitations

- **Unverified Email Ownership:** Email/password registration establishes an application account without email verification or OTP.
- **No Automatic Account Linking:** Because email/password accounts do not verify email ownership, Google login will not automatically link to an existing local account with the same email; users must sign in to the local account first and explicitly link Google.
- **No Password Recovery:** Email-based forgot-password and password reset flows are intentionally excluded from Step 03.

---

## Organization, Workspace & Invitation Architecture (Step 04)

SocialPilot implements shared-database, shared-schema multi-tenancy scoped by `organization_id`.

### Database Tables
- `organizations`: Multi-tenant workspaces (`id`, `name`, `slug`, `organization_type`, `industry`, `description`, `logo_url`, `website_url`, `timezone`, `status`, `created_by`).
- `memberships`: Authoritative per-organization access (`OWNER`, `ADMIN`, `MEMBER`), optional `member_type` classification (`CONTENT_CREATOR`, `MARKETING_TEAM`, `BUSINESS_USER`), `status` (`ACTIVE`, `SUSPENDED`, `REMOVED`), and unique `(organization_id, user_id)` constraint.
- `invitations`: Link-based, single-use, 24-hour invitations storing only SHA-256 `token_hash` values, `role` (`ADMIN` or `MEMBER`), optional `member_type`, and optional `intended_email`.
- `organization_audit_events`: Append-only organization-scoped audit trail (`ORGANIZATION_CREATED`, `ORGANIZATION_UPDATED`, `ORGANIZATION_ARCHIVED`, `INVITATION_CREATED`, `INVITATION_REVOKED`, `INVITATION_REGENERATED`, `INVITATION_ACCEPTED`, `MEMBER_JOINED`, `MEMBER_SUSPENDED`, `MEMBER_REACTIVATED`, `MEMBER_REMOVED`).

### Registration Process
1. **Email/Password Owner Registration (`POST /api/v1/auth/register`)**: Collects Personal Information (`full_name`, `email`, `password`, `confirm_password`) and Organization Information (`organization_name`, `organization_type`, optional `industry`, `timezone`). Creates the `User`, `Organization`, `OWNER` `Membership`, `UserSession`, and audit events in one atomic database transaction.
2. **Google OAuth Registration**: New Google users are issued a short-lived `HttpOnly` pending onboarding cookie backed by Redis (`oauth:pending:{hash}`) and redirected to `/oauth/complete-registration` to submit organization details (`POST /api/v1/auth/google/complete-registration`).

### Invitation Workflow & Security
- **Generation**: Owners can invite `ADMIN` or `MEMBER`; Admins can invite `MEMBER` only. Generates a cryptographically random token, stores only its SHA-256 hash with a 24-hour expiry, and returns `{FRONTEND_PUBLIC_URL}/invite/{token}` once.
- **Validation & Acceptance**: Secret tokens are submitted in the request body (`POST /api/v1/invitations/validate`, `/accept`, `/register`), never in backend URL paths. Acceptance locks the invitation with `SELECT ... FOR UPDATE`, revalidates inviter authority and normalized `intended_email`, prevents suspended/removed bypass, and creates the membership atomically.
- **Rate Limiting**: Redis-backed rate limits apply to invitation creation (`INVITATION_CREATE_RATE_LIMIT`) and validation (`INVITATION_VALIDATE_RATE_LIMIT`).

### Local Testing Instructions
```bash
# 1. Apply migrations
cd backend
uv run alembic upgrade head

# 2. Run backend tests (requires Docker PostgreSQL & Redis running)
uv run pytest -v

# 3. Run frontend lint, tests, and production build
cd ../frontend
npm run lint
npm test
npm run build
```

---

## Hierarchical RBAC, Granular Permissions & Audit Logging (Step 05)

### Authorization Architecture
- **Deny-by-Default Evaluation**: Every protected organization endpoint resolves the authenticated user, target organization, active `Membership`, role (`OWNER`, `ADMIN`, `MEMBER`), and effective permissions. Unknown, inactive, or unassigned permissions never grant access.
- **No Super Admin**: Roles (`OWNER`, `ADMIN`, `MEMBER`) are strictly organization-specific on `memberships`. There is no global admin/super-admin role in `users`.
- **Owner Inherent Authority**: Active `OWNER` memberships inherently possess all active workspace permissions within their own organization.
- **Explicit Assignment**: `ADMIN` and `MEMBER` permissions are explicitly stored in `membership_permissions` and evaluated at the backend via reusable FastAPI dependencies (`require_permission`, `require_permissions`, `require_owner`, `validate_membership_target`).
- **Cache Safety**: Effective permissions use organization-scoped Redis keys (`perm:{organization_id}:{membership_id}`) with automatic invalidation on permission, status, or membership changes, and authoritative DB bypass on sensitive operations.

### Permission Catalog (38 Permissions across 9 Categories)
- **User Management**: `members.view`, `members.invite`, `members.update`, `members.suspend`, `members.remove`, `members.permissions.manage`
- **Organization Management**: `organization.view`, `organization.update` *(Owner-only, non-delegable)*
- **Social Accounts *(Upcoming)***: `social_accounts.view`, `social_accounts.connect`, `social_accounts.disconnect`, `social_accounts.manage`
- **Content Management *(Upcoming)***: `posts.view`, `posts.create`, `posts.edit`, `posts.delete`, `posts.schedule`, `posts.cancel`, `posts.publish`, `posts.submit_for_approval`, `posts.approve`, `posts.reject`
- **Campaign Management *(Upcoming)***: `campaigns.view`, `campaigns.create`, `campaigns.edit`, `campaigns.delete`
- **Analytics and Reports *(Upcoming)***: `analytics.view`, `reports.view`, `reports.generate`, `reports.export`
- **Media Management *(Upcoming)***: `media.view`, `media.upload`, `media.delete`
- **Notifications *(Upcoming)***: `notifications.view`, `notifications.manage`
- **Audit Logs**: `audit.members.view`, `audit.members.export`, `audit.self.view`

### Default Permission Templates
Templates are reusable suggestion sets applied as explicit `membership_permissions` rows. Updating a template never silently alters existing members' permissions.
- **Administrator Default (`admin`)**: Operational member management, content/campaign oversight, and member audit visibility. `members.permissions.manage`, `social_accounts.disconnect`, and `posts.publish` are disabled by default.
- **Content Creator Default (`content_creator`)**: View/create/edit posts, upload media, submit posts for approval, view analytics, and view own activity. Direct publishing (`posts.publish`) is disabled by default.
- **Marketing Team Default (`marketing_team`)**: Manage campaigns, create/edit/schedule posts, submit for approval, view analytics, and generate reports.
- **Business User Default (`business_user`)**: Read-only access to posts, campaigns, analytics, and report exports.

### Permission Delegation & Organization Isolation Rules
- **Owner**: Can customize `ADMIN` and `MEMBER` permissions (excluding `organization.update` and non-applicable admin-only permissions for ordinary Members).
- **Admin**: Can manage `MEMBER` permissions only when granted `members.permissions.manage`, and can only grant permissions they themselves possess. Cannot modify Owners, other Admins, or their own permissions.
- **Member**: Cannot manage other users or escalate privileges.
- **Multi-Tenancy**: All permission, membership, invitation, and audit queries are strictly scoped by `organization_id`. Cross-organization resource access returns `403` or `404`.

### Audit Logging Architecture
- **Append-Only**: `organization_audit_events` has no update or delete application APIs.
- **Actor Snapshots**: Preserves `actor_user_id`, `actor_membership_id`, `actor_role_at_event`, `actor_name_snapshot`, and `actor_email_snapshot` even if a membership or user is later removed.
- **Sanitized Payloads**: `old_values`, `new_values`, and `metadata` are stored as JSONB with sensitive keys (tokens, passwords, secrets) stripped recursively.
- **Isolated Failure Logging**: `PERMISSION_DENIED` and security failure events are committed in an independent transaction so request rollbacks never erase them.
- **Visibility Policy**:
  - **Owner**: Views all organization events (Owner, Admin, Member).
  - **Admin**: With `audit.members.view`, views only ordinary `MEMBER` events (never privileged Admin or Owner records, including in detail endpoints and CSV exports).
  - **Member**: With `audit.self.view`, views only their own activity history via `/audit-logs/me`.

### Migration, Seeding & Testing Commands
```bash
# Apply Alembic migrations
cd backend
uv run alembic upgrade head

# Idempotently seed permission catalog, templates, and least-privilege backfill
uv run python -m app.modules.permissions.seed

# Run full backend test suite (including RBAC, delegation, isolation, and audit tests)
uv run pytest -v

# Run frontend lint, tests, and production build
cd ../frontend
npm run lint
npm test
npm run build
```

---

## Real Social Media Account Integration Using Composio (Step 07)

### Supported Platforms
SocialPilot integrates with five social media platforms via the official **Composio Python SDK** (`composio==0.37.0`):
- **LinkedIn** (Profiles & Company Pages via Composio-managed OAuth)
- **Instagram** (Eligible Business / Creator accounts via Composio-managed OAuth)
- **Facebook** (Facebook Pages only; personal profiles are marked unsupported)
- **X / Twitter** (Requires a custom Developer OAuth 2.0 auth configuration in Composio)
- **Pinterest** (Business / Creator profiles and boards via Composio-managed OAuth)

Multiple authorized accounts per platform are supported per organization (`allow_multiple=True`).

### Composio Project & Environment Setup
1. Create a project in the [Composio Dashboard](https://app.composio.dev/) and generate a backend API key.
2. Create Auth Configurations for LinkedIn, Instagram, Facebook, Pinterest, and a custom Developer OAuth 2.0 Auth Configuration for X / Twitter.
3. Configure **Callback Identity Verification** in Composio (**Settings → General → Configuration**) pointing to your public HTTPS callback verifier URL (or `http://localhost:8000/api/v1/integrations/composio/callback` via a secure development tunnel such as ngrok or Cloudflare Tunnel).
4. Add the following environment variables to `backend/.env` (never expose these in `frontend/.env`):
   ```env
   COMPOSIO_API_KEY=
   COMPOSIO_LINKEDIN_AUTH_CONFIG_ID=
   COMPOSIO_INSTAGRAM_AUTH_CONFIG_ID=
   COMPOSIO_FACEBOOK_AUTH_CONFIG_ID=
   COMPOSIO_TWITTER_AUTH_CONFIG_ID=
   COMPOSIO_PINTEREST_AUTH_CONFIG_ID=
   COMPOSIO_CALLBACK_URL=http://localhost:8000/api/v1/integrations/composio/callback
   SOCIAL_ACCOUNT_SYNC_CACHE_TTL=300
   ```
   Platforms without configured auth config IDs gracefully display a **Configuration Required** state.

### OAuth Callback Verification & Security
- Each connection attempt creates a short-lived `SocialAccountConnectionAttempt` bound to `(user, organization, auth_session_id, platform, server_derived_provider_user_id, state_nonce)`.
- When Composio redirects back to `/api/v1/integrations/composio/callback`, the returning user's active session and `state` nonce are verified before redeeming the single-use `session_uri` via `composio.connected_accounts.complete_auth(...)`.
- Replay attempts (`409`), expired attempts (`410`), identity/session mismatches (`403`), and reconnect target mismatches (`RECONNECT_IDENTITY_MISMATCH`) are rejected and recorded in `organization_audit_events`.

### Account-Level RBAC & Assignments
- Granular permissions: `social_accounts.view`, `social_accounts.connect`, `social_accounts.disconnect`, `social_accounts.reconnect`, `social_accounts.sync`, `social_accounts.assign`, `social_accounts.manage`.
- **Owner**: Inherent access to all organization social accounts; can assign accounts to Admins and Members.
- **Admin**: Operates within granted permissions and delegated scope; cannot modify Owner or other Admin assignments.
- **Member**: Restricted to explicitly assigned social accounts (`social_account_assignments`); cannot connect, disconnect, reconnect, or assign accounts.

### Integration Testing
- Automated backend tests (`backend/tests/test_social_accounts.py`) mock Composio SDK responses and test all RBAC, callback security, reconnection identity validation, rate limiting, and platform adapter rules:
  ```bash
  cd backend
  uv run pytest tests/test_social_accounts.py -v
  ```
- Live OAuth verification requires Docker Desktop (PostgreSQL + Redis), `uv run alembic upgrade head`, valid `COMPOSIO_API_KEY` + platform `AUTH_CONFIG_ID`s, and a public HTTPS tunnel for `COMPOSIO_CALLBACK_URL`.

---

## Post Scheduling & Publishing Engine (Step 09)

### Architecture
`React Frontend → FastAPI → PostgreSQL (Authoritative State & Outbox) → Redis → Celery Workers (publishing / scheduling / maintenance) → Composio SDK → Social Platforms`

- **Immediate Publishing (`Publish Now`):** Creates an immutable content/media snapshot (`publishing_jobs`, `publishing_targets`, `publishing_outbox`) and flushes outbox entries immediately to Celery without waiting for Celery Beat. Supports request-level `idempotency_key` deduplication.
- **Scheduled Publishing:** Stores `scheduled_for` in UTC alongside the organization's IANA timezone (`organization_timezone`). Explicitly rejects past times, nonexistent spring-forward DST times, and ambiguous fall-back DST times.
- **Account-Wise Sequential Queue & Parallelism:** Different external social accounts publish in parallel across Celery workers. Targets sharing the same `external_target_key` (`{platform}:{platform_account_id}`) execute strictly sequentially via Redis distributed lock leases (`acquire_account_lock` / `release_account_lock`) and PostgreSQL FIFO queue checks. If the head of an account queue is `RETRY_SCHEDULED` or `VERIFICATION_REQUIRED`, subsequent items for that account wait rather than risking out-of-order or conflicting publications.
- **Missed-Schedule Policy:** On restart or after downtime, `dispatch_due_schedules` dispatches due schedules within `PUBLISHING_MISSED_SCHEDULE_GRACE_MINUTES` (default `60` minutes). Schedules older than the grace window are marked `MISSED_EXPIRED` rather than silently flooding external accounts.
- **Automatic Retry Policy:** 1 initial attempt + up to 3 automatic retries (`PUBLISHING_RETRY_DELAYS_SECONDS=30,120,600` with ±15% jitter). Provider `Retry-After` headers take precedence when longer. Non-retryable errors (`INVALID_CONTENT`, `UNSUPPORTED_MEDIA`, `AUTH_REVOKED`, `PERMISSION_DENIED`, `CREDITS_EXHAUSTED`) fail immediately. Uncertain timeouts move to `VERIFICATION_REQUIRED` and are never blindly retried.
- **Recurring Posts:** Supports `DAILY`, `WEEKLY`, and `MONTHLY` rules in the organization's IANA timezone with `NEVER`, `END_DATE`, or `MAX_OCCURRENCES` endings. Monthly dates that do not exist in shorter months (e.g., `31` in February) clamp to the last valid day of that month. Missed recurring occurrences are skipped past `now` rather than publishing an unbounded backlog.
- **WebSocket Real-Time Updates:** Authenticated endpoint `WS /api/v1/ws/publishing?organization_id=...&token=...` backed by Redis Pub/Sub (`publishing:org:{org_id}`), with heartbeat (`ping`/`pong`), exponential backoff reconnect, and REST state synchronization.

### Celery, Redis & Docker Infrastructure Setup

#### 1. Installation & Environment Configuration
1. Ensure Docker Desktop is running and copy the root and backend environment templates if not already present:
   ```bash
   cp .env.example .env
   cp backend/.env.example backend/.env
   ```
2. Install backend dependencies locally (for running FastAPI on localhost):
   ```bash
   cd backend
   uv sync --all-groups
   ```
3. Configure Celery environment variables in `backend/.env` (for localhost FastAPI → Docker Redis):
   ```env
   CELERY_BROKER_URL=redis://:<REDIS_PASSWORD>@localhost:<REDIS_PORT>/0
   CELERY_RESULT_BACKEND=redis://:<REDIS_PASSWORD>@localhost:<REDIS_PORT>/1
   CELERY_WORKER_CONCURRENCY=4
   CELERY_TASK_MAX_RETRIES=3
   CELERY_BEAT_INTERVAL=15
   ```
   *(Inside Docker containers, `docker-compose.yml` automatically overrides these to `redis://:<REDIS_PASSWORD>@redis:6379/0` and `/1`.)*

#### 2. Docker Startup & Shutdown Commands
Build and start `postgres`, `redis`, `celery_worker`, and `celery_beat`:
```bash
docker compose up -d --build
```
Check container status and health:
```bash
docker compose ps
```
Restart or stop services safely (preserving volumes `postgres_data`, `redis_data`, `celery_beat_data`):
```bash
docker compose restart celery_worker celery_beat
docker compose stop
# Or remove containers while keeping persistent volumes:
docker compose down
```

#### 3. Worker & Beat Logging Commands
```bash
docker compose logs -f celery_worker
docker compose logs -f celery_beat
docker compose logs --tail=50 celery_worker celery_beat
```

#### 4. Task Testing Instructions (Safe — No Real Social Posts)
Verify Redis broker (DB 0), Celery Worker execution, and Redis result backend (DB 1) from localhost:
```bash
cd backend
uv run python -c "from app.worker.tasks import ping_worker_task; r = ping_worker_task.delay('hello'); print(r.get(timeout=15))"
```
Inspect worker health and registered queues directly inside the container:
```bash
docker compose exec celery_worker celery -A app.worker.celery_app:celery_app inspect ping
docker compose exec celery_worker celery -A app.worker.celery_app:celery_app inspect active_queues
```

#### 5. Troubleshooting
- **Connection refused / auth error on localhost:** Verify `REDIS_PORT` in root `.env` matches the port in `backend/.env` (`REDIS_URL` / `CELERY_BROKER_URL`) and that `REDIS_PASSWORD` matches.
- **Beat duplicate tasks:** Only one `celery_beat` container (`replicas: 1`) should run at a time; check `docker compose ps` and `celery_beat_data` volume.
- **Worker not picking up code edits:** `./backend/app` is mounted into `/app/app`; run `docker compose restart celery_worker celery_beat` after editing Python files.
- **Stale Beat schedule after changing intervals:** Run `docker compose down && docker volume rm social-media-scheduler_celery_beat_data && docker compose up -d`.

### Manual End-to-End Testing Procedure (Authorized Accounts Only)
1. Ensure Docker PostgreSQL & Redis are running (`docker compose up -d`), run `alembic upgrade head`, start FastAPI, Celery worker, Celery Beat, and the React frontend.
2. Sign in as an Organization Owner and connect a test social account on **Social Accounts** (and configure `CLOUDINARY_*` in `backend/.env` if testing image/video posts).
3. Open **Create Post**, select the connected account, click **Publish Now**, confirm in the dialog, and observe live target updates on **Real-Time Publishing Progress** (`WebSocket Live`).
4. Verify the published post on the target platform via the returned `View Post` link, and inspect **Publishing History** and **Audit Logs**.

---

## Content Calendar & Visual Content Planning (Step 10)

### Features & Architecture
- **Views:** Monthly (`dayGridMonth`), Weekly (`timeGridWeek`), Daily (`timeGridDay`), and List (`listWeek`) powered by open-source **FullCalendar v7** (`@fullcalendar/react` with `@fullcalendar/react/daygrid`, `@fullcalendar/react/timegrid`, `@fullcalendar/react/list`, `@fullcalendar/react/interaction`), plus a responsive **Mobile Agenda View** (`<768px`) with a 7-day week strip and 2×2 summary counters.
- **Authoritative Data:** Queries directly from PostgreSQL (`posts`, `content_revisions`, `post_schedules`, `publishing_jobs`, `publishing_targets`, `recurring_post_rules`, `publishing_occurrences`) with bounded date-range queries (max 93 days) and no duplicate calendar table.
- **Multi-Platform Events & RBAC:** Combines targets belonging to the same `PublishingJob` into one calendar event while filtering targets by `MEMBER` `social_account_assignments` so unauthorized accounts are never exposed or counted.
- **Drag-and-Drop Rescheduling & Conflict Warnings:** Dragging an eligible `SCHEDULED` event checks `POST /calendar/check-conflicts` (±15m window on the same `external_target_key`), displays affected accounts and overlapping jobs as a non-blocking warning, records `CALENDAR_CONFLICT_ACKNOWLEDGED` if confirmed, and delegates rescheduling to the Step 09 publishing service. Cancelling or failing reverts the event position.
- **Unscheduled Drafts & Quick Create:** Collapsible Unscheduled Drafts panel and date/slot click quick-create popover prefilling `/posts/new?scheduled_date=...&scheduled_time=...` in the organization's IANA timezone.
- **Real-Time Sync:** Reuses the existing `/api/v1/ws/publishing` WebSocket to invalidate calendar queries automatically.

---

## Campaign Management Module (Step 11)

### Features & Architecture
- **Database Models:** `campaigns`, `campaign_members`, `campaign_social_accounts`, plus nullable `posts.campaign_id` (enforcing max 1 campaign per post) and `is_held_by_campaign` on `publishing_jobs` and `post_schedules`.
- **Objectives:** Predefined (`BRAND_AWARENESS`, `PRODUCT_LAUNCH`, `LEAD_GENERATION`, `WEBSITE_TRAFFIC`, `AUDIENCE_ENGAGEMENT`, `EVENT_PROMOTION`, `PRODUCT_PROMOTION`) and `CUSTOM` (requires `custom_objective`). Organic social media only — no paid ad budgets or fabricated engagement metrics.
- **Lifecycle & Celery Beat:** Supports `DRAFT`, `PLANNED`, `ACTIVE`, `PAUSED`, `COMPLETED`, and `ARCHIVED`. `sync_campaign_lifecycles_task` periodically transitions `PLANNED → ACTIVE` and `ACTIVE → COMPLETED` in the organization's timezone without ever auto-activating `DRAFT`, `PAUSED`, or `ARCHIVED` campaigns.
- **Pause & Resume:** Pausing a campaign holds pending `SCHEDULED`/`QUEUED`/`RETRY_SCHEDULED` jobs (`is_held_by_campaign=True`) so Celery workers skip execution without marking them failed. Resuming offers `return_to_draft` or `keep_missed` handling for missed posts while resuming future held publications.
- **RBAC & Single-Campaign Association:** Granular permissions (`campaigns.view`, `campaigns.create`, `campaigns.edit`, `campaigns.delete`, `campaigns.archive`, `campaigns.assign_members`, `campaigns.manage_accounts`, `campaigns.manage_posts`, `campaigns.pause`, `campaigns.resume`). Post association uses `SELECT ... FOR UPDATE` and rejects transfers between campaigns with `409 Conflict`.

---

## Analytics and Reporting Module (Step 12)

### Features & Architecture
- **Database Models:** `account_metric_snapshots`, `post_metric_snapshots`, `analytics_sync_jobs`, `analytics_sync_attempts`, `analytics_metric_capabilities`, and `analytics_reports` (Alembic revision `a1b2c3d4e5f6`).
- **Composio Capability Registry:** Uses verified Composio 0.37.0 tool schemas (`LINKEDIN_GET_SHARE_STATS`, `INSTAGRAM_GET_IG_MEDIA_INSIGHTS`, `FACEBOOK_GET_POST_INSIGHTS`, `FACEBOOK_GET_POST_REACTIONS`, `TWITTER_GET_POST_ANALYTICS`, `PINTEREST_GET_ACCOUNT_ANALYTICS`, `PINTEREST_GET_PIN_ANALYTICS`). Unsupported or unavailable metrics are stored/displayed as `null` (`N/A`) with explicit limitation notes—never fabricated or replaced with `0`.
- **Celery & Beat Queues:** Dedicated `celery_analytics_worker` service (`--queues=analytics,reports`) ensures analytics syncs and report generation never block publishing tasks. Celery Beat runs `sync_all_analytics_accounts_task` every 6 hours (`ANALYTICS_SYNC_INTERVAL_SECONDS=21600`) and `cleanup_expired_reports_task` daily.
- **Caching & Rate Limiting:** Redis-backed per-organization versioned cache (`ANALYTICS_CACHE_TTL_SECONDS=300`), 15-minute per-account manual refresh cooldown (`ANALYTICS_REFRESH_COOLDOWN_SECONDS=900`), and per-account rate limits.
- **Reports & Security:** Generates **PDF** (ReportLab), **CSV** (UTF-8), and **Excel** (OpenPyXL) exports stored in private server storage (`REPORTS_ROOT`), with spreadsheet formula-injection sanitization (`=`, `+`, `-`, `@`, `\t`, `\r` prefixed with `'`) and download-time RBAC verification.
- **RBAC:** `analytics.view`, `analytics.refresh`, `analytics.compare`, `reports.view`, `reports.generate`, `reports.export`, `reports.delete`.

---

## Notification System & Real-Time Updates (Step 13)

### Features & Architecture
- **Database Models:** `notifications`, `notification_preferences`, `notification_reminder_preferences`, `notification_outbox`, and `notification_reminder_dispatches` (Alembic revision `d4e5f6a7b8c9`).
- **Delivery & Retention:** In-app only (no email, SMS, or external paid services) with **90-day** retention (`NOTIFICATION_RETENTION_DAYS=90`). Cleanup runs in bounded batches via `cleanup_expired_notifications_task` and never deletes audit logs, posts, campaigns, reports, or analytics records.
- **Real-Time Architecture:** `Application Event → Notification Service → Recipient Authorization → User Preferences → PostgreSQL → Redis Pub/Sub → WebSocket (/api/v1/ws/notifications) → React Notification Center`, with automatic exponential backoff reconnection and REST polling fallback.
- **Automated Reminders & Sound:** Celery Beat (`process_automated_reminders_task`) evaluates upcoming scheduled posts (30m before), pending approvals (24h after), and campaign deadlines (24h before) with durable deduplication and automatic invalidation on reschedule/cancellation. Optional notification sound uses the Web Audio API and is disabled by default.
- **UI & Preferences:** Global Notification Bell (`99+` badge, live connection indicator, All/Unread dropdown), dedicated **Notification Center** (`/workspace/:organizationId/notifications`) grouped by Today/Yesterday/Earlier in organization timezone, contextual action modal, and user-customizable category, reminder, and sound preferences in **Account Settings** (with required `SECURITY` notifications locked on).
