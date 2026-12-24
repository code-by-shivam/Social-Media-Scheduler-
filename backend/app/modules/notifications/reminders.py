from datetime import UTC, datetime, timedelta
import logging
import uuid
from zoneinfo import ZoneInfo

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.campaigns.models import Campaign, CampaignStatus
from app.modules.notifications.models import (
    NotificationCategory,
    NotificationReminderDispatch,
    NotificationReminderPreference,
    NotificationSeverity,
    NotificationType,
)
from app.modules.notifications.recipients import (
    resolve_approval_reviewers,
    resolve_campaign_recipients,
    resolve_publishing_recipients,
)
from app.modules.notifications.service import broadcast_notifications, create_notifications
from app.modules.organizations.models import Organization, OrganizationStatus
from app.modules.posts.models import ApprovalStatus, Post, PostStatus
from app.modules.publishing.models import PostSchedule, PostScheduleStatus

logger = logging.getLogger(__name__)


def _format_in_org_tz(dt: datetime, tz_name: str) -> str:
    try:
        tz = ZoneInfo(tz_name or "UTC")
    except Exception:
        tz = ZoneInfo("UTC")
    local_dt = dt.astimezone(tz)
    return local_dt.strftime("%b %d, %Y at %I:%M %p %Z")


async def invalidate_post_reminders(
    db: AsyncSession,
    *,
    post_id: uuid.UUID,
) -> None:
    """Remove obsolete scheduled post reminder dispatches when a post is rescheduled or cancelled."""
    await db.execute(
        delete(NotificationReminderDispatch).where(
            NotificationReminderDispatch.resource_type == "post",
            NotificationReminderDispatch.resource_id == post_id,
            NotificationReminderDispatch.reminder_type == NotificationType.SCHEDULED_POST_REMINDER,
        )
    )


async def _get_user_reminder_pref(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    organization_id: uuid.UUID,
) -> NotificationReminderPreference | None:
    pref = (
        await db.execute(
            select(NotificationReminderPreference).where(
                NotificationReminderPreference.user_id == user_id,
                NotificationReminderPreference.organization_id == organization_id,
            )
        )
    ).scalar_one_or_none()
    if pref is not None:
        return pref
    return (
        await db.execute(
            select(NotificationReminderPreference).where(
                NotificationReminderPreference.user_id == user_id,
                NotificationReminderPreference.organization_id.is_(None),
            )
        )
    ).scalar_one_or_none()


async def _claim_reminder_dispatch(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    reminder_type: str,
    resource_type: str,
    resource_id: uuid.UUID,
    schedule_version: str,
    recipient_user_id: uuid.UUID,
) -> bool:
    stmt = (
        pg_insert(NotificationReminderDispatch)
        .values(
            id=uuid.uuid4(),
            organization_id=organization_id,
            reminder_type=reminder_type,
            resource_type=resource_type,
            resource_id=resource_id,
            schedule_version=schedule_version,
            recipient_user_id=recipient_user_id,
        )
        .on_conflict_do_nothing(constraint="uq_reminder_dispatch_dedup")
        .returning(NotificationReminderDispatch.id)
    )
    inserted = (await db.execute(stmt)).scalar_one_or_none()
    return inserted is not None


