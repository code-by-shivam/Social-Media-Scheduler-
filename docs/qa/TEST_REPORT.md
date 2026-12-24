# SocialPilot — Comprehensive QA & Module-Wise Test Report

**Date:** 2026-12-24  
**Scope:** Full-stack module-wise verification (Modules 01–13), Security Testing, Controlled Local Performance Testing, and Bug Classification  
**Status:** Testing Complete — **Awaiting approval before bug-fixing phase**

---

## 1. Testing Environment

All tests were executed in an **isolated test environment** without modifying, resetting, or deleting development data (`socialpilot_db` or Redis DB `0`):

- **OS:** Windows (`win32`, PowerShell 5.1)
- **Backend Runtime:** Python 3.12.8 (`backend/.venv/Scripts/python.exe`)
- **Frontend Runtime:** Node.js / Vite `6.2.5`, React `19.1.0`
- **Isolated PostgreSQL Database:** `socialpilot_test_db` on `127.0.0.1:5434` (`socialpilot-postgres` Docker container, schema-only clone from `socialpilot_db`)
- **Isolated Redis Namespace:** Redis DB `/3` on `127.0.0.1:6381` (`socialpilot-redis` Docker container; dev uses `/0`)
- **Docker Services Observed Running:** `socialpilot-postgres` (healthy), `socialpilot-redis` (healthy), `socialpilot-celery-worker`, `socialpilot-celery-beat`
- **External Integrations:** Mocked Composio API, mocked Cloudinary API, mocked Google OAuth; **zero real social media posts published**.

---

## 2. Tools Used & Availability

| Tool | Purpose | Status | Notes |
|---|---|---|---|
| **Pytest** (`9.2.0`) + `pytest-asyncio` (`1.5.0`) + `anyio` (`4.16.0`) | Backend unit & integration tests | **Executed** | Ran all 10 backend test suites in 3 batches + standalone re-run |
| **HTTPX** (`httpx` / `httpx2` ASGI transport) | FastAPI endpoint & RBAC testing | **Executed** | Used by backend suites and isolated security/load script |
| **Vitest** (`3.x` / `vite 6.2.5`) + **React Testing Library** (`16.3.3`) | Frontend component & integration tests | **Executed** | Ran all 12 frontend test files (`42/42` passed) |
| **ESLint** (`9.24.0`) + **Vite Build** | Frontend lint & production bundle check | **Executed** | `0` errors, `10` warnings; build succeeded in `32.91s` |
| **Custom Asyncio + HTTPX Script** | Controlled local security & concurrency benchmark | **Executed** | Ran against `socialpilot_test_db` & Redis `/3` (10 & 50 concurrent) |
| **Coverage.py** | Backend code coverage measurement | **Not Installed** | Not present in `backend/.venv`; coverage % not measured |
| **Playwright** | Headless browser E2E testing | **Not Installed** | Not in `frontend/package.json` or `backend/.venv` |
| **Locust** | Distributed HTTP load testing | **Not Installed** | Replaced with bounded Python `asyncio` + `httpx` concurrency benchmark (10 & 50 concurrent; 100 concurrent omitted) |

---

## 3. Overall Test Execution Summary

### 3.1 Frontend Test Suite (`frontend/src/tests/`)
Executed via `npx vitest run`:
- **Batch A (`--no-file-parallelism`):** 9 files passed (**31/31 tests**); 3 files timed out spawning `forks` worker in that run.
- **Batch B (`--pool=vmThreads` on the 3 remaining files):** 3 files passed (**11/11 tests**).
- **Total Frontend Tests:** **42 / 42 passed** across **12 / 12 test files** (`0` failed, `0` skipped).
- **Frontend Lint (`npm run lint`):** **Passed** (`0` errors, `10` warnings).
- **Frontend Production Build (`npm run build`):** **Passed** (`vite build` succeeded in `32.91s`).

### 3.2 Backend Test Suite (`backend/tests/`)
Executed against `socialpilot_test_db` and Redis DB `/3`:
- **Batch 1 (`test_health.py`, `test_auth.py`, `test_organizations.py`, `test_rbac_and_audit.py`):** `17` passed, `3` failed (20 total, `117.62s`).
- **Batch 2 (`test_social_accounts.py`, `test_publishing_engine.py`, `test_calendar.py`):** `13` passed, `2` failed (15 total, `34.96s`).
  - *Note:* `test_publish_now_idempotency_and_partial_retry` failed in Batch 2 due to a multi-loop Redis connection pool leak (`RuntimeError: Event loop is closed`), and **PASSED** when executed standalone (`1 passed in 27.62s`).
