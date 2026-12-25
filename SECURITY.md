# SocialPilot — Security Policy & Verification Summary

This document consolidates the security controls, hardening changes, vulnerability scan results, and **unresolved security action items** for SocialPilot.

---

## 1. Security Controls Implemented & Verified

| Domain | Verification Method | Status | Key Controls |
|---|---|---|---|
| **Authentication** | `test_auth.py` (8/8) + code audit | **Verified** | Argon2id (`pwdlib`) hashing, HS256 JWT (`iss`, `aud`, `exp`, `jti`, `sid`, `sub`, `type`), refresh token rotation + reuse detection (`SELECT ... FOR UPDATE`), `HttpOnly`/`SameSite`/`Secure` cookies, Redis rate limiting (`LOGIN_MAX_ATTEMPTS=5`, `LOGIN_IP_MAX_ATTEMPTS=25`, `REGISTER_MAX_ATTEMPTS=5`). |
| **RBAC & Multi-Tenancy** | `test_rbac_and_audit.py` (4/4) + code audit | **Verified** | 3 authority levels (`OWNER`, `ADMIN`, `MEMBER`), `64`-permission catalog across `12` categories, backend `require_organization_permission` enforcement, delegation caps, `organization_id`-scoped queries, append-only audit logs. |
| **API & Input Security** | `main.py`, `organizations/router.py`, security script | **Hardened** | Parameterized SQLAlchemy queries, `jsonable_encoder` validation error sanitization (password/token/secret `input` stripped), `Content-Type` (`415`) & JSON (`400`) validation, HTTP security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`), production Swagger/OpenAPI disabled when `APP_ENV=production`. |
| **CORS & CSRF** | `main.py`, `config.py`, `docker-compose.yml` | **Hardened** | CORS restricted to `settings.csrf_allowed_origins` with explicit methods/headers; wildcard `"*"` origins rejected in production. |
| **OAuth & Integrations** | `test_social_accounts.py` (8/8) + `test_auth.py` | **Verified** | State nonce validation, replay/expiration rejection (`409`/`410`), reconnect identity verification (`409` on mismatch), secrets isolated to backend `.env` (never exposed via `VITE_*`). |
| **Media & Reports** | `storage.py`, `test_analytics.py` (5/5) | **Verified** | Magic-byte image detection (PNG/JPEG/WebP), 2 MB logo cap, UUID filenames, `is_relative_to(self.root)` path-traversal guard, CSV/XLSX formula-injection sanitization (`=`, `+`, `-`, `@`, `\t`, `\r` prefixed with `'`), private `media/reports` storage. |
| **WebSocket Security** | `notifications/ws_router.py`, `publishing/ws_router.py`, `test_notifications.py` | **Hardened** | JWT + active user/membership/permission verification at handshake, `Origin` header validation against `csrf_allowed_origins` (`WS_1008_POLICY_VIOLATION` on mismatch), `4096`-byte incoming message limit (`WS_1009_MESSAGE_TOO_BIG`). |
| **Background Processing** | `celery_app.py`, `docker-compose.yml` | **Verified** | JSON-only serialization (`task_serializer="json"`, `accept_content=["json"]`), `task_acks_late=True`, `worker_prefetch_multiplier=1`, Redis `--requirepass` + `--noeviction` + `127.0.0.1` loopback binding in dev. |

---

## 2. Security Scan Results (2026-12-24)

| Scanner | Scope / Command | Result |
|---|---|---|
| **`npm audit --omit=dev`** | `frontend/` (after upgrading `zod` from `^3.24.2` to `^4.6.7`) | **0 vulnerabilities** (`GHSA-mrhx-c7xc-m3w5` resolved; `@hookform/resolvers` verified compatible) |
| **`bandit -r app -ll -q`** | `backend/app/` | **0 Medium/High findings** (exit code `0`) |
| **`pip-audit`** | `backend/.venv` | **1 vulnerability:** `pillow 13.0.0` (`CVE-2026-137940`, no upstream fix version published at time of scan) |
| **`gitleaks git /repo --redact -v`** | Git history | **1 secret leak detected in commit `69e4a7bf...`:** `backend/.env.example:78` (`CLOUDINARY_API_SECRET`) |
| **`trivy image --severity HIGH,CRITICAL`** | `socialpilot-backend:latest` (`debian 13.8`) | **53 OS-level CVEs** (`HIGH: 53, CRITICAL: 0`), **0 Secrets** |
| **`trivy image --severity HIGH,CRITICAL`** | `socialpilot-frontend:latest` (`alpine 3.21.3`) | **80 OS-level CVEs** (`HIGH: 77, CRITICAL: 3`), **0 Secrets** |
| **Git Secret Tracking Check** | `git ls-files "*env*"` | Only `.env.example`, `backend/.env.example`, `frontend/.env.example`, `backend/alembic/env.py` tracked; `.env` is gitignored |

---

## 3. Unresolved Security Findings & Required Actions

> [!CAUTION]
> Do **not** deploy to production or push to a public repository until the following unresolved items are addressed:

1. **Rotate Exposed Cloudinary Credentials (Mandatory):**
   - `backend/.env.example` was previously committed in Git (`69e4a7bf...`) with real Cloudinary credentials.
   - The working-tree `backend/.env.example` has been scrubbed to `replace_with_cloudinary_*` placeholders, **but the leaked secret remains in Git history**.
   - **Action Required:** Rotate the Cloudinary API key/secret in the Cloudinary console and scrub Git history (`git filter-repo` or BFG) before pushing to any public or shared remote.
2. **Rotate Local Development `COMPOSIO_API_KEY` Before Shared/Prod Use:**
   - `backend/.env` (gitignored, excluded from Docker images via `.dockerignore`) holds a local development `COMPOSIO_API_KEY`. Rotate before any shared or production deployment.
3. **`pillow 13.0.0` Vulnerability (`CVE-2026-137940`):**
   - Reported by `pip-audit` with no upstream fix version published at the time of scan. Monitor for a patched `pillow` release and upgrade.
4. **Docker Base Image OS CVEs (`debian:13.8`, `alpine:3.21.3`):**
   - Trivy reported 53 HIGH OS CVEs in `socialpilot-backend:latest` and 77 HIGH / 3 CRITICAL OS CVEs in `socialpilot-frontend:latest`. Rebuild images periodically with updated base images and OS package upgrades (`apt-get upgrade` / `apk upgrade --no-cache`).
5. **Production TLS & Cookie Security:**
   - Enable HTTPS/TLS termination in `nginx/nginx.conf`, set `AUTH_COOKIE_SECURE=true`, set `APP_ENV=production`, and provide a strong (>=32-char) `JWT_SECRET_KEY` and production `FRONTEND_URL` before go-live.

---

## 4. Reporting a Vulnerability

If you discover a security vulnerability in SocialPilot, please do **not** open a public GitHub issue. Contact the repository maintainers privately with reproduction steps, affected endpoints/files, and potential impact.


## Temporary Security Exception

- CVE: CVE-2026-137940
- Dependency: Pillow 13.0.0
- Severity: Moderate
- Dependency source: ReportLab
- Status: Awaiting upstream patch
- Mitigation: PDF markup sanitization
- Verification: 60/60 backend tests passed
- Approved scope: Staging only
- Expiration: 2027-01-08

No direct ImageMath usage was identified during static review.
Complete runtime reachability has not been established.

Upgrade Pillow and remove this exception once a verified
patched release becomes available.