async def process_automated_reminders(db: AsyncSession) -> int:
    """Evaluate and dispatch due scheduled post, pending approval, and campaign deadline reminders."""
    now = datetime.now(UTC)
    created_all = []

    # 1. Upcoming scheduled post reminders (only future schedules within max window, preventing downtime flood)
    max_lookahead = now + timedelta(minutes=1440)
    schedules = (
        await db.execute(
            select(PostSchedule, Post, Organization)
            .join(Post, Post.id == PostSchedule.post_id)
            .join(Organization, Organization.id == PostSchedule.organization_id)
            .where(
                PostSchedule.status == PostScheduleStatus.PENDING,
                PostSchedule.scheduled_for > now,
                PostSchedule.scheduled_for <= max_lookahead,
                Post.status == PostStatus.SCHEDULED,
                Organization.status == OrganizationStatus.ACTIVE,
            )
        )
    ).all()

    for schedule, post, org in schedules:
        recipients = await resolve_publishing_recipients(
            db,
            org.id,
            post_id=post.id,
            author_user_id=post.created_by,
        )
        schedule_version = schedule.scheduled_for.isoformat()
        for recipient_id in recipients:
            pref = await _get_user_reminder_pref(db, user_id=recipient_id, organization_id=org.id)
            if pref is not None and not pref.scheduled_post_enabled:
                continue
            minutes_before = pref.scheduled_post_minutes_before if pref is not None else 30
            if schedule.scheduled_for > now + timedelta(minutes=minutes_before):
                continue

            claimed = await _claim_reminder_dispatch(
                db,
                organization_id=org.id,
                reminder_type=NotificationType.SCHEDULED_POST_REMINDER,
                resource_type="post",
                resource_id=post.id,
                schedule_version=schedule_version,
                recipient_user_id=recipient_id,
            )
            if not claimed:
                continue

            local_str = _format_in_org_tz(schedule.scheduled_for, org.timezone)
            created = await create_notifications(
                db,
                organization_id=org.id,
                recipient_user_ids=[recipient_id],
                event_id=f"reminder:scheduled_post:{post.id}:{schedule_version}",
                notification_type=NotificationType.SCHEDULED_POST_REMINDER,
                category=NotificationCategory.REMINDERS,
                severity=NotificationSeverity.INFO,
                title="Upcoming scheduled post",
                message=f"Post '{post.title or 'Untitled'}' is scheduled for {local_str}.",
                resource_type="post",
                resource_id=str(post.id),
                action_type="VIEW_POST_DETAILS",
                metadata={
                    "scheduled_for": schedule.scheduled_for.isoformat(),
                    "organization_timezone": org.timezone,
                },
            )
            created_all.extend(created)

    # 2. Pending approval reminders (older than threshold, bounded to 7 days to avoid downtime flood)
    approval_window_start = now - timedelta(days=7)
    pending_posts = (
        await db.execute(
            select(Post, Organization)
            .join(Organization, Organization.id == Post.organization_id)
            .where(
                Post.status == PostStatus.PENDING_APPROVAL,
                Post.approval_status == ApprovalStatus.PENDING,
                Post.updated_at >= approval_window_start,
                Organization.status == OrganizationStatus.ACTIVE,
            )
        )
    ).all()

    for post, org in pending_posts:
        reviewers = await resolve_approval_reviewers(db, org.id, exclude_user_id=post.created_by)
        version = post.updated_at.isoformat()
        for recipient_id in reviewers:
            pref = await _get_user_reminder_pref(db, user_id=recipient_id, organization_id=org.id)
            if pref is not None and not pref.pending_approval_enabled:
                continue
            hours_after = pref.pending_approval_hours_after if pref is not None else 24
            if post.updated_at > now - timedelta(hours=hours_after):
                continue

            claimed = await _claim_reminder_dispatch(
                db,
                organization_id=org.id,
                reminder_type=NotificationType.PENDING_APPROVAL_REMINDER,
                resource_type="post",
                resource_id=post.id,
                schedule_version=version,
                recipient_user_id=recipient_id,
            )
            if not claimed:
                continue

            created = await create_notifications(
                db,
                organization_id=org.id,
                recipient_user_ids=[recipient_id],
                event_id=f"reminder:pending_approval:{post.id}:{version}",
                notification_type=NotificationType.PENDING_APPROVAL_REMINDER,
                category=NotificationCategory.REMINDERS,
                severity=NotificationSeverity.ACTION_REQUIRED,
                title="Pending post approval reminder",
                message=f"Post '{post.title or 'Untitled'}' has been awaiting approval for over {hours_after}h.",
                resource_type="post",
                resource_id=str(post.id),
                action_type="REVIEW_POST",
                metadata={"hours_pending": hours_after},
            )
            created_all.extend(created)

    # 3. Campaign deadline reminders
    campaigns = (
        await db.execute(
            select(Campaign, Organization)
            .join(Organization, Organization.id == Campaign.organization_id)
            .where(
                Campaign.status.in_([CampaignStatus.ACTIVE, CampaignStatus.SCHEDULED]),
                Campaign.end_date.is_not(None),
                Organization.status == OrganizationStatus.ACTIVE,
            )
        )
    ).all()

    for campaign, org in campaigns:
        if campaign.end_date is None:
            continue
        try:
            tz = ZoneInfo(org.timezone or "UTC")
        except Exception:
            tz = ZoneInfo("UTC")
        deadline_utc = datetime.combine(campaign.end_date, datetime.max.time().replace(microsecond=0), tzinfo=tz).astimezone(UTC)
        if deadline_utc <= now:
            continue

        recipients = await resolve_campaign_recipients(db, org.id, campaign.id)
        version = campaign.end_date.isoformat()
        for recipient_id in recipients:
            pref = await _get_user_reminder_pref(db, user_id=recipient_id, organization_id=org.id)
            if pref is not None and not pref.campaign_deadline_enabled:
                continue
            hours_before = pref.campaign_deadline_hours_before if pref is not None else 24
            if deadline_utc > now + timedelta(hours=hours_before):
                continue

            claimed = await _claim_reminder_dispatch(
                db,
                organization_id=org.id,
                reminder_type=NotificationType.CAMPAIGN_DEADLINE_REMINDER,
                resource_type="campaign",
                resource_id=campaign.id,
                schedule_version=version,
                recipient_user_id=recipient_id,
            )
            if not claimed:
                continue

            created = await create_notifications(
                db,
                organization_id=org.id,
                recipient_user_ids=[recipient_id],
                event_id=f"reminder:campaign_deadline:{campaign.id}:{version}",
                notification_type=NotificationType.CAMPAIGN_DEADLINE_REMINDER,
                category=NotificationCategory.REMINDERS,
                severity=NotificationSeverity.WARNING,
                title="Upcoming campaign deadline",
                message=f"Campaign '{campaign.name}' ends on {campaign.end_date.isoformat()}.",
                resource_type="campaign",
                resource_id=str(campaign.id),
                action_type="VIEW_CAMPAIGN",
                metadata={"end_date": campaign.end_date.isoformat()},
            )
            created_all.extend(created)

    await db.commit()
    if created_all:
        await broadcast_notifications(db, created_all)
    return len(created_all)
