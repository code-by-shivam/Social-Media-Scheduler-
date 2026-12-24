from datetime import UTC, datetime
import json
import logging
from typing import Any
import uuid

from app.infrastructure.redis import get_redis_client

logger = logging.getLogger(__name__)


def org_publishing_channel(organization_id: uuid.UUID | str) -> str:
    """Return Redis Pub/Sub channel name for an organization's publishing events."""
    return f"publishing:org:{organization_id}"


async def emit_publishing_event(
    *,
    organization_id: uuid.UUID | str,
    event_type: str,
    job_id: uuid.UUID | str,
    payload: dict[str, Any] | None = None,
) -> None:
    """Publish a committed publishing state event to Redis Pub/Sub for WebSocket fan-out."""
    event = {
        "event_id": str(uuid.uuid4()),
        "event_type": event_type,
        "organization_id": str(organization_id),
        "job_id": str(job_id),
        "timestamp": datetime.now(UTC).isoformat(),
        "data": payload or {},
    }
    try:
        redis = get_redis_client()
        await redis.publish(org_publishing_channel(organization_id), json.dumps(event))
    except Exception as exc:
        # WebSocket delivery is best-effort; PostgreSQL remains authoritative.
        logger.warning("Failed to publish WebSocket event %s for job %s: %s", event_type, job_id, exc)