- **Batch 3 (`test_campaigns.py`, `test_analytics.py`, `test_notifications.py`):** `19` passed, `1` failed (20 total, `28.67s`).
- **Total Backend Tests (in-suite runs):** **49 / 55 passed**, **6 failed** (5 unique root causes; 1 test passes standalone).

### 3.3 Combined Automated Totals
- **Total Executed Test Cases:** `97` (`42` Frontend + `55` Backend)
- **Passed (in-suite):** `91` (`42` Frontend + `49` Backend; `50` Backend if counting standalone pass of `test_publish_now_idempotency_and_partial_retry`)
- **Failed (in-suite):** `6` (all in Backend)
- **Skipped:** `0`
- **Blocked (Missing Tools):** Browser E2E via Playwright (not installed), 100-user Locust load test (not installed), Backend `coverage.py` percentage (not installed), Alembic clean migration from scratch (blocked by duplicate revision ID `a1b2c3d4e5f6`).

---

## 4. Module-Wise Test Results (Modules 01–13)

| Module | Test Files Executed | Result | Observations |
|---|---|---|---|
| **01 — Public Website** | `frontend/src/tests/publicWebsite.test.jsx`, `theme.test.jsx`, `dashboard.test.jsx` | **8/8 Passed** | Landing, About, FAQ, search/filter, theme switcher, and public routes verified in Vitest/RTL. Live browser responsive/visual checks require manual/Playwright verification. |
| **02 — Authentication** | `backend/tests/test_auth.py` (8), `frontend/src/tests/auth.test.jsx` (9) | **17/17 Passed** | Registration, password hashing, login/logout, JWT validation, refresh token rotation/reuse detection, rate limiting, and Google OAuth state validation all passed. |
| **03 — Organization Management** | `backend/tests/test_organizations.py` (4), `frontend/src/tests/organizations.test.jsx` (5) | **8/9 Passed, 1 Failed** | `test_authorization_and_tenant_isolation` **FAILED** at `app/modules/organizations/service.py:630` (`NameError: name 'new_status' is not defined` in `remove_member`). Also `POST /organizations` crashes with `JSONDecodeError` if non-JSON non-multipart form data is sent. |
| **04 — RBAC & Team Management** | `backend/tests/test_rbac_and_audit.py` (4), `frontend/src/tests/rbac.test.jsx` (3) | **5/7 Passed, 2 Failed** | `test_catalog_and_template_seeding_idempotency` and `test_hierarchical_rbac_and_delegation_rules` **FAILED** because tests assert `41` permissions / `9` categories while the expanded RBAC catalog now seeds `64` permissions (test-code drift). Multi-tenancy and audit log visibility passed. |
| **05 — Social Accounts** | `backend/tests/test_social_accounts.py` (8), `frontend/src/tests/socialAccounts.test.jsx` (3) | **10/11 Passed, 1 Failed** | `test_reconnect_identity_mismatch_and_disconnect_shared_revocation` **FAILED** due to a real bug in `app/modules/notifications/recipients.py:122` referencing `SocialAccountAssignment.user_id` (column is `membership_id`). |
| **06 — Post Composer** | Covered in `test_publishing_engine.py`, `test_campaigns.py`, `publishing.test.jsx` | **Passed (via publishing/campaigns)** | Draft creation, content revisions, target selection, and validation verified. Dedicated standalone `test_posts.py` does not exist. |
| **07 — Media Library** | Covered via static inspection & `publishing.test.jsx` | **Partial / Mocked** | No dedicated backend `test_media.py` suite exists; Cloudinary upload/validation requires manual or new test coverage. |
| **08 — Approval Workflow** | Covered via RBAC permissions & `test_publishing_engine.py` | **Partial** | Approval permissions verified in RBAC; dedicated end-to-end rejection/invalidation-on-edit integration tests not present in `backend/tests/`. |
| **09 — Scheduling & Publishing** | `backend/tests/test_publishing_engine.py` (6), `frontend/src/tests/publishing.test.jsx` (2) | **7/8 Passed, 1 Failed (in-suite)** | DST/monthly clamping, retry-after backoff, per-account sequential blocking, crash recovery, schedule/cancel/recurrence, and WS auth passed. `test_publish_now_idempotency_and_partial_retry` failed in-suite (`Event loop is closed` on shared Redis pool) but **passed standalone**. |
| **10 — Content Calendar** | `backend/tests/test_calendar.py` (1), `frontend/src/tests/calendar.test.jsx` (2) | **3/3 Passed** | Calendar RBAC, unscheduled posts, conflict warnings, and UI calendar tests passed. |
| **11 — Campaign Management** | `backend/tests/test_campaigns.py` (2), `frontend/src/tests/campaigns.test.jsx` (2) | **3/4 Passed, 1 Failed** | `test_celery_beat_lifecycle_sync_never_activates_draft_or_paused` passed. `test_campaign_crud_single_post_association_pause_resume_and_archive` **FAILED** with HTTP 500 at `app/main.py:80` (`TypeError: Object of type ValueError is not JSON serializable` in `validation_exception_handler`). |
| **12 — Analytics & Reports** | `backend/tests/test_analytics.py` (5), `frontend/src/tests/analytics.test.jsx` (4) | **9/9 Passed** | Zero-denominator/N/A handling, cumulative snapshot non-summing, formula-injection sanitization, capability registry, and PDF/CSV/XLSX generation all passed. |
| **13 — Notifications & WebSocket** | `backend/tests/test_notifications.py` (13), `frontend/src/tests/notifications.test.jsx` (4) | **17/17 Passed (with DB warning)** | All 13 backend and 4 frontend tests passed. **However**, DB logs showed `UndefinedTable: relation "notification_preferences" does not exist` during `notifications/triggers.py:58` on `socialpilot_db`-cloned schema (because Alembic migrations are broken). |
| **Health & Readiness** | `backend/tests/test_health.py` (4) | **4/4 Passed** | Health, DB/Redis readiness, and degraded dependency handling passed. |

