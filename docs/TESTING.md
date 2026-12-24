# SocialPilot — Testing & QA Guide

This document consolidates the full-stack module verification, regression testing, and Playwright end-to-end (E2E) testing results for SocialPilot.

---

## 1. Test Environments & Tooling

All automated tests were executed in **isolated test environments** without modifying or deleting development data (`socialpilot_db` or Redis DB `0`):

- **OS:** Windows (`win32`, PowerShell 5.1)
- **Backend Runtime:** Python 3.12.8 (`backend/.venv/Scripts/python.exe`)
- **Frontend Runtime:** Node.js / Vite `6.4.6`, React `19.1.0`
- **Isolated PostgreSQL Database:** `socialpilot_test_db` on `127.0.0.1:5434` (`socialpilot-postgres` Docker container)
- **Isolated Redis Namespace:** Redis DB `/3` on `127.0.0.1:6381` (`socialpilot-redis` Docker container; dev uses `/0`)
- **E2E Gateway:** Headless Chromium (`playwright==1.66.1`, Chromium 161) against live Dockerized Nginx gateway (`http://127.0.0.1:8088`)
- **External Integrations:** Mocked Composio API, mocked Cloudinary API, mocked Google OAuth; **zero real social media posts published**.

### Tools Used

| Tool | Purpose | Status | Notes |
|---|---|---|---|
| **Pytest** (`9.2.0`) + `pytest-asyncio` (`1.5.0`) + `anyio` (`4.16.0`) | Backend unit & integration tests | **Executed** | 10 backend test suites (`57/57` passed post-fix) |
| **Coverage.py** | Backend statement coverage | **Executed** | `64%` total statement coverage (`11,926` statements, `4,259` missed) |
| **HTTPX** (`ASGITransport`) | FastAPI endpoint & RBAC testing | **Executed** | Used by backend suites and isolated security/concurrency script |
| **Vitest** (`3.x`) + **React Testing Library** (`16.3.3`) | Frontend component & integration tests | **Executed** | 12 frontend test files (`42/42` passed) |
| **ESLint** (`9.24.0`) + **Vite Build** | Frontend lint & production bundle check | **Executed** | `0` errors, `7` warnings; `vite build` succeeded |
| **Playwright** (`1.66.1`, Chromium 161) | Headless browser E2E testing | **Executed** | `18/18` checks passed against Dockerized Nginx gateway |
| **@vitest/coverage-v8** | Frontend line coverage % | **Not Installed** | Not in `frontend/package.json`; frontend coverage % not generated |

---

## 2. How to Run Tests Locally

### Backend Tests
Ensure Docker PostgreSQL and Redis are running (`docker compose up -d postgres redis`), then run:

```bash
cd backend
uv run pytest tests/ -v
```

With coverage:
```bash
cd backend
uv run coverage run -m pytest tests/ -v
uv run coverage report
```

### Frontend Tests, Lint & Build
```bash
cd frontend
npx vitest run --pool=vmThreads
npm run lint
npm run build
```

---

## 3. Regression Test Summary (Post-Fix)

### Backend Regression (`pytest tests/ -v`)
- **Result:** **57 passed, 0 failed, 0 skipped** (`205.53s` in final post-fix run; `140.72s` in earlier post-fix run)
- **Statement Coverage:** **64%** (`11,926` statements, `4,259` missed)
- **Suites Covered:**
  - `test_analytics.py` (5)
  - `test_auth.py` (8)
  - `test_calendar.py` (1)
  - `test_campaigns.py` (2)
  - `test_health.py` (4)
  - `test_notifications.py` (14)
  - `test_organizations.py` (5)
  - `test_publishing_engine.py` (6)
  - `test_rbac_and_audit.py` (4)
  - `test_social_accounts.py` (8)

*Note on intermittent Redis timeout investigation:* An earlier 5-hour run hit a 5s socket read timeout on `localhost:6381` due to a Windows host sleep/hibernate interruption. Under normal execution, all 57/57 tests—including `test_publish_now_idempotency_and_partial_retry`—pass reliably.

