# SocialPilot — Docker Deployment, Backup & Readiness Guide

This document consolidates the Docker architecture, operational commands, PostgreSQL/Redis backup and recovery verification, and current deployment readiness status.

---

## 1. Current Deployment Readiness

- **Classification:** **READY FOR STAGING** *(Not Ready for Production)*
- **Production Blockers:**
  1. **Rotate Exposed Cloudinary Credentials:** Rotate the Cloudinary API secret previously committed in `backend/.env.example` (`69e4a7bf...`) and scrub Git history before any public/shared push.
  2. **Staging TLS & Live OAuth Smoke Test:** Configure HTTPS certificates in `nginx/nginx.conf`, set production `JWT_SECRET_KEY` (>=32 chars, no placeholder markers), `AUTH_COOKIE_SECURE=true`, and `FRONTEND_URL`, and smoke-test live Google/Composio OAuth + Cloudinary uploads.
  3. **Multi-Worker Uvicorn:** Run `uvicorn` with `--workers 2..4` (or Gunicorn + Uvicorn workers) in production to reduce P95 latency above 50 concurrent users.

---

## 2. Docker Service Architecture

Files: `docker-compose.yml`, `docker-compose.prod.yml`, `backend/Dockerfile`, `backend/.dockerignore`, `frontend/Dockerfile`, `frontend/.dockerignore`, `nginx/nginx.conf`, `.env.example`.

All services communicate over the isolated `socialpilot-network` bridge network:

| Service | Container Name | Image / Build | Role |
|---|---|---|---|
| `postgres` | `socialpilot-postgres` | `postgres:17.2-alpine` | Primary PostgreSQL database (`postgres_data` volume) |
| `redis` | `socialpilot-redis` | `redis:7.4-alpine` | Broker, rate-limiter, cache, and Pub/Sub (`--appendonly yes --maxmemory-policy noeviction`, `redis_data` volume) |
| `migrate` | `socialpilot-migrate` | `socialpilot-backend:latest` | One-shot Alembic migration job (`alembic upgrade head`) before app/workers start |
| `backend` | `socialpilot-backend` | `socialpilot-backend:latest` | FastAPI API + WebSocket server (`uvicorn`, non-root `appuser`, `media_data` & `reports_data` volumes) |
| `frontend` | `socialpilot-frontend` | `socialpilot-frontend:latest` | Multi-stage Node 22 Vite build served via `nginx:1.27-alpine` with React Router SPA fallback |
| `nginx` | `socialpilot-nginx` | `nginx:1.27-alpine` | Same-origin reverse proxy gateway (`/`, `/api/`, `/api/v1/ws/` WebSocket upgrade, security headers, 25 MB upload limit, dynamic DNS `127.0.0.11`) |
| `celery_worker` | `socialpilot-celery-worker` | `socialpilot-backend:latest` | Background worker for `publishing,scheduling,maintenance,notifications` queues |
| `celery_beat` | `socialpilot-celery-beat` | `socialpilot-backend:latest` | Single-instance periodic scheduler (`replicas: 1`, `celery_beat_data` volume) |
| `celery_analytics_worker` | `socialpilot-celery-analytics-worker` | `socialpilot-backend:latest` | Dedicated worker for `analytics,reports` queues |

---

## 3. Environment Configuration

1. Copy `.env.example` to `.env` at the repository root and configure strong passwords and secrets (`POSTGRES_PASSWORD`, `REDIS_PASSWORD`, `JWT_SECRET_KEY`).
2. Keep `backend/.env` for backend/worker secrets (`COMPOSIO_*`, `CLOUDINARY_*`, `GOOGLE_*`); `.dockerignore` prevents `.env` files from being baked into Docker images.
3. In production (`docker-compose.prod.yml`), set `FRONTEND_URL` (HTTPS origin) and `JWT_SECRET_KEY` (>=32 chars, no placeholder markers); `postgres`, `redis`, and `backend` host ports are removed so only `nginx` is exposed, and `APP_ENV=production`, `DEBUG=false`, `AUTH_COOKIE_SECURE=true` are enforced.

---

## 4. Build, Startup & Shutdown Commands

```powershell
# Validate Compose configurations
docker compose config --quiet
docker compose -f docker-compose.yml -f docker-compose.prod.yml config --quiet

# Build images
docker compose build

# Start development / local stack
docker compose up -d

# Start production override stack
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# Stop containers (NEVER use -v against existing data volumes)
docker compose down
```

---

## 5. Database Migrations, Backup & Restore

```powershell
# Run migrations explicitly
docker compose run --rm migrate

# Check current revision
docker compose exec backend alembic current

# Backup PostgreSQL database
docker compose exec -T postgres pg_dump -U socialpilot_user -d socialpilot_db -Fc > socialpilot_backup.dump

# Restore PostgreSQL database (into target DB)
Get-Content -Raw socialpilot_backup.dump | docker compose exec -T postgres pg_restore -U socialpilot_user -d socialpilot_db --clean --if-exists
```

**Migration Failure Recovery:** If `migrate` fails, inspect `docker compose logs migrate`, resolve the issue or restore from `socialpilot_backup.dump`, and re-run `docker compose run --rm migrate` before starting `backend` and workers.

### Verified Backup & Recovery Drill (2026-12-24)
- **PostgreSQL (`pg_dump` -> `pg_restore`):** Verified restoring `socialpilot_test_db` dump into a fresh database (`socialpilot_restore_verify_db`); confirmed **41 tables** restored and `alembic_version` at `d4e5f6a7b8c9`.
- **Redis Persistence (`INFO persistence`):** Verified `aof_enabled:1`, `rdb_last_bgsave_status:ok`, `aof_last_bgrewrite_status:ok`, with `--appendonly yes --maxmemory-policy noeviction`.
- **Container Restart Recovery:** Verified `backend`, `celery_worker`, `celery_beat`, and `celery_analytics_worker` recreate cleanly and resume with persistent volumes (`postgres_data`, `redis_data`, `celery_beat_data`, `media_data`, `reports_data`).

---

## 6. Log Inspection & Troubleshooting

```powershell
docker compose ps
docker compose logs -f backend nginx celery_worker celery_beat
docker compose exec backend python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health').read().decode())"
```

- **502 Bad Gateway from Nginx:** Ensure `backend` and `frontend` passed healthchecks (`docker compose ps`). `nginx/nginx.conf` uses `resolver 127.0.0.11 valid=10s ipv6=off;` with variable-based `proxy_pass` to avoid stale container IP caching.
- **Migration Blocked:** Ensure `postgres` is healthy and `DATABASE_URL` credentials match `.env`.
- **WebSocket Disconnects (`403`):** Verify `Origin` matches `FRONTEND_URL` / `CSRF_TRUSTED_ORIGINS` and Nginx `/api/v1/ws/` upgrade headers are intact.
