import logging
from typing import Any, Iterable
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.notifications.models import NotificationCategory, NotificationSeverity

logger = logging.getLogger(__name__)


async def notify_safely(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID | None,
    recipient_user_ids: Iterable[uuid.UUID],
    actor_user_id: uuid.UUID | None = None,
    event_id: str,
    notification_type: str,
    category: NotificationCategory,
    severity: NotificationSeverity = NotificationSeverity.INFO,
    title: str,
    message: str,
    resource_type: str | None = None,
    resource_id: str | None = None,
    action_type: str | None = None,
    metadata: dict[str, Any] | None = None,
    skip_org_membership_check: bool = False,
    commit_and_broadcast: bool = False,
) -> None:
    """Persist and optionally broadcast notifications without failing the caller's operation."""
    from app.modules.notifications.service import broadcast_notifications, create_notifications

    try:
        async with db.begin_nested():
            created = await create_notifications(
                db,
                organization_id=organization_id,
                recipient_user_ids=recipient_user_ids,
                actor_user_id=actor_user_id,
                event_id=event_id,
                notification_type=notification_type,
                category=category,
                severity=severity,
                title=title,
                message=message,
                resource_type=resource_type,
                resource_id=resource_id,
                action_type=action_type,
                metadata=metadata,
                skip_org_membership_check=skip_org_membership_check,
                enqueue_outbox=not commit_and_broadcast,
            )
        if commit_and_broadcast and created:
            await db.commit()
            await broadcast_notifications(db, created)
    except Exception as exc:
        logger.warning(
            "Notification trigger failed (type=%s, event_id=%s): %s",
            notification_type,
            event_id,
            exc,
        )