### Frontend Regression (`npx vitest run --pool=vmThreads`)
- **Vitest:** **12 / 12 test files, 42 / 42 tests passed** (`0` failed, `0` skipped)
  - `publicWebsite.test.jsx`, `theme.test.jsx`, `dashboard.test.jsx`, `auth.test.jsx` (9), `organizations.test.jsx` (5), `rbac.test.jsx` (3), `socialAccounts.test.jsx` (3), `publishing.test.jsx` (2), `calendar.test.jsx` (2), `campaigns.test.jsx` (2), `analytics.test.jsx` (4), `notifications.test.jsx` (4)
  - *Note:* `auth.test.jsx` + `organizations.test.jsx` (`14/14`) were re-verified after upgrading `zod` to `^4.6.7`.
- **ESLint (`npm run lint`):** **0 errors, 7 warnings** (all 7 remaining warnings are `react-refresh/only-export-components` helper exports).
- **Production Build (`npm run build`):** **Succeeded** (`2501` modules transformed, `index` entry `593.51 kB` / `154.44 kB` gzip with `zod@4.6.7`).

---

## 4. Module-Wise Coverage Overview (Modules 01–13)

| Module | Test Files | Initial QA Result | Post-Fix Status | Notes |
|---|---|---|---|---|
| **01 — Public Website** | `publicWebsite.test.jsx`, `theme.test.jsx`, `dashboard.test.jsx` | 8/8 Passed | **Passed** | Landing, About, FAQ, search/filter, theme persistence verified in Vitest + Playwright E2E. |
| **02 — Authentication** | `test_auth.py` (8), `auth.test.jsx` (9) | 17/17 Passed | **Passed** | Registration, Argon2id, JWT validation, refresh rotation/reuse detection, rate limiting, Google OAuth state validation. |
| **03 — Organization Management** | `test_organizations.py` (5), `organizations.test.jsx` (5) | 8/9 Passed | **Passed** | Fixed QA-001 (`remove_member` `NameError`) and QA-007 (`POST /organizations` `415`/`400`/`422` handling). |
| **04 — RBAC & Team Management** | `test_rbac_and_audit.py` (4), `rbac.test.jsx` (3) | 5/7 Passed | **Passed** | Fixed QA-006 (updated assertions to `64` permissions / `12` categories). |
| **05 — Social Accounts** | `test_social_accounts.py` (8), `socialAccounts.test.jsx` (3) | 10/11 Passed | **Passed** | Fixed QA-002 (`Membership` join in `recipients.py`). |
| **06 — Post Composer** | Covered in `test_publishing_engine.py`, `test_campaigns.py`, `publishing.test.jsx` | Passed | **Passed** | No dedicated standalone `test_posts.py` file exists. |
| **07 — Media Library** | Covered via static inspection & `publishing.test.jsx` | Partial / Mocked | **Partial / Mocked** | No dedicated backend `test_media.py` suite; live Cloudinary uploads not executed. |
| **08 — Approval Workflow** | Covered via RBAC permissions & `test_publishing_engine.py` | Partial | **Partial** | Approval permissions verified in RBAC; dedicated end-to-end rejection/invalidation-on-edit integration tests not present. |
| **09 — Scheduling & Publishing** | `test_publishing_engine.py` (6), `publishing.test.jsx` (2) | 7/8 Passed (in-suite) | **Passed** | Fixed QA-005 (loop-aware Redis client pool in `redis.py`). |
| **10 — Content Calendar** | `test_calendar.py` (1), `calendar.test.jsx` (2) | 3/3 Passed | **Passed** | Calendar RBAC, unscheduled posts, conflict warnings, UI calendar tests. |
| **11 — Campaign Management** | `test_campaigns.py` (2), `campaigns.test.jsx` (2) | 3/4 Passed | **Passed** | Fixed QA-003 (`jsonable_encoder` in `validation_exception_handler`) and `valid_memberships` -> `mems` in `campaigns/router.py`. |
| **12 — Analytics & Reports** | `test_analytics.py` (5), `analytics.test.jsx` (4) | 9/9 Passed | **Passed** | Zero-denominator/N/A handling, formula-injection sanitization, capability registry, PDF/CSV/XLSX generation. |
| **13 — Notifications & WebSocket** | `test_notifications.py` (14), `notifications.test.jsx` (4) | 17/17 Passed (with DB warning) | **Passed** | Fixed QA-004 (Alembic linear chain; `notification_preferences` table present, zero `UndefinedTable` warnings). |
| **Health & Readiness** | `test_health.py` (4) | 4/4 Passed | **Passed** | Health, DB/Redis readiness, degraded dependency handling. |

