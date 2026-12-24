# SocialPilot — Performance & Load Testing

This document consolidates the local performance optimization benchmarks and Locust load-testing measurements for SocialPilot.

> [!NOTE]
> All measurements below were collected in controlled local environments (single-process ASGI or single-worker Docker Compose `uvicorn`) and **do not represent production capacity guarantees**.

---

## 1. Identified Bottlenecks & Optimizations Implemented

### 1.1 Frontend Bundle & Route Code-Splitting
- **Bottleneck:** `frontend/src/routes/AppRoutes.jsx` previously imported all ~28 routes eagerly—including `recharts` and `@fullcalendar/react`—producing a monolithic `2,012.64 kB` (`533.74 kB` gzip) JS bundle.
- **Optimization:**
  - Lazy-loaded 20+ secondary and heavy routes (`AnalyticsPage`, `ReportsPage`, `ContentCalendarPage`, `Campaigns*`, `Publishing*`, `PostComposerPage`, `AboutPage`, `FAQPage`, etc.) via `React.lazy()` + `Suspense`.
  - Configured `manualChunks` in `frontend/vite.config.js` isolating `vendor-charts` (`recharts`), `vendor-calendar` (`@fullcalendar`), `vendor-react`, and `vendor-data`.

### 1.2 TanStack Query Tuning
- **Optimization (`frontend/src/lib/queryClient.js`):** Configured `staleTime: 30_000`, `gcTime: 300_000`, `retry: 1`, `refetchOnWindowFocus: false`, and `refetchOnReconnect: true` with organization-scoped query keys.

### 1.3 Backend Compression & Database Connection Pool
- **Bottleneck:** `DB_POOL_SIZE=5` + `DB_MAX_OVERFLOW=10` contended under 50 concurrent requests, and large JSON responses lacked HTTP GZip compression.
- **Optimization (`backend/app/main.py`, `backend/app/core/config.py`):**
  - Added `GZipMiddleware(minimum_size=1000)`.
  - Increased default `DB_POOL_SIZE` from `5` to `10` and `DB_MAX_OVERFLOW` from `10` to `20`.

### 1.4 PostgreSQL, Redis & Celery Audit
- Verified PostgreSQL composite indexes exist on `organization_id`, `social_account_id`, `status`, `created_at`, and `recipient_user_id` (`ix_notifications_recipient_org_unread`, `ix_acct_metric_org_date`, `ix_campaigns_org_status`, `ix_org_audit_org_created`, etc.).
- Verified Celery isolates queues (`publishing`, `scheduling`, `maintenance`, `analytics`, `reports`, `notifications`) with `worker_prefetch_multiplier=1`, `task_acks_late=True`, and single Beat scheduler (`replicas: 1`).
- Verified Redis uses `--noeviction` and `--appendonly yes` so pending publishing tasks are never evicted.

---

## 2. Before-and-After Optimization Benchmarks

### Frontend Production Bundle (`vite build`)
| Metric | Before | After | Change |
|---|---|---|---|
| Main Entry JS (raw) | `2,012.64 kB` | `563.38 kB` *(later `593.51 kB` with `zod@4.6.7`)* | **-72.0% initial** |
| Main Entry JS (gzip) | `533.74 kB` | `142.47 kB` *(later `154.44 kB` with `zod@4.6.7`)* | **-73.3% initial** |
| Vendor Splits | None (monolithic) | `vendor-charts` (`418.25 kB`), `vendor-calendar` (`305.00 kB`), `vendor-react` (`286.75 kB`), `vendor-data` (`102.19 kB`) | **Isolated** |
| Vitest Suite | `42/42` passed | `42/42` passed | **No regressions** |

### In-Process ASGI Concurrency Benchmark (`asyncio` + `httpx.ASGITransport`)
Executed against `socialpilot_test_db` and Redis DB `/3`:

| Endpoint & Concurrency | Before (RPS / Avg / P95) | After (RPS / Avg / P95) | Improvement |
|---|---|---|---|
| `GET /api/v1/health` (50c, 150 req) | `215.31` RPS / `207.31 ms` / `453.61 ms` | `421.65` RPS / `100.99 ms` / `134.16 ms` | **+95.8% RPS, -70.4% P95** |
| `GET /api/v1/auth/me` (50c, 100 req) | `39.25` RPS / `771.99 ms` / `2462.16 ms` | `41.42` RPS / `674.57 ms` / `2396.04 ms` | **-12.6% Avg latency** |
| `GET /organizations/{id}/members` (10c, 30 req) | `12.86` RPS / `515.77 ms` / `2301.45 ms` | `13.66` RPS / `452.42 ms` / `2189.31 ms` | **-12.3% Avg latency** |

All runs recorded **0.0% error rate**.

---

## 3. Locust Load Test Results (Dockerized Stack)

- **Tool:** Locust `2.48.0` headless against live Dockerized Nginx -> FastAPI (`uvicorn`, single worker) -> PostgreSQL 17.2 + Redis 7.4 at `http://127.0.0.1:8088`
- **Bug Uncovered & Fixed During Load Testing:** Initial Locust run uncovered **100% HTTP 500** on `GET /api/v1/organizations/{id}/analytics/overview` due to `AttributeError: 'AuthContext' object has no attribute 'user_id'` in `backend/app/modules/analytics/service.py` (12 occurrences). Fixed by replacing `org_ctx.auth.user_id` with `org_ctx.auth.user.id`.
- **Rate-Limit Verification:** Burst registration (`10`–`100` concurrent `POST /api/v1/auth/register` from `127.0.0.1`) correctly triggered `429 Too Many Requests` after `REGISTER_MAX_ATTEMPTS=5`.

### Post-Fix Measurements (`10s` per tier)

| Concurrent Users | Total Requests | Error Rate | Throughput (RPS) | Avg Latency (ms) | Median (ms) | P95 (ms) | P99 (ms) |
|---|---|---|---|---|---|---|---|
| **10 users** | `261` | **0.00%** | `29.78` | `34` | `30` | `75` | `110` |
| **25 users** | `461` | **0.00%** | `50.75` | `140` | `77` | `630` | `930` |
| **50 users** | `654` | **0.00%** | `73.56` | `317` | `300` | `620` | `680` |
| **100 users** | `544` | **0.00%** | `61.35` | `886` | `940` | `1600` | `1800` |

### Container Resource Snapshot (`docker stats --no-stream`)
- `socialpilot-backend`: `0.23%` CPU, `259 MiB` RAM
- `socialpilot-postgres`: `0.03%` CPU, `102.8 MiB` RAM
- `socialpilot-redis`: `0.89%` CPU, `11.41 MiB` RAM
- `socialpilot-celery-worker`: `0.15%` CPU, `678.4 MiB` RAM
- `socialpilot-celery-beat`: `1.42%` CPU, `220.4 MiB` RAM
- `socialpilot-celery-analytics-worker`: `0.11%` CPU, `373.7 MiB` RAM

---

## 4. Limitations & Recommendations

1. **Single Uvicorn Worker:** Local Docker Compose runs a single `uvicorn` process; latency rises linearly above 50 concurrent users (`P95 = 1600 ms` at 100 users) due to single-process Python/DB pool contention. Multi-worker execution (`--workers 2..4` or Gunicorn + Uvicorn workers) is recommended for multi-core staging/production.
2. **Real-World Network Metrics:** Live network/browser Core Web Vitals (LCP/TTFB over HTTPS/HTTP2) require staging deployment verification.