---

## 5. Security Testing Results

Executed via isolated script (`qa_sec_perf.py`) against `socialpilot_test_db` and Redis DB `/3`:

| Security Check | Target / Payload | Observed Result | Status |
|---|---|---|---|
| **Unauthenticated Access** | `GET /api/v1/auth/me` (no token) | `401 Unauthorized` | **PASS** |
| **Invalid / Tampered JWT** | `GET /api/v1/auth/me` (`Bearer invalid.jwt.token`) | `401 Unauthorized` | **PASS** |
| **SQL Injection (Login)** | `POST /api/v1/auth/login` (`email: "' OR '1'='1"`) | `422 Unprocessable Entity` | **PASS** |
| **SQL Injection (Search Param)** | `GET /organizations/{id}/members?search='; DROP TABLE users; --` | `200 OK` (parameterized query; no SQL execution) | **PASS** |
| **Cross-Organization Access** | User B `GET /organizations/{org_a_id}` & `/members` | `403 Forbidden` | **PASS** |
| **Privilege Escalation (Create Admin)** | Member `POST /organizations/{org_a_id}/members` (`role=ADMIN`) | `403 Forbidden` | **PASS** |
| **Privilege Escalation (Create Workspace)** | Member `POST /organizations` | `403 Forbidden` | **PASS** |
| **Sensitive Data Exposure** | `GET /api/v1/auth/me` response keys | `password_hash` and `password` absent | **PASS** |
| **API Rate Limiting** | Rapid `POST /api/v1/auth/register` calls | `429 Too Many Requests` enforced via Redis | **PASS** |
| **Validation Error Serialization** | Triggering Pydantic `ValueError` (e.g., invalid `CUSTOM` campaign) | **HTTP 500 Internal Server Error** (crashes in `app/main.py:80`) | **FAIL (Bug QA-003)** |

---

## 6. Controlled Local Performance Measurements

Executed in-process via `asyncio` + `httpx.ASGITransport` against `socialpilot_test_db` (`DB_POOL_SIZE=5, DB_MAX_OVERFLOW=10`) and Redis DB `/3`. *Note: These are local single-process ASGI measurements, not production capacity guarantees.*

| Endpoint | Concurrency | Total Requests | Elapsed (s) | Throughput (RPS) | Avg Latency (ms) | P95 Latency (ms) | Error Rate |
|---|---|---|---|---|---|---|---|
| `GET /api/v1/health` | 10 | 50 | 0.128 | 390.48 | 19.33 | 28.10 | 0.0% |
| `GET /api/v1/health` | 50 | 150 | 0.697 | 215.31 | 207.31 | 453.61 | 0.0% |
| `GET /api/v1/auth/me` | 10 | 40 | 4.312 | 9.28 | 877.87 | 4287.13 | 0.0% |
| `GET /api/v1/auth/me` | 50 | 100 | 2.548 | 39.25 | 771.99 | 2462.16 | 0.0% |
| `GET /api/v1/organizations/{id}/members` | 10 | 30 | 2.332 | 12.86 | 515.77 | 2301.45 | 0.0% |

