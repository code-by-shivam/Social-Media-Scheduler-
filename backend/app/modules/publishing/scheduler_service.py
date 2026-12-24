from datetime import UTC, datetime, timedelta
import logging
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.audit.service import (
    AuditOutcome,
    OrganizationAuditEventType,
    log_organization_event,
)
from app.modules.campaigns.models import Campaign, CampaignStatus
from app.modules.posts.models import ApprovalStatus, ContentRevision, MediaAsset, Post, PostStatus, PostTarget
from app.modules.publishing.coordination import build_external_target_key
from app.modules.publishing.events import emit_publishing_event
from app.modules.publishing.models import (
    OccurrenceStatus,
    OutboxStatus,
    PostSchedule,
    PostScheduleStatus,
    PublishingAttempt,
    PublishingAttemptStatus,
    PublishingErrorCategory,
    PublishingJob,
    PublishingJobStatus,
    PublishingOccurrence,
    PublishingOutbox,
    PublishingTarget,
    PublishingTargetStatus,
    PublishingTriggerType,
    RecurrenceEndType,
    RecurrenceStatus,
    RecurringPostRule,
)
from app.modules.publishing.timezone_utils import (
    compute_next_occurrence_local_date,
    get_zoneinfo,
    resolve_local_datetime_to_utc,
)
from app.modules.social_accounts.models import SocialAccount, SocialAccountStatus

logger = logging.getLogger(__name__)


