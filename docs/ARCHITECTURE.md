# SocialPilot — System Architecture

This document describes the system architecture, authentication model, RBAC hierarchy, publishing engine, background worker topology, and technical verification summary for **SocialPilot**.

---

## 1. High-Level System Architecture

SocialPilot is a modular-monolith web application fronted by an Nginx reverse proxy gateway, a React + Vite SPA, a FastAPI async API/WebSocket server, PostgreSQL 17, Redis 7.4, and specialized Celery workers.

```mermaid
flowchart LR
    User["Browser / Client"] -->|"HTTPS or HTTP :8088"| Nginx["Nginx Reverse Proxy"]
    Nginx -->|"Static SPA /"| Frontend["React 19 + Vite Frontend"]
    Nginx -->|"/api/v1/*"| Backend["FastAPI + Uvicorn"]
    Nginx -->|"/api/v1/ws/*"| Backend

    Backend -->|"SQLAlchemy Async"| Postgres[("PostgreSQL 17")]
    Backend -->|"Cache, Rate Limit, Pub/Sub, Locks"| Redis[("Redis 7.4")]

    Redis -->|"Broker DB 0"| WorkerMain["Celery Worker (publishing, scheduling, maintenance, notifications)"]
    Redis -->|"Broker DB 0"| WorkerAnalytics["Celery Analytics Worker (analytics, reports)"]
    Beat["Celery Beat (Single Instance)"] -->|"Periodic Schedules"| Redis

    WorkerMain -->|"Result DB 1 / Pub/Sub"| Redis
    WorkerAnalytics -->|"Result DB 1 / Analytics"| Postgres
    WorkerMain -->|"Outbox & Job State"| Postgres

    Backend -->|"OAuth / Media"| External["Google OAuth & Cloudinary"]
    WorkerMain -->|"Publish Posts"| Composio["Composio SDK (LinkedIn, Instagram, Facebook, X, Pinterest)"]
    WorkerAnalytics -->|"Fetch Insights"| Composio
```

### Core Components
- **Gateway (`nginx:1.27-alpine`):** Same-origin reverse proxy handling `/`, `/api/`, and `/api/v1/ws/` WebSocket upgrades, security headers, GZip, 25 MB upload limit, and dynamic Docker DNS (`127.0.0.11`).
- **Frontend (`frontend/`):** React 19 + Vite 6 SPA with Tailwind CSS, shadcn/ui, Zustand (in-memory access tokens & UI state), TanStack Query (server cache with `staleTime: 30s`, `gcTime: 5m`), FullCalendar v7, and Recharts. Route-level `React.lazy()` splitting and vendor chunking reduce initial entry JS gzip size from `533.74 kB` to `142.47 kB` (`154.44 kB` with `zod@4.6.7`).
- **Backend (`backend/`):** Python 3.12 FastAPI modular monolith (`auth`, `organizations`, `permissions`, `audit`, `social_accounts`, `posts`, `publishing`, `calendar`, `campaigns`, `analytics`, `notifications`) using async SQLAlchemy 2.x + Psycopg 3 and Alembic (`d4e5f6a7b8c9` head).
- **Data & Messaging:** PostgreSQL 17 (`postgres_data` volume) as authoritative state store; Redis 7.4 (`--appendonly yes --maxmemory-policy noeviction`) for Celery broker/results, distributed account locks, rate-limiting Lua scripts, permission/session/analytics caching, and WebSocket Pub/Sub.

---

## 2. Authentication Flow

SocialPilot uses a hybrid stateless/stateful authentication model:
- **Access Tokens:** Short-lived HS256 JWTs (`15 min` default) stored strictly in frontend memory (Zustand), never in `localStorage`.
- **Refresh Tokens:** Opaque `{session_id}.{random_secret}` tokens hashed with SHA-256 in `user_sessions` and delivered via `HttpOnly` cookies.
- **Rotation & Reuse Detection:** `/api/v1/auth/refresh` locks the session row with `SELECT ... FOR UPDATE`; replaying a rotated/revoked token revokes the entire `token_family_id` and logs `REFRESH_TOKEN_REUSE_DETECTED`.

```mermaid
sequenceDiagram
    actor User
    participant FE as "React SPA (Zustand)"
    participant API as "FastAPI Auth Router"
    participant DB as "PostgreSQL (user_sessions)"
    participant R as "Redis (session:valid)"

    User->>FE: "Submit email & password"
    FE->>API: "POST /api/v1/auth/login"
    API->>R: "Check rate limit (Lua script)"
    API->>DB: "Verify Argon2id password & create session"
    API->>R: "Set session:valid:{session_id}"
    API-->>FE: "200 OK + Access JWT (body) + Refresh Token (HttpOnly cookie)"

    Note over FE,API: "Authenticated API Call"
    FE->>API: "GET /api/v1/auth/me (Bearer JWT)"
    API->>R: "Verify session:valid:{sid} not revoked"
    API-->>FE: "200 OK (User profile)"

    Note over FE,DB: "Token Refresh & Reuse Detection"
    FE->>API: "POST /api/v1/auth/refresh (HttpOnly cookie)"
    API->>DB: "SELECT ... FOR UPDATE on user_sessions"
    alt "Token already rotated or revoked"
        API->>DB: "Revoke entire token_family_id"
        API->>R: "Delete session:valid keys"
        API-->>FE: "401 Unauthorized (Reuse detected)"
    else "Valid active token"
        API->>DB: "Rotate refresh token hash"
        API-->>FE: "200 OK + New Access JWT + New Refresh Cookie"
    end
```