*Observation:* Authenticated DB-backed endpoints show elevated P95 tail latency (`2.3s–4.2s`) under concurrency due to local `DB_POOL_SIZE=5` + `DB_MAX_OVERFLOW=10` contention and password/session/permission queries, though `0.0%` errors occurred.

---

## 7. Identified Bug List

### Bug QA-001 — `NameError` in Member Removal (`remove_member`)
- **Severity:** **Critical**
- **Module:** Module 03 — Organization Management
- **File & Line:** `backend/app/modules/organizations/service.py:630`
- **Description:** `remove_member` sets `target.status = MembershipStatus.REMOVED`, then references an undefined variable `new_status` (`if new_status == MembershipStatus.SUSPENDED:`), causing an unhandled `NameError`.
- **Steps to Reproduce:** Call `DELETE /api/v1/organizations/{org_id}/members/{membership_id}` as an authorized Owner/Admin for a non-owner member.
- **Expected Behavior:** Member status is updated to `REMOVED`, audit log recorded, permission cache invalidated, and HTTP `204`/`200` returned.
- **Actual Behavior:** Raises `NameError: name 'new_status' is not defined` (HTTP 500).
- **Recommended Solution:** Remove the dead `if new_status == MembershipStatus.SUSPENDED:` block (or replace it with the intended `MEMBERSHIP_REMOVED` notification if desired).

### Bug QA-002 — `AttributeError` in `resolve_social_account_managers` on Disconnect
- **Severity:** **Critical**
- **Module:** Module 05 — Social Accounts / Module 13 — Notifications
- **File & Line:** `backend/app/modules/notifications/recipients.py:122` (model in `backend/app/modules/social_accounts/models.py:173`)
- **Description:** `resolve_social_account_managers` queries `select(SocialAccountAssignment.user_id)`, but `SocialAccountAssignment` only has `membership_id` (foreign key to `memberships.id`), not `user_id`.
- **Steps to Reproduce:** Disconnect a social account (`disconnect_account` -> `resolve_social_account_managers` with `social_account_id != None`).
- **Expected Behavior:** Resolves assigned users via `Membership.user_id` joined from `SocialAccountAssignment.membership_id`, and dispatches notifications.
- **Actual Behavior:** Raises `AttributeError: type object 'SocialAccountAssignment' has no attribute 'user_id'`.
- **Recommended Solution:** Join `SocialAccountAssignment` with `Membership` on `SocialAccountAssignment.membership_id == Membership.id` and select `Membership.user_id`.

### Bug QA-003 — `validation_exception_handler` Crashes with `TypeError` on Pydantic `ValueError`
- **Severity:** **High**
- **Module:** Core API / Module 11 — Campaign Management (affects all endpoints with `@model_validator` / `@field_validator` `ValueError`)
- **File & Line:** `backend/app/main.py:80`
- **Description:** `validation_exception_handler` passes `exc.errors()` directly to `JSONResponse`. When a Pydantic validator raises `ValueError`, `exc.errors()` contains `ctx: {"error": ValueError(...)}`, which `json.dumps` cannot serialize.
- **Steps to Reproduce:** Send `POST /api/v1/organizations/{org_id}/campaigns` with `objective="CUSTOM"` and missing/empty `custom_objective`.
- **Expected Behavior:** Returns HTTP `422 Unprocessable Entity` with JSON validation details.
- **Actual Behavior:** Raises `TypeError: Object of type ValueError is not JSON serializable` (HTTP `500 Internal Server Error`).
- **Recommended Solution:** Use `fastapi.encoders.jsonable_encoder(exc.errors())` in `validation_exception_handler` at `backend/app/main.py:80`.

### Bug QA-004 — Duplicate Alembic Revision ID & Missing `notification_preferences` Table
- **Severity:** **High**
- **Module:** Database Migrations / Module 13 — Notifications
- **File & Line:**
  - `backend/alembic/versions/a1b2c3d4e5f6_add_analytics_and_reporting_tables.py:15`
  - `backend/alembic/versions/a1b2c3d4e5f6_add_social_accounts_tables.py:16`
  - `backend/alembic/versions/6d9587551704_add_posts_and_publishing_engine_tables.py:16`