---

## 5. End-to-End (Playwright) Verification

Executed against the live Dockerized Nginx gateway (`http://127.0.0.1:8088`) using headless Chromium (`playwright==1.66.1`):

**Result:** **18 / 18 Checks Passed**

| Check | Workflow Verified | Result |
|---|---|---|
| `01_landing_heading` | Landing page (`/`) loads & renders `"Your social media. One powerful workspace."` | **PASS** |
| `02_about_loaded` | About page (`/about`) loads & renders SocialPilot architecture | **PASS** |
| `03_faq_loaded` | FAQ page (`/faq`) loads & supports search input | **PASS** |
| `04_theme_persisted` | Dark theme persists in `localStorage` across page reload | **PASS** |
| `05_owner_registered_redirect` | Owner registration (`/register`) submits and redirects to `/workspaces/new` | **PASS** |
| `06_org_created` | Organization creation (`#org_name`, `#org_timezone=UTC`) creates org and navigates to `/workspace/{id}` | **PASS** |
| `07_members_page` | Team Members (`/workspace/{id}/members`) renders cleanly | **PASS** |
| `08_social_accounts_page` | Social Accounts (`/workspace/{id}/social-accounts`) renders cleanly | **PASS** |
| `09_post_composer_page` | Post Composer (`/workspace/{id}/posts/new`) renders cleanly | **PASS** |
| `10_all_posts_page` | All Posts (`/workspace/{id}/posts`) renders cleanly | **PASS** |
| `11_calendar_page` | Content Calendar (`/workspace/{id}/calendar`) renders cleanly | **PASS** |
| `12_campaigns_page` | Campaigns (`/workspace/{id}/campaigns`) renders cleanly | **PASS** |
| `13_analytics_page` | Analytics (`/workspace/{id}/analytics`) renders cleanly | **PASS** |
| `14_reports_page` | Reports (`/workspace/{id}/reports`) renders cleanly | **PASS** |
| `15_notifications_page` | Notifications (`/workspace/{id}/notifications`) renders cleanly | **PASS** |
| `16_audit_logs_page` | Audit Logs (`/workspace/{id}/audit-logs`) renders cleanly | **PASS** |
| `17_draft_created_flow` | Draft post text entry & `Save Draft` click in Post Composer | **PASS** |
| `18_protected_route_redirect_to_login` | Clearing cookies/storage and visiting `/workspace/{id}` redirects to `/login` | **PASS** |

---

## 6. Known Testing Limitations

1. **No Live Third-Party OAuth / Publishing / Media Uploads:** Real Composio OAuth callbacks (LinkedIn, Instagram, Facebook, X/Twitter, Pinterest), live Google OAuth, and real Cloudinary uploads were not executed against live external APIs (covered by mocked unit/integration tests).
2. **No Frontend Coverage Percentage:** `@vitest/coverage-v8` is not installed in `frontend/package.json`.
3. **Interactive Calendar Drag-and-Drop Pointer Events:** Not executed in Playwright E2E (covered by `calendar.test.jsx` and `test_calendar.py`).
4. **Dedicated Media & Approval Suites:** No standalone `test_media.py` or dedicated end-to-end approval rejection/invalidation-on-edit integration suite exists in `backend/tests/`.
5. **Live Celery Worker + Beat Timed Execution:** End-to-end timed execution of a scheduled post through `celery-beat` -> Redis -> `celery-worker` -> WebSocket push against live external platforms requires staging verification with real credentials.
