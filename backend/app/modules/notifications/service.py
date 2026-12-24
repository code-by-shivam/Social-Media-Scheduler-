from datetime import UTC, datetime, timedelta
import logging
from typing import Any, Iterable
import uuid

from fastapi import HTTPException, status
from sqlalchemy import and_, delete, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.audit.service import (
    AuditEventType,
    AuditOutcome,
    AuditService,
    OrganizationAuditEventType,
    log_organization_event,
)
from app.modules.notifications.events import (
    get_cached_unread_count,
    invalidate_unread_count_cache,
    publish_notification_ws_event,
    set_cached_unread_count,
)
from app.modules.notifications.models import (
    Notification,
    NotificationCategory,
    NotificationOutbox,
    NotificationPreference,
    NotificationReminderPreference,
    NotificationSeverity,
)
from app.modules.notifications.schemas import (
    NotificationPreferenceItem,
    NotificationPreferencesResponse,
    NotificationPreferencesUpdateRequest,
    NotificationResponse,
    ReminderPreferencesResponse,
    ReminderPreferencesUpdateRequest,
)
from app.modules.organizations.models import Membership, MembershipStatus
from app.modules.publishing.models import OutboxStatus
from app.modules.users.models import User

logger = logging.getLogger(__name__)

REQUIRED_CATEGORIES: frozenset[NotificationCategory] = frozenset({NotificationCategory.SECURITY})

ALL_PREFERENCE_CATEGORIES: tuple[NotificationCategory, ...] = (
    NotificationCategory.PUBLISHING,
    NotificationCategory.APPROVAL,
    NotificationCategory.SOCIAL_ACCOUNTS,
    NotificationCategory.CAMPAIGNS,
    NotificationCategory.TEAM_MANAGEMENT,
    NotificationCategory.ANALYTICS,
    NotificationCategory.REPORTS,
    NotificationCategory.REMINDERS,
    NotificationCategory.SECURITY,
)


def _org_scope_filter(organization_id: uuid.UUID | None):
    if organization_id is not None:
        return or_(
            Notification.organization_id == organization_id,
            Notification.organization_id.is_(None),
        )
    return Notification.organization_id.is_(None)


async def _is_category_enabled_for_user(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    organization_id: uuid.UUID | None,
    category: NotificationCategory,
) -> bool:
    if category in REQUIRED_CATEGORIES:
        return True

    if organization_id is not None:
        org_pref = (
            await db.execute(
                select(NotificationPreference).where(
                    NotificationPreference.user_id == user_id,
                    NotificationPreference.organization_id == organization_id,
                    NotificationPreference.category == category,
                )
            )
        ).scalar_one_or_none()
        if org_pref is not None:
            return bool(org_pref.is_enabled)

    global_pref = (
        await db.execute(
            select(NotificationPreference).where(
                NotificationPreference.user_id == user_id,
                NotificationPreference.organization_id.is_(None),
                NotificationPreference.category == category,
            )
        )
    ).scalar_one_or_none()
    if global_pref is not None:
        return bool(global_pref.is_enabled)

    return True