async def flush_outbox_entries(db: AsyncSession, *, celery_sender: object, limit: int = 50) -> int:
    """Atomically claim PENDING outbox rows and submit them to Celery."""
    now = datetime.now(UTC)
    rows = (
        await db.execute(
            select(PublishingOutbox)
            .where(
                PublishingOutbox.status == OutboxStatus.PENDING,
                PublishingOutbox.available_at <= now,
            )
            .order_by(PublishingOutbox.created_at.asc())
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
    ).scalars().all()

    dispatched = 0
    for row in rows:
        row.attempts += 1
        try:
            target_id = row.payload.get("target_id")
            if row.event_type == "dispatch_target" and target_id:
                celery_sender(str(target_id))
            row.status = OutboxStatus.DISPATCHED
            row.dispatched_at = datetime.now(UTC)
            dispatched += 1
        except Exception as exc:
            row.last_error = str(exc)[:500]
            if row.attempts >= 5:
                row.status = OutboxStatus.FAILED
            else:
                row.available_at = datetime.now(UTC) + timedelta(seconds=5 * row.attempts)
    await db.commit()
    return dispatched


async def dispatch_due_schedules(db: AsyncSession, *, limit: int = 50) -> int:
    """Find due PENDING PostSchedules with FOR UPDATE SKIP LOCKED and enqueue their targets."""
    now = datetime.now(UTC)
    grace = timedelta(minutes=get_settings().PUBLISHING_MISSED_SCHEDULE_GRACE_MINUTES)
    schedules = (
        await db.execute(
            select(PostSchedule)
            .where(
                PostSchedule.status == PostScheduleStatus.PENDING,
                PostSchedule.is_held_by_campaign.is_(False),
                PostSchedule.scheduled_for <= now,
            )
            .order_by(PostSchedule.scheduled_for.asc())
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
    ).scalars().all()

    count = 0
    events_to_emit: list[tuple[uuid.UUID, uuid.UUID, str]] = []
    for sched in schedules:
        job = await db.get(PublishingJob, sched.publishing_job_id) if sched.publishing_job_id else None
        if job is None or job.status == PublishingJobStatus.CANCELLED:
            sched.status = PostScheduleStatus.CANCELLED
            continue

        # Documented Missed-Schedule Policy: schedules older than grace window expire rather than
        # silently publishing stale content after an extended outage.
        if sched.scheduled_for < (now - grace):
            sched.status = PostScheduleStatus.MISSED_EXPIRED
            job.status = PublishingJobStatus.FAILED
            job.completed_at = now
            targets = (
                await db.execute(
                    select(PublishingTarget).where(PublishingTarget.publishing_job_id == job.id)
                )
            ).scalars().all()
            for t in targets:
                if t.status == PublishingTargetStatus.SCHEDULED:
                    t.status = PublishingTargetStatus.FAILED
                    t.error_category = PublishingErrorCategory.CANCELLED
                    t.sanitized_error_message = (
                        "Scheduled publication missed its grace window after service downtime."
                    )
                    t.completed_at = now
            post = await db.get(Post, job.post_id)
            if post:
                post.status = PostStatus.FAILED
            events_to_emit.append((job.organization_id, job.id, "publishing.failed"))
            continue

        sched.status = PostScheduleStatus.DISPATCHED
        job.status = PublishingJobStatus.QUEUED
        targets = (
            await db.execute(
                select(PublishingTarget).where(PublishingTarget.publishing_job_id == job.id)
            )
        ).scalars().all()
        for t in targets:
            if t.status == PublishingTargetStatus.SCHEDULED:
                t.status = PublishingTargetStatus.QUEUED
                db.add(
                    PublishingOutbox(
                        organization_id=job.organization_id,
                        aggregate_type="publishing_target",
                        aggregate_id=t.id,
                        event_type="dispatch_target",
                        payload={"target_id": str(t.id), "job_id": str(job.id)},
                        status=OutboxStatus.PENDING,
                        available_at=now,
                    )
                )
        post = await db.get(Post, job.post_id)
        if post:
            post.status = PostStatus.PUBLISHING
        count += 1
        events_to_emit.append((job.organization_id, job.id, "publishing.queued"))

    await db.commit()
    for org_id, jid, ev in events_to_emit:
        await emit_publishing_event(organization_id=org_id, event_type=ev, job_id=jid)
    return count


async def dispatch_due_retries(db: AsyncSession, *, limit: int = 50) -> int:
    """Re-enqueue RETRY_SCHEDULED targets whose next_retry_at has arrived."""
    now = datetime.now(UTC)
    targets = (
        await db.execute(
            select(PublishingTarget)
            .where(
                PublishingTarget.status == PublishingTargetStatus.RETRY_SCHEDULED,
                PublishingTarget.next_retry_at <= now,
            )
            .order_by(PublishingTarget.next_retry_at.asc())
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
    ).scalars().all()

    count = 0
    for t in targets:
        parent_job = await db.get(PublishingJob, t.publishing_job_id)
        if parent_job and parent_job.is_held_by_campaign:
            continue
        t.status = PublishingTargetStatus.QUEUED
        db.add(
            PublishingOutbox(
                organization_id=t.organization_id,
                aggregate_type="publishing_target",
                aggregate_id=t.id,
                event_type="dispatch_target",
                payload={"target_id": str(t.id), "job_id": str(t.publishing_job_id)},
                status=OutboxStatus.PENDING,
                available_at=now,
            )
        )
        count += 1
    await db.commit()
    return count


async def recover_stale_locks_and_jobs(db: AsyncSession) -> int:
    """Reconcile targets whose worker lock lease expired (crash recovery).

    If a worker crashed while status == PUBLISHING, an external API request may have
    already been sent. Rather than blindly re-publishing and risking duplicates, we
    reconcile the in-flight attempt and move the target to VERIFICATION_REQUIRED.
    """
    now = datetime.now(UTC)
    stale_targets = (
        await db.execute(
            select(PublishingTarget)
            .where(
                PublishingTarget.status == PublishingTargetStatus.PUBLISHING,
                PublishingTarget.lock_expires_at.is_not(None),
                PublishingTarget.lock_expires_at < now,
            )
            .limit(50)
            .with_for_update(skip_locked=True)
        )
    ).scalars().all()

    recovered = 0
    events_to_emit: list[tuple[uuid.UUID, uuid.UUID, uuid.UUID]] = []
    for target in stale_targets:
        latest_attempt = (
            await db.execute(
                select(PublishingAttempt)
                .where(
                    PublishingAttempt.publishing_target_id == target.id,
                    PublishingAttempt.status == PublishingAttemptStatus.STARTED,
                )
                .order_by(PublishingAttempt.attempt_number.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if latest_attempt is not None:
            latest_attempt.status = PublishingAttemptStatus.UNCERTAIN_TIMEOUT
            latest_attempt.error_category = PublishingErrorCategory.UNCERTAIN_OUTCOME
            latest_attempt.sanitized_error_message = (
                "Worker lease expired before completion; external state requires verification."
            )
            latest_attempt.completed_at = now

        target.status = PublishingTargetStatus.VERIFICATION_REQUIRED
        target.error_category = PublishingErrorCategory.UNCERTAIN_OUTCOME
        target.sanitized_error_message = (
            "Worker interrupted during publishing. Verify on the social platform before retrying."
        )
        target.requires_verification = True
        target.lock_owner = None
        target.lock_expires_at = None

        job = await db.get(PublishingJob, target.publishing_job_id)
        if job is not None:
            job.status = PublishingJobStatus.VERIFICATION_REQUIRED
        recovered += 1
        events_to_emit.append((target.organization_id, target.publishing_job_id, target.id))

    await db.commit()
    for org_id, job_id, target_id in events_to_emit:
        await emit_publishing_event(
            organization_id=org_id,
            event_type="publishing.verification_required",
            job_id=job_id,
            payload={"target_id": str(target_id)},
        )
    return recovered


async def generate_due_recurrences(db: AsyncSession, *, limit: int = 25) -> int:
    """Materialize the next due PublishingOccurrence(s) for active RecurringPostRules.

    Never generates an unbounded future backlog or silently publishes all missed occurrences.
    """
    now = datetime.now(UTC)
    horizon = now + timedelta(minutes=2)
    rules = (
        await db.execute(
            select(RecurringPostRule)
            .where(
                RecurringPostRule.status == RecurrenceStatus.ACTIVE,
                RecurringPostRule.next_occurrence_at.is_not(None),
                RecurringPostRule.next_occurrence_at <= horizon,
            )
            .order_by(RecurringPostRule.next_occurrence_at.asc())
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
    ).scalars().all()

    generated = 0
    for rule in rules:
        post = await db.get(Post, rule.post_id)
        revision = await db.get(ContentRevision, rule.content_revision_id)
        if post is None or revision is None:
            rule.status = RecurrenceStatus.CANCELLED
            continue
        if post.campaign_id:
            camp = await db.get(Campaign, post.campaign_id)
            if camp and camp.status in (CampaignStatus.PAUSED, CampaignStatus.ARCHIVED):
                continue

        if (
            rule.end_type == RecurrenceEndType.MAX_OCCURRENCES
            and rule.max_occurrences is not None
            and rule.occurrences_generated >= rule.max_occurrences
        ):
            rule.status = RecurrenceStatus.COMPLETED
            rule.next_occurrence_at = None
            continue

        occ_index = rule.occurrences_generated + 1
        occ_key = f"{rule.id}:{occ_index}"
        scheduled_for = rule.next_occurrence_at or now

        # Check duplicate occurrence guard
        existing_occ = (
            await db.execute(
                select(PublishingOccurrence).where(PublishingOccurrence.occurrence_key == occ_key)
            )
        ).scalar_one_or_none()
        if existing_occ is None:
            occ = PublishingOccurrence(
                organization_id=rule.organization_id,
                recurring_rule_id=rule.id,
                post_id=rule.post_id,
                content_revision_id=rule.content_revision_id,
                occurrence_index=occ_index,
                occurrence_key=occ_key,
                scheduled_for=scheduled_for,
                organization_timezone=rule.organization_timezone,
                status=OccurrenceStatus.DISPATCHED,
            )
            db.add(occ)
            await db.flush()

            # Build snapshot & targets for this occurrence
            media_ids = [uuid.UUID(m) for m in (revision.media_asset_ids or [])]
            media_rows = (
                (await db.execute(select(MediaAsset).where(MediaAsset.id.in_(media_ids)))).scalars().all()
                if media_ids
                else []
            )
            media_by_id = {str(m.id): m for m in media_rows}

            target_ids = [uuid.UUID(tid) for tid in (rule.target_account_ids or [])]
            accounts = (
                (
                    await db.execute(
                        select(SocialAccount).where(
                            SocialAccount.id.in_(target_ids),
                            SocialAccount.organization_id == rule.organization_id,
                        )
                    )
                )
                .scalars()
                .all()
                if target_ids
                else []
            )

            job = PublishingJob(
                organization_id=rule.organization_id,
                post_id=rule.post_id,
                content_revision_id=rule.content_revision_id,
                publishing_occurrence_id=occ.id,
                idempotency_key=f"recurrence:{occ_key}",
                trigger_type=PublishingTriggerType.RECURRING,
                status=PublishingJobStatus.QUEUED,
                total_targets=len(accounts),
                snapshot_payload={
                    "post_id": str(post.id),
                    "revision_id": str(revision.id),
                    "occurrence_key": occ_key,
                },
                created_by=rule.created_by,
                scheduled_for=scheduled_for,
                organization_timezone=rule.organization_timezone,
            )
            db.add(job)
            await db.flush()
            occ.publishing_job_id = job.id

            for acc in accounts:
                acc_override = (revision.account_overrides or {}).get(str(acc.id)) or {}
                plat_override = (revision.platform_overrides or {}).get(acc.platform.value) or {}
                effective_text = (
                    acc_override.get("content")
                    or plat_override.get("content")
                    or revision.base_content
                )
                media_payload = [
                    {
                        "id": str(media_by_id[mid].id),
                        "url": media_by_id[mid].secure_url,
                        "resource_type": media_by_id[mid].resource_type.value,
                        "mime_type": media_by_id[mid].mime_type,
                    }
                    for mid in (revision.media_asset_ids or [])
                    if mid in media_by_id
                ]
                t = PublishingTarget(
                    organization_id=rule.organization_id,
                    publishing_job_id=job.id,
                    post_id=post.id,
                    social_account_id=acc.id,
                    platform=acc.platform,
                    external_target_key=build_external_target_key(acc.platform, acc.platform_account_id),
                    status=PublishingTargetStatus.QUEUED,
                    target_snapshot={
                        "text": effective_text,
                        "link_url": revision.link_url,
                        "media": media_payload,
                        "target_metadata": acc_override.get("metadata") or {},
                    },
                )
                db.add(t)
                await db.flush()
                db.add(
                    PublishingOutbox(
                        organization_id=rule.organization_id,
                        aggregate_type="publishing_target",
                        aggregate_id=t.id,
                        event_type="dispatch_target",
                        payload={"target_id": str(t.id), "job_id": str(job.id)},
                        status=OutboxStatus.PENDING,
                        available_at=now,
                    )
                )

            rule.occurrences_generated = occ_index
            rule.last_generated_at = now
            generated += 1

        # Advance next_occurrence_at past `now` (skipping missed backlog rather than flooding)
        tz = get_zoneinfo(rule.organization_timezone)
        cur_local_date = scheduled_for.astimezone(tz).date()
        next_date = compute_next_occurrence_local_date(
            frequency=rule.frequency.value,
            interval_value=rule.interval_value,
            start_date=rule.start_date,
            current_date=cur_local_date,
            weekdays=rule.weekdays,
            monthly_day=rule.monthly_day,
        )
        while True:
            try:
                next_utc, _ = resolve_local_datetime_to_utc(
                    next_date,
                    rule.publication_time,
                    rule.organization_timezone,
                    allow_past=True,
                )
            except Exception:
                # Fallback if DST gap/overlap hits on a future date: shift by +1 hour
                next_utc = datetime.combine(next_date, rule.publication_time).replace(tzinfo=tz).astimezone(UTC)
            if next_utc > now:
                break
            next_date = compute_next_occurrence_local_date(
                frequency=rule.frequency.value,
                interval_value=rule.interval_value,
                start_date=rule.start_date,
                current_date=next_date,
                weekdays=rule.weekdays,
                monthly_day=rule.monthly_day,
            )

        if (
            rule.end_type == RecurrenceEndType.END_DATE
            and rule.end_date is not None
            and next_date > rule.end_date
        ) or (
            rule.end_type == RecurrenceEndType.MAX_OCCURRENCES
            and rule.max_occurrences is not None
            and rule.occurrences_generated >= rule.max_occurrences
        ):
            rule.status = RecurrenceStatus.COMPLETED
            rule.next_occurrence_at = None
        else:
            rule.next_occurrence_at = next_utc

    await db.commit()
    return generated


async def sync_campaign_lifecycles(db: AsyncSession) -> int:
    """Transition PLANNED -> ACTIVE and ACTIVE -> COMPLETED based on campaign dates & org timezone.

    Never auto-activates DRAFT, PAUSED, or ARCHIVED campaigns.
    """
    now = datetime.now(UTC)
    candidates = (
        await db.execute(
            select(Campaign).where(
                Campaign.status.in_([CampaignStatus.PLANNED, CampaignStatus.ACTIVE]),
                Campaign.start_date.is_not(None),
                Campaign.end_date.is_not(None),
            )
        )
    ).scalars().all()

    updated = 0
    for camp in candidates:
        today_local = now.astimezone(get_zoneinfo(camp.timezone or "UTC")).date()
        if camp.status == CampaignStatus.PLANNED and camp.start_date <= today_local <= camp.end_date:
            camp.status = CampaignStatus.ACTIVE
            updated += 1
        elif camp.status in (CampaignStatus.PLANNED, CampaignStatus.ACTIVE) and camp.end_date < today_local:
            camp.status = CampaignStatus.COMPLETED
            camp.completed_at = now
            await log_organization_event(
                db,
                organization_id=camp.organization_id,
                actor_user_id=camp.updated_by or camp.created_by,
                action=OrganizationAuditEventType.CAMPAIGN_COMPLETED,
                resource_type="campaign",
                resource_id=str(camp.id),
                metadata={"end_date": str(camp.end_date)},
            )
            updated += 1

    if updated > 0:
        await db.commit()
    return updated