- **Description:** Two migration files share identical revision ID `a1b2c3d4e5f6`, breaking `alembic upgrade head`. Consequently, `d4e5f6a7b8c9_add_notifications_tables.py` (which creates `notification_preferences`) was not applied to `socialpilot_db`, causing `UndefinedTable: relation "notification_preferences" does not exist` warnings on every team/notification trigger (`app/modules/notifications/triggers.py:58`).
- **Steps to Reproduce:** Run `alembic upgrade head` on a fresh database, or trigger a membership notification against `socialpilot_db`-cloned schema.
- **Expected Behavior:** Single linear Alembic head cleanly creates all tables including `notification_preferences`.
- **Actual Behavior:** `alembic upgrade head` aborts with `Revision a1b2c3d4e5f6 is present more than once` / `Multiple head revisions are present`.
- **Recommended Solution:** Assign a unique revision ID to `a1b2c3d4e5f6_add_analytics_and_reporting_tables.py` and link its `down_revision` cleanly into the migration chain, then run `alembic upgrade head`.

### Bug QA-005 — Global Async Redis Client Leaks Closed Event Loops Across Multi-Loop Test Runs
- **Severity:** **Medium**
- **Module:** Infrastructure / Module 09 — Publishing Engine (Test Isolation)
- **File & Line:** `backend/tests/test_publishing_engine.py` (`test_publish_now_idempotency_and_partial_retry`) & `backend/app/infrastructure/redis.py`
- **Description:** When `TestClient` (`anyio`) and `pytest-asyncio` run in sequence within one pytest session, the singleton async Redis client retains connections bound to a previously closed event loop, raising `RuntimeError: Event loop is closed`. Passing standalone confirms the publishing logic itself works.
- **Recommended Solution:** Reset/close the Redis client pool in pytest fixtures or bind pools per running event loop in `app/infrastructure/redis.py`.

### Bug QA-006 — Stale Permission & Category Count Assertions in `test_rbac_and_audit.py`
- **Severity:** **Low** (Test-Code Drift)
- **Module:** Module 04 — RBAC & Team Management (Tests)
- **File & Line:** `backend/tests/test_rbac_and_audit.py:162, 169, 236`
- **Description:** Assertions expect `41` permissions and `9` categories, whereas the current RBAC catalog seeds `64` permissions (after Analytics & Reports granular permissions were added).
- **Recommended Solution:** Update `test_rbac_and_audit.py` assertions to match the current `64` permissions and category count.

### Bug QA-007 — Unhandled `JSONDecodeError` on Non-JSON/Non-Multipart `POST /organizations`
- **Severity:** **Low**
- **Module:** Module 03 — Organization Management
- **File & Line:** `backend/app/modules/organizations/router.py:62`
- **Description:** `_parse_org_create_request` calls `await request.json()` whenever `content-type` is not `multipart/form-data`, crashing with `JSONDecodeError` (HTTP 500) if `application/x-www-form-urlencoded` or an empty body is sent.
- **Recommended Solution:** Catch `json.JSONDecodeError` / `ValueError` and raise `HTTPException(status_code=422, detail="Invalid JSON request body")`.

---

## 8. Features Requiring Manual Verification

Because Playwright, Locust, and live third-party OAuth credentials are not present in this environment:
1. **End-to-End Browser Journeys (Playwright/Manual):** Full UI flows in Chromium/Firefox across desktop and mobile viewports (Warm Ivory & Warm Charcoal themes, sidebar scrolling, drag-and-drop calendar rescheduling, live WebSocket notifications).
2. **Real OAuth & Publishing:** Live Composio OAuth callbacks for LinkedIn, Instagram, Facebook, X/Twitter, and Pinterest, plus real Cloudinary media uploads.
3. **Celery Worker + Beat Live Timing:** End-to-end timed execution of a scheduled post through `socialpilot-celery-beat` -> Redis -> `socialpilot-celery-worker` -> WebSocket push.

---

## 9. Deployment Readiness Assessment

**Assessment: NOT READY FOR PRODUCTION DEPLOYMENT**

While Authentication, Analytics/Reports, Calendar, Public Website, and Security Access Controls (`401`/`403`, tenant isolation, SQLi protection, rate limiting) performed strongly, **four Critical/High defects** block deployment:
1. **QA-001 (Critical):** `remove_member` crashes with HTTP 500 (`NameError`).
2. **QA-002 (Critical):** `resolve_social_account_managers` crashes with `AttributeError` when disconnecting a social account.
3. **QA-003 (High):** `validation_exception_handler` turns Pydantic `ValueError` validation errors into HTTP 500 crashes.
4. **QA-004 (High):** Duplicate Alembic revision ID prevents clean database migrations and leaves `notification_preferences` missing.

**Next Step:** Awaiting user approval before fixing QA-001 through QA-007.