async def create_notifications(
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
    enqueue_outbox: bool = True,
) -> list[Notification]:
    """Persist authorized, deduplicated notifications in PostgreSQL and record outbox entries."""
    unique_recipients = list(dict.fromkeys(uid for uid in recipient_user_ids if uid is not None))
    if not unique_recipients:
        return []

    eligible_recipients: list[uuid.UUID] = []
    if organization_id is not None and not skip_org_membership_check:
        rows = (
            await db.execute(
                select(Membership.user_id)
                .join(User, User.id == Membership.user_id)
                .where(
                    Membership.organization_id == organization_id,
                    Membership.user_id.in_(unique_recipients),
                    Membership.status == MembershipStatus.ACTIVE,
                    User.is_active.is_(True),
                )
            )
        ).scalars().all()
        eligible_recipients = list(dict.fromkeys(rows))
    else:
        rows = (
            await db.execute(
                select(User.id).where(
                    User.id.in_(unique_recipients),
                    User.is_active.is_(True),
                )
            )
        ).scalars().all()
        eligible_recipients = list(dict.fromkeys(rows))

    if not eligible_recipients:
        return []

    settings = get_settings()
    now = datetime.now(UTC)
    expires_at = now + timedelta(days=max(1, settings.NOTIFICATION_RETENTION_DAYS))
    meta = dict(metadata or {})

    created_notifications: list[Notification] = []
    for recipient_id in eligible_recipients:
        enabled = await _is_category_enabled_for_user(
            db,
            user_id=recipient_id,
            organization_id=organization_id,
            category=category,
        )
        if not enabled:
            continue

        notif_id = uuid.uuid4()
        stmt = (
            pg_insert(Notification)
            .values(
                id=notif_id,
                organization_id=organization_id,
                recipient_user_id=recipient_id,
                actor_user_id=actor_user_id,
                event_id=event_id,
                notification_type=notification_type,
                category=category,
                severity=severity,
                title=title[:255],
                message=message,
                resource_type=resource_type,
                resource_id=resource_id,
                action_type=action_type,
                event_metadata=meta,
                is_read=False,
                read_at=None,
                created_at=now,
                expires_at=expires_at,
            )
            .on_conflict_do_nothing(constraint="uq_notifications_event_recipient_type")
            .returning(Notification.id)
        )
        inserted_id = (await db.execute(stmt)).scalar_one_or_none()
        if inserted_id is None:
            continue

        notif = (
            await db.execute(select(Notification).where(Notification.id == inserted_id))
        ).scalar_one()
        created_notifications.append(notif)

        if enqueue_outbox:
            outbox = NotificationOutbox(
                organization_id=organization_id,
                event_id=event_id,
                event_type="notification.created",
                payload={
                    "notification_id": str(notif.id),
                    "recipient_user_id": str(recipient_id),
                    "organization_id": str(organization_id) if organization_id else None,
                },
                status=OutboxStatus.PENDING,
                attempts=0,
                available_at=now,
            )
            db.add(outbox)

    if created_notifications:
        await db.flush()

    return created_notifications


async def broadcast_notifications(
    db: AsyncSession,
    notifications: list[Notification],
) -> None:
    """Broadcast newly persisted notifications over Redis Pub/Sub and update unread caches."""
    if not notifications:
        return

    for notif in notifications:
        await invalidate_unread_count_cache(notif.recipient_user_id, notif.organization_id)
        unread_count = await get_unread_count(
            db,
            user_id=notif.recipient_user_id,
            organization_id=notif.organization_id,
            use_cache=False,
        )
        serialized = NotificationResponse.model_validate(notif).model_dump(mode="json")
        await publish_notification_ws_event(
            recipient_user_id=notif.recipient_user_id,
            event_type="notification.created",
            organization_id=notif.organization_id,
            payload={
                "notification": serialized,
                "unread_count": unread_count,
            },
        )
        await publish_notification_ws_event(
            recipient_user_id=notif.recipient_user_id,
            event_type="notification.unread_count_updated",
            organization_id=notif.organization_id,
            payload={"unread_count": unread_count},
        )


