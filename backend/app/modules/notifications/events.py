from datetime import UTC, datetime
import json
import logging
from typing import Any
import uuid

from app.core.config import get_settings
from app.infrastructure.redis import get_redis_client

logger = logging.getLogger(__name__)


def user_notifications_channel(user_id: uuid.UUID | str) -> str:
    """Return Redis Pub/Sub channel for a specific user's real-time notifications."""
    return f"notifications:user:{user_id}"


def unread_count_cache_key(
    user_id: uuid.UUID | str,
    organization_id: uuid.UUID | str | None = None,
) -> str:
    """Return organization-scoped and user-scoped Redis cache key for unread counts."""
    org_part = str(organization_id) if organization_id else "global"
    return f"notifications:unread:{user_id}:{org_part}"


async def get_cached_unread_count(
    user_id: uuid.UUID | str,
    organization_id: uuid.UUID | str | None = None,
) -> int | None:
    """Fetch cached unread notification count from Redis if available."""
    try:
        redis = get_redis_client()
        raw = await redis.get(unread_count_cache_key(user_id, organization_id))
        if raw is not None:
            return int(raw)
    except Exception as exc:
        logger.debug("Redis unread count cache read skipped: %s", exc)
    return None


async def set_cached_unread_count(
    user_id: uuid.UUID | str,
    organization_id: uuid.UUID | str | None,
    count: int,
) -> None:
    """Store unread notification count in Redis with configured TTL."""
    try:
        settings = get_settings()
        redis = get_redis_client()
        await redis.set(
            unread_count_cache_key(user_id, organization_id),
            str(max(0, count)),
            ex=settings.NOTIFICATION_UNREAD_CACHE_TTL_SECONDS,
        )
    except Exception as exc:
        logger.debug("Redis unread count cache write skipped: %s", exc)


async def invalidate_unread_count_cache(
    user_id: uuid.UUID | str,
    organization_id: uuid.UUID | str | None = None,
) -> None:
    """Invalidate cached unread counts for a user (specific org or all orgs)."""
    try:
        redis = get_redis_client()
        if organization_id is not None:
            await redis.delete(
                unread_count_cache_key(user_id, organization_id),
                unread_count_cache_key(user_id, None),
            )
            return
        pattern = f"notifications:unread:{user_id}:*"
        keys = [k async for k in redis.scan_iter(match=pattern)]
        if keys:
            await redis.delete(*keys)
    except Exception as exc:
        logger.debug("Redis unread count cache invalidation skipped: %s", exc)


async def publish_notification_ws_event(
    *,
    recipient_user_id: uuid.UUID | str,
    event_type: str,
    organization_id: uuid.UUID | str | None = None,
    payload: dict[str, Any] | None = None,
) -> None:
    """Publish a notification event to Redis Pub/Sub for user-scoped WebSocket delivery."""
    event = {
        "event_id": str(uuid.uuid4()),
        "event_type": event_type,
        "recipient_user_id": str(recipient_user_id),
        "organization_id": str(organization_id) if organization_id else None,
        "timestamp": datetime.now(UTC).isoformat(),
        "data": payload or {},
    }
    try:
        redis = get_redis_client()
        await redis.publish(
            user_notifications_channel(recipient_user_id),
            json.dumps(event, default=str),
        )
    except Exception as exc:
        # WebSocket delivery is best-effort; PostgreSQL remains authoritative.
        logger.warning(
            "Failed to publish notification WS event %s for user %s: %s",
            event_type,
            recipient_user_id,
            exc,
        )
