from datetime import datetime, timedelta, timezone
import hashlib
import json
import logging
from typing import Any
import uuid

from app.core.config import get_settings
from app.infrastructure.redis import get_redis_client

logger = logging.getLogger(__name__)


async def get_org_analytics_cache_version(organization_id: uuid.UUID) -> int:
    """Return the monotonic cache version for an organization's analytics."""
    redis = get_redis_client()
    if redis is None:
        return 1
    try:
        raw = await redis.get(f"analytics:ver:{organization_id}")
        return int(raw) if raw else 1
    except Exception:
        return 1


async def invalidate_org_analytics_cache(organization_id: uuid.UUID) -> None:
    """Bump the organization analytics cache version so stale cached views are bypassed."""
    redis = get_redis_client()
    if redis is None:
        return
    try:
        await redis.incr(f"analytics:ver:{organization_id}")
    except Exception as exc:
        logger.debug("Analytics cache invalidation skipped: %s", exc)


async def get_cached_analytics_payload(
    organization_id: uuid.UUID,
    scope_key: str,
    params: dict[str, Any],
) -> dict[str, Any] | None:
    """Fetch a scoped analytics JSON payload from Redis."""
    redis = get_redis_client()
    if redis is None:
        return None
    try:
        version = await get_org_analytics_cache_version(organization_id)
        digest = hashlib.sha256(
            json.dumps(params, sort_keys=True, default=str).encode("utf-8")
        ).hexdigest()[:24]
        key = f"analytics:data:{organization_id}:v{version}:{scope_key}:{digest}"
        raw = await redis.get(key)
        if not raw:
            return None
        return json.loads(raw)
    except Exception:
        return None


async def set_cached_analytics_payload(
    organization_id: uuid.UUID,
    scope_key: str,
    params: dict[str, Any],
    payload: dict[str, Any],
) -> None:
    """Store a scoped analytics JSON payload in Redis with configured TTL."""
    redis = get_redis_client()
    if redis is None:
        return
    settings = get_settings()
    try:
        version = await get_org_analytics_cache_version(organization_id)
        digest = hashlib.sha256(
            json.dumps(params, sort_keys=True, default=str).encode("utf-8")
        ).hexdigest()[:24]
        key = f"analytics:data:{organization_id}:v{version}:{scope_key}:{digest}"
        await redis.setex(
            key,
            settings.ANALYTICS_CACHE_TTL_SECONDS,
            json.dumps(payload, default=str),
        )
    except Exception as exc:
        logger.debug("Analytics cache write skipped: %s", exc)


async def check_and_set_refresh_cooldown(
    organization_id: uuid.UUID,
    social_account_id: uuid.UUID,
) -> tuple[bool, datetime | None]:
    """Enforce per-account manual refresh cooldown (default 15 minutes).

    Returns (allowed, next_eligible_at).
    """
    settings = get_settings()
    cooldown = max(60, settings.ANALYTICS_REFRESH_COOLDOWN_SECONDS)
    redis = get_redis_client()
    now = datetime.now(timezone.utc)
    if redis is None:
        return True, now + timedelta(seconds=cooldown)
    key = f"analytics:refresh_cooldown:{organization_id}:{social_account_id}"
    try:
        ttl = await redis.ttl(key)
        if ttl and ttl > 0:
            return False, now + timedelta(seconds=int(ttl))
        await redis.setex(key, cooldown, now.isoformat())
        return True, now + timedelta(seconds=cooldown)
    except Exception:
        return True, now + timedelta(seconds=cooldown)


async def check_analytics_account_rate_limit(
    social_account_id: uuid.UUID,
) -> tuple[bool, int]:
    """Distributed Redis sliding-window rate limit for analytics sync per account."""
    settings = get_settings()
    redis = get_redis_client()
    if redis is None:
        return True, 0
    key = f"analytics:ratelimit:account:{social_account_id}"
    try:
        count = await redis.incr(key)
        if count == 1:
            await redis.expire(key, settings.ANALYTICS_ACCOUNT_RATE_WINDOW_SECONDS)
        if count > settings.ANALYTICS_ACCOUNT_RATE_LIMIT:
            ttl = await redis.ttl(key)
            return False, max(60, int(ttl) if ttl and ttl > 0 else 300)
        return True, 0
    except Exception:
        return True, 0