async def flush_notification_outbox(
    db: AsyncSession,
    *,
    limit: int = 100,
) -> int:
    """Dispatch pending NotificationOutbox rows to Redis Pub/Sub and mark dispatched."""
    now = datetime.now(UTC)
    rows = (
        await db.execute(
            select(NotificationOutbox)
            .where(
                NotificationOutbox.status == OutboxStatus.PENDING,
                NotificationOutbox.available_at <= now,
            )
            .order_by(NotificationOutbox.created_at.asc())
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
    ).scalars().all()

    dispatched = 0
    for entry in rows:
        try:
            notif_id_raw = entry.payload.get("notification_id")
            if notif_id_raw:
                notif = (
                    await db.execute(
                        select(Notification).where(Notification.id == uuid.UUID(str(notif_id_raw)))
                    )
                ).scalar_one_or_none()
                if notif is not None:
                    await broadcast_notifications(db, [notif])
            entry.status = OutboxStatus.DISPATCHED
            entry.dispatched_at = datetime.now(UTC)
            dispatched += 1
        except Exception as exc:
            entry.attempts += 1
            entry.last_error = str(exc)[:500]
            if entry.attempts >= 5:
                entry.status = OutboxStatus.FAILED
            else:
                entry.available_at = datetime.now(UTC) + timedelta(seconds=10 * entry.attempts)
    await db.commit()
    return dispatched


async def get_unread_count(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    organization_id: uuid.UUID | None,
    use_cache: bool = True,
) -> int:
    """Return authoritative unread notification count, backed by Redis cache."""
    if use_cache:
        cached = await get_cached_unread_count(user_id, organization_id)
        if cached is not None:
            return cached

    now = datetime.now(UTC)
    count = (
        await db.execute(
            select(func.count(Notification.id)).where(
                Notification.recipient_user_id == user_id,
                _org_scope_filter(organization_id),
                Notification.is_read.is_(False),
                Notification.expires_at > now,
            )
        )
    ).scalar_one()
    count_int = int(count or 0)
    await set_cached_unread_count(user_id, organization_id, count_int)
    return count_int


async def list_notifications(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    organization_id: uuid.UUID | None,
    status_filter: str = "all",
    category: NotificationCategory | None = None,
    search: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    limit: int = 25,
    offset: int = 0,
) -> tuple[list[Notification], int, int]:
    """List notifications for a user with deterministic pagination and filtering."""
    now = datetime.now(UTC)
    conditions = [
        Notification.recipient_user_id == user_id,
        _org_scope_filter(organization_id),
        Notification.expires_at > now,
    ]
    if status_filter == "unread":
        conditions.append(Notification.is_read.is_(False))
    elif status_filter == "read":
        conditions.append(Notification.is_read.is_(True))

    if category is not None:
        conditions.append(Notification.category == category)

    if search and search.strip():
        pattern = f"%{search.strip()}%"
        conditions.append(
            or_(
                Notification.title.ilike(pattern),
                Notification.message.ilike(pattern),
            )
        )

    if date_from is not None:
        conditions.append(Notification.created_at >= date_from)
    if date_to is not None:
        conditions.append(Notification.created_at <= date_to)

    total = (
        await db.execute(select(func.count(Notification.id)).where(and_(*conditions)))
    ).scalar_one()

    rows = (
        await db.execute(
            select(Notification)
            .where(and_(*conditions))
            .order_by(Notification.created_at.desc(), Notification.id.desc())
            .limit(limit)
            .offset(offset)
        )
    ).scalars().all()

    unread_count = await get_unread_count(
        db, user_id=user_id, organization_id=organization_id, use_cache=True
    )
    return list(rows), int(total or 0), unread_count


async def get_notification_by_id(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    organization_id: uuid.UUID | None,
    notification_id: uuid.UUID,
) -> Notification:
    """Retrieve a single notification ensuring strict user and organization isolation."""
    now = datetime.now(UTC)
    notif = (
        await db.execute(
            select(Notification).where(
                Notification.id == notification_id,
                Notification.recipient_user_id == user_id,
                _org_scope_filter(organization_id),
                Notification.expires_at > now,
            )
        )
    ).scalar_one_or_none()
    if notif is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    return notif


async def mark_notification_read_state(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    organization_id: uuid.UUID | None,
    notification_id: uuid.UUID,
    is_read: bool,
) -> tuple[Notification, int]:
    """Mark a single notification as read or unread and sync across sessions."""
    notif = await get_notification_by_id(
        db,
        user_id=user_id,
        organization_id=organization_id,
        notification_id=notification_id,
    )
    if notif.is_read != is_read:
        notif.is_read = is_read
        notif.read_at = datetime.now(UTC) if is_read else None
        await db.commit()
        await db.refresh(notif)

    await invalidate_unread_count_cache(user_id, organization_id)
    unread_count = await get_unread_count(
        db, user_id=user_id, organization_id=organization_id, use_cache=False
    )
    await publish_notification_ws_event(
        recipient_user_id=user_id,
        event_type="notification.read" if is_read else "notification.updated",
        organization_id=organization_id,
        payload={
            "notification_id": str(notif.id),
            "is_read": notif.is_read,
            "read_at": notif.read_at.isoformat() if notif.read_at else None,
            "unread_count": unread_count,
        },
    )
    await publish_notification_ws_event(
        recipient_user_id=user_id,
        event_type="notification.unread_count_updated",
        organization_id=organization_id,
        payload={"unread_count": unread_count},
    )
    return notif, unread_count


async def bulk_update_read_state(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    organization_id: uuid.UUID | None,
    notification_ids: list[uuid.UUID],
    is_read: bool,
) -> tuple[int, int]:
    """Idempotently bulk update read state for owned notifications."""
    now = datetime.now(UTC)
    stmt = (
        update(Notification)
        .where(
            Notification.id.in_(notification_ids),
            Notification.recipient_user_id == user_id,
            _org_scope_filter(organization_id),
            Notification.is_read.is_(not is_read),
        )
        .values(is_read=is_read, read_at=now if is_read else None)
    )
    result = await db.execute(stmt)
    await db.commit()
    updated_count = int(result.rowcount or 0)

    await invalidate_unread_count_cache(user_id, organization_id)
    unread_count = await get_unread_count(
        db, user_id=user_id, organization_id=organization_id, use_cache=False
    )
    await publish_notification_ws_event(
        recipient_user_id=user_id,
        event_type="notification.updated",
        organization_id=organization_id,
        payload={
            "notification_ids": [str(nid) for nid in notification_ids],
            "is_read": is_read,
            "unread_count": unread_count,
        },
    )
    await publish_notification_ws_event(
        recipient_user_id=user_id,
        event_type="notification.unread_count_updated",
        organization_id=organization_id,
        payload={"unread_count": unread_count},
    )
    return updated_count, unread_count


async def mark_all_as_read(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    organization_id: uuid.UUID | None,
) -> tuple[int, int]:
    """Mark all unread notifications in scope as read."""
    now = datetime.now(UTC)
    stmt = (
        update(Notification)
        .where(
            Notification.recipient_user_id == user_id,
            _org_scope_filter(organization_id),
            Notification.is_read.is_(False),
        )
        .values(is_read=True, read_at=now)
    )
    result = await db.execute(stmt)
    await db.commit()
    updated_count = int(result.rowcount or 0)

    await invalidate_unread_count_cache(user_id, organization_id)
    unread_count = await get_unread_count(
        db, user_id=user_id, organization_id=organization_id, use_cache=False
    )
    await publish_notification_ws_event(
        recipient_user_id=user_id,
        event_type="notification.updated",
        organization_id=organization_id,
        payload={"mark_all_read": True, "unread_count": unread_count},
    )
    await publish_notification_ws_event(
        recipient_user_id=user_id,
        event_type="notification.unread_count_updated",
        organization_id=organization_id,
        payload={"unread_count": unread_count},
    )
    return updated_count, unread_count


async def get_notification_preferences(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    organization_id: uuid.UUID | None,
) -> NotificationPreferencesResponse:
    """Return all category preferences and sound setting for a user/organization."""
    org_filter = (
        NotificationPreference.organization_id == organization_id
        if organization_id is not None
        else NotificationPreference.organization_id.is_(None)
    )
    rows = (
        await db.execute(
            select(NotificationPreference).where(
                NotificationPreference.user_id == user_id,
                org_filter,
            )
        )
    ).scalars().all()
    by_cat = {row.category: row for row in rows}

    items: list[NotificationPreferenceItem] = []
    any_sound = False
    for category in ALL_PREFERENCE_CATEGORIES:
        row = by_cat.get(category)
        is_req = category in REQUIRED_CATEGORIES
        is_enabled = True if is_req else (bool(row.is_enabled) if row else True)
        sound_enabled = bool(row.sound_enabled) if row else False
        if sound_enabled:
            any_sound = True
        items.append(
            NotificationPreferenceItem(
                category=category,
                is_enabled=is_enabled,
                sound_enabled=sound_enabled,
                is_required=is_req,
                updated_at=row.updated_at if row else None,
            )
        )
    return NotificationPreferencesResponse(
        organization_id=organization_id,
        sound_enabled=any_sound,
        preferences=items,
    )


async def update_notification_preferences(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    organization_id: uuid.UUID | None,
    payload: NotificationPreferencesUpdateRequest,
    membership: Membership | None = None,
) -> NotificationPreferencesResponse:
    """Update notification preferences or restore defaults, recording an audit log."""
    org_filter = (
        NotificationPreference.organization_id == organization_id
        if organization_id is not None
        else NotificationPreference.organization_id.is_(None)
    )
    existing_rows = (
        await db.execute(
            select(NotificationPreference).where(
                NotificationPreference.user_id == user_id,
                org_filter,
            )
        )
    ).scalars().all()
    by_cat = {row.category: row for row in existing_rows}

    if payload.restore_defaults:
        for category in ALL_PREFERENCE_CATEGORIES:
            row = by_cat.get(category)
            if row is None:
                row = NotificationPreference(
                    user_id=user_id,
                    organization_id=organization_id,
                    category=category,
                    is_enabled=True,
                    sound_enabled=False,
                )
                db.add(row)
            else:
                row.is_enabled = True
                row.sound_enabled = False
    else:
        updates_by_cat = {item.category: item for item in payload.preferences}
        for category in ALL_PREFERENCE_CATEGORIES:
            item = updates_by_cat.get(category)
            row = by_cat.get(category)
            desired_enabled = True if category in REQUIRED_CATEGORIES else (
                item.is_enabled if item is not None else (row.is_enabled if row else True)
            )
            desired_sound = (
                item.sound_enabled
                if item is not None and item.sound_enabled is not None
                else (
                    payload.sound_enabled
                    if payload.sound_enabled is not None
                    else (row.sound_enabled if row else False)
                )
            )
            if row is None:
                row = NotificationPreference(
                    user_id=user_id,
                    organization_id=organization_id,
                    category=category,
                    is_enabled=desired_enabled,
                    sound_enabled=desired_sound,
                )
                db.add(row)
            else:
                row.is_enabled = desired_enabled
                row.sound_enabled = desired_sound

    if organization_id is not None:
        await log_organization_event(
            db,
            organization_id=organization_id,
            actor_user_id=user_id,
            actor_membership_id=membership.id if membership else None,
            actor_role=membership.role.value if membership else None,
            action=OrganizationAuditEventType.NOTIFICATION_PREFERENCES_UPDATED,
            resource_type="notification_preferences",
            resource_id=str(user_id),
            metadata={"restore_defaults": payload.restore_defaults},
        )
    else:
        await AuditService(db).record_event(
            event_type=AuditEventType.NOTIFICATION_PREFERENCES_UPDATED,
            outcome=AuditOutcome.SUCCESS,
            user_id=user_id,
            metadata={"restore_defaults": payload.restore_defaults},
        )

    await db.commit()
    return await get_notification_preferences(db, user_id=user_id, organization_id=organization_id)


async def get_reminder_preferences(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    organization_id: uuid.UUID | None,
) -> ReminderPreferencesResponse:
    """Retrieve automated reminder preferences with defaults."""
    org_filter = (
        NotificationReminderPreference.organization_id == organization_id
        if organization_id is not None
        else NotificationReminderPreference.organization_id.is_(None)
    )
    row = (
        await db.execute(
            select(NotificationReminderPreference).where(
                NotificationReminderPreference.user_id == user_id,
                org_filter,
            )
        )
    ).scalar_one_or_none()
    if row is None:
        return ReminderPreferencesResponse(
            organization_id=organization_id,
            scheduled_post_enabled=True,
            scheduled_post_minutes_before=30,
            pending_approval_enabled=True,
            pending_approval_hours_after=24,
            campaign_deadline_enabled=True,
            campaign_deadline_hours_before=24,
            updated_at=None,
        )
    return ReminderPreferencesResponse(
        organization_id=organization_id,
        scheduled_post_enabled=row.scheduled_post_enabled,
        scheduled_post_minutes_before=row.scheduled_post_minutes_before,
        pending_approval_enabled=row.pending_approval_enabled,
        pending_approval_hours_after=row.pending_approval_hours_after,
        campaign_deadline_enabled=row.campaign_deadline_enabled,
        campaign_deadline_hours_before=row.campaign_deadline_hours_before,
        updated_at=row.updated_at,
    )


async def update_reminder_preferences(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    organization_id: uuid.UUID | None,
    payload: ReminderPreferencesUpdateRequest,
    membership: Membership | None = None,
) -> ReminderPreferencesResponse:
    """Update automated reminder preferences and record an audit event."""
    org_filter = (
        NotificationReminderPreference.organization_id == organization_id
        if organization_id is not None
        else NotificationReminderPreference.organization_id.is_(None)
    )
    row = (
        await db.execute(
            select(NotificationReminderPreference).where(
                NotificationReminderPreference.user_id == user_id,
                org_filter,
            )
        )
    ).scalar_one_or_none()

    if row is None:
        row = NotificationReminderPreference(
            user_id=user_id,
            organization_id=organization_id,
        )
        db.add(row)

    if payload.restore_defaults:
        row.scheduled_post_enabled = True
        row.scheduled_post_minutes_before = 30
        row.pending_approval_enabled = True
        row.pending_approval_hours_after = 24
        row.campaign_deadline_enabled = True
        row.campaign_deadline_hours_before = 24
    else:
        if payload.scheduled_post_enabled is not None:
            row.scheduled_post_enabled = payload.scheduled_post_enabled
        if payload.scheduled_post_minutes_before is not None:
            row.scheduled_post_minutes_before = payload.scheduled_post_minutes_before
        if payload.pending_approval_enabled is not None:
            row.pending_approval_enabled = payload.pending_approval_enabled
        if payload.pending_approval_hours_after is not None:
            row.pending_approval_hours_after = payload.pending_approval_hours_after
        if payload.campaign_deadline_enabled is not None:
            row.campaign_deadline_enabled = payload.campaign_deadline_enabled
        if payload.campaign_deadline_hours_before is not None:
            row.campaign_deadline_hours_before = payload.campaign_deadline_hours_before

    if organization_id is not None:
        await log_organization_event(
            db,
            organization_id=organization_id,
            actor_user_id=user_id,
            actor_membership_id=membership.id if membership else None,
            actor_role=membership.role.value if membership else None,
            action=OrganizationAuditEventType.REMINDER_PREFERENCES_UPDATED,
            resource_type="notification_reminder_preferences",
            resource_id=str(user_id),
            metadata={"restore_defaults": payload.restore_defaults},
        )

    await db.commit()
    await db.refresh(row)
    return await get_reminder_preferences(db, user_id=user_id, organization_id=organization_id)


async def cleanup_expired_notifications(
    db: AsyncSession,
    *,
    batch_size: int | None = None,
) -> int:
    """Delete expired notification records in bounded batches and invalidate unread caches."""
    settings = get_settings()
    effective_batch = batch_size or settings.NOTIFICATION_CLEANUP_BATCH_SIZE
    now = datetime.now(UTC)
    total_deleted = 0
    affected_pairs: set[tuple[uuid.UUID, uuid.UUID | None]] = set()

    while True:
        rows = (
            await db.execute(
                select(Notification.id, Notification.recipient_user_id, Notification.organization_id)
                .where(Notification.expires_at <= now)
                .limit(effective_batch)
            )
        ).all()
        if not rows:
            break

        ids_to_delete = [r[0] for r in rows]
        for _, uid, oid in rows:
            affected_pairs.add((uid, oid))

        res = await db.execute(
            delete(Notification).where(Notification.id.in_(ids_to_delete))
        )
        await db.commit()
        total_deleted += int(res.rowcount or 0)
        if len(rows) < effective_batch:
            break

    for uid, oid in affected_pairs:
        await invalidate_unread_count_cache(uid, oid)

    return total_deleted