---

## 3. Role and Permission Hierarchy (Multi-Tenant RBAC)

SocialPilot enforces shared-database, shared-schema multi-tenancy scoped by `organization_id`. There is **no global super-admin**; roles exist strictly per organization on `memberships`.

```mermaid
flowchart TD
    Org["Organization (Tenant Boundary: organization_id)"] --> Owner["OWNER (Inherent Full Authority)"]
    Org --> Admin["ADMIN (Explicitly Assigned Permissions)"]
    Org --> Member["MEMBER (Explicitly Assigned Permissions + Scoped Assignments)"]

    Owner -->|"Can customize permissions & roles"| Admin
    Owner -->|"Can customize permissions & roles"| Member
    Owner -->|"Exclusive: organization.update"| OrgSettings["Organization Settings & All Audit Logs"]

    Admin -->|"If granted members.permissions.manage (within own subset)"| Member
    Admin -->|"If granted audit.members.view"| MemberAudit["Member Audit Logs Only"]

    Member -->|"Scoped by social_account_assignments"| AssignedAccounts["Assigned Social Accounts"]
    Member -->|"Scoped by campaign_members"| AssignedCampaigns["Assigned Campaigns"]
    Member -->|"If granted audit.self.view"| SelfAudit["Own Activity History Only"]
```

- **Catalog:** `64` unique permissions across `12` categories seeded idempotently via `app.modules.permissions.seed`.
- **Default Templates:** `admin`, `content_creator`, `marketing_team`, and `business_user` (applied as explicit `membership_permissions` rows).
- **Cache Safety:** Effective permissions are cached under `perm:{organization_id}:{membership_id}` and automatically invalidated on membership, role, or permission changes.

---

## 4. Post Scheduling and Publishing Flow

All immediate, scheduled, and recurring publications use an **authoritative PostgreSQL outbox** (`publishing_jobs`, `publishing_targets`, `publishing_outbox`) and **per-account sequential locking** (`{platform}:{platform_account_id}`) so different accounts publish in parallel while targets for the same external account never race.

```mermaid
flowchart TD
    User["User / Post Composer"] -->|"Publish Now or Schedule (UTC + Org IANA TZ)"| API["FastAPI Publishing Router"]
    API -->|"Validate DST, RBAC, Idempotency"| DB[("PostgreSQL: jobs, targets, outbox")]

    DB -->|"Immediate Flush / Outbox Poller"| CeleryQ["Celery Queue: publishing"]
    Beat["Celery Beat"] -->|"dispatch_due_schedules (15s)"| SchedQ["Celery Queue: scheduling"]
    SchedQ -->|"Enqueue due targets (60m grace window)"| CeleryQ

    CeleryQ --> Worker["Celery Worker: publish_target_task"]
    Worker -->|"Acquire Redis Lease (90s)"| Lock{"Account Lock Acquired?"}
    Lock -->|"No"| Requeue["Requeue / Wait in FIFO"]
    Lock -->|"Yes"| HeadCheck{"Previous Target Blocking?"}
    HeadCheck -->|"RETRY_SCHEDULED or VERIFICATION_REQUIRED"| Hold["Defer Execution"]
    HeadCheck -->|"Clear"| Composio["Composio SDK -> Social Platform"]

    Composio -->|"Success"| Done["Mark PUBLISHED + Update Post"]
    Composio -->|"Transient Error"| Retry["Retry Backoff (30s, 120s, 600s ±15%)"]
    Composio -->|"Permanent Error"| Failed["Mark FAILED"]
    Composio -->|"Uncertain Timeout"| Verify["Mark VERIFICATION_REQUIRED"]

    Done --> PubSub["Redis Pub/Sub: publishing:org:{id}"]
    Failed --> PubSub
    PubSub -->|"WS /api/v1/ws/publishing"| UI["Live Publishing UI & Calendar"]
```

---

## 5. Celery, Redis, and Worker Architecture

Background processing is isolated across specialized queues so analytics syncs and PDF/XLSX report generation never starve time-sensitive social publishing.

```mermaid
flowchart LR
    Beat["celery_beat (replicas: 1)"] -->|"15s: schedules, retries, heartbeat"| Broker[("Redis DB 0 (Broker, AOF + noeviction)")]
    Beat -->|"5s: publishing & notification outbox"| Broker
    Beat -->|"60s: recurrences, stale locks, campaigns, reminders"| Broker
    Beat -->|"6h / 24h: analytics sync, report & notification cleanup"| Broker

    Broker -->|"Queues: publishing, scheduling, maintenance, notifications"| Worker1["celery_worker (concurrency: 4)"]
    Broker -->|"Queues: analytics, reports"| Worker2["celery_analytics_worker (concurrency: 2)"]

    Worker1 -->|"Task Results"| Result[("Redis DB 1 (Result Backend)")]
    Worker2 -->|"Task Results"| Result
    Worker1 -->|"Real-Time Events"| PubSub["Redis Pub/Sub (publishing & notifications)"]
    PubSub --> API["FastAPI WebSocket Routers"]
```

---

## 6. Cross-References
- **API Reference:** [API.md](API.md)
- **Database Schema & ER Diagram:** [DATABASE.md](DATABASE.md)
- **Docker & Operations:** [DEPLOYMENT.md](DEPLOYMENT.md)
- **Testing & QA:** [TESTING.md](TESTING.md)
- **Performance Benchmarks:** [PERFORMANCE.md](PERFORMANCE.md)
- **Security Policy & Findings:** [SECURITY.md](../SECURITY.md)
