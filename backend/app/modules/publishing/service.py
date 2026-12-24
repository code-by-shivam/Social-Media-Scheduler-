from datetime import UTC, datetime
import logging
from typing import Any
import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.publishing.adapters import get_publishing_adapter
from app.integrations.publishing.base import MediaItem, PublishingPayload
from app.modules.audit.service import (
    AuditOutcome,
    OrganizationAuditEventType,
    log_organization_event,
)
from app.modules.organizations.models import Membership, MembershipRole, Organization
from app.modules.posts.models import (
    ApprovalStatus,
    ContentRevision,
    MediaAsset,
    Post,
    PostStatus,
    PostTarget,
)
from app.modules.posts.service import is_approval_required_for_actor
from app.modules.publishing.coordination import build_external_target_key
from app.modules.notifications.models import (
    NotificationCategory,
    NotificationSeverity,
    NotificationType,
)
from app.modules.notifications.recipients import resolve_publishing_recipients
from app.modules.notifications.reminders import invalidate_post_reminders
from app.modules.notifications.triggers import notify_safely
from app.modules.publishing.events import emit_publishing_event
from app.modules.publishing.models import (
    OutboxStatus,
    PostSchedule,
    PostScheduleStatus,
    PublishingAttempt,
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
from app.modules.publishing.schemas import (
    PublishingAttemptResponse,
    PublishingHealthResponse,
    PublishingJobListResponse,
    PublishingJobResponse,
    PublishingQueueSummary,
    PublishingTargetResponse,
    PublishNowRequest,
    RecurringPreviewItem,
    RecurringPreviewRequest,
    RecurringRuleCreateRequest,
    RecurringRuleResponse,
    RecurringRuleUpdateRequest,
    ReschedulePostRequest,
    RetryTargetsRequest,
    SchedulePostRequest,
)
from app.modules.publishing.scheduler_service import flush_outbox_entries
from app.modules.publishing.timezone_utils import (
    ScheduleTimeError,
    compute_next_occurrence_local_date,
    resolve_local_datetime_to_utc,
)
from app.modules.social_accounts.models import (
    SocialAccount,
    SocialAccountAssignment,
    SocialAccountStatus,
    SocialPlatform,
)

logger = logging.getLogger(__name__)


async def _validate_and_resolve_publishing_inputs(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    post_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    membership: Membership,
    effective_permissions: set[str],
    requested_account_ids: list[uuid.UUID] | None,
) -> tuple[Organization, Post, ContentRevision, list[tuple[SocialAccount, PostTarget | None, str, dict[str, Any]]], list[MediaAsset]]:
    org = await db.get(Organization, organization_id)
    if org is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")

    post = (
        await db.execute(
            select(Post).where(Post.id == post_id, Post.organization_id == organization_id)
        )
    ).scalar_one_or_none()
    if post is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found.")

    if post.current_revision_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Post has no content revision to publish.",
        )
    revision = await db.get(ContentRevision, post.current_revision_id)
    if revision is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current content revision could not be found.",
        )

    # Verify approval policy
    requires_approval = await is_approval_required_for_actor(
        db,
        organization_id=organization_id,
        membership=membership,
        effective_permissions=effective_permissions,
    )
    if requires_approval and post.approval_status != ApprovalStatus.APPROVED:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Post must be approved by an Owner or Admin before publishing or scheduling.",
        )
    if post.approval_status == ApprovalStatus.REJECTED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Rejected posts cannot be published until edited and approved.",
        )

    # Resolve target social accounts
    post_targets = (
        await db.execute(select(PostTarget).where(PostTarget.post_id == post.id))
    ).scalars().all()
    pt_by_acc = {pt.social_account_id: pt for pt in post_targets}
    target_account_ids = requested_account_ids or [pt.social_account_id for pt in post_targets]
    if not target_account_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one social account target must be selected.",
        )

    accounts = (
        await db.execute(
            select(SocialAccount).where(
                SocialAccount.id.in_(target_account_ids),
                SocialAccount.organization_id == organization_id,
            )
        )
    ).scalars().all()
    acc_map = {a.id: a for a in accounts}
    if len(acc_map) != len(set(target_account_ids)):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="One or more selected social accounts do not belong to this organization.",
        )

    # Verify member assignments if MEMBER role
    assigned_ids: set[uuid.UUID] | None = None
    if membership.role == MembershipRole.MEMBER:
        assigned_rows = (
            await db.execute(
                select(SocialAccountAssignment.social_account_id).where(
                    SocialAccountAssignment.organization_id == organization_id,
                    SocialAccountAssignment.membership_id == membership.id,
                )
            )
        ).scalars().all()
        assigned_ids = set(assigned_rows)

    # Verify attached media availability
    media_ids = [uuid.UUID(mid) for mid in (revision.media_asset_ids or [])]
    media_rows = (
        (
            await db.execute(
                select(MediaAsset).where(
                    MediaAsset.id.in_(media_ids),
                    MediaAsset.organization_id == organization_id,
                )
            )
        )
        .scalars()
        .all()
        if media_ids
        else []
    )
    if len(media_rows) != len(set(media_ids)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="One or more attached media assets are unavailable or deleted.",
        )
    media_by_id = {str(m.id): m for m in media_rows}
    ordered_media = [media_by_id[mid] for mid in (revision.media_asset_ids or []) if mid in media_by_id]
    media_items = tuple(
        MediaItem(
            id=str(m.id),
            url=m.secure_url,
            resource_type=m.resource_type.value,
            mime_type=m.mime_type,
        )
        for m in ordered_media
    )

    resolved_targets: list[tuple[SocialAccount, PostTarget | None, str, dict[str, Any]]] = []
    validation_errors: list[str] = []
    for aid in dict.fromkeys(target_account_ids):
        acc = acc_map[aid]
        if assigned_ids is not None and acc.id not in assigned_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"You are not assigned access to social account '{acc.account_name}'.",
            )
        if acc.status != SocialAccountStatus.CONNECTED:
            validation_errors.append(
                f"{acc.account_name} ({acc.platform.value}) is not connected (status: {acc.status.value})."
            )
            continue

        pt = pt_by_acc.get(acc.id)
        acc_override = (revision.account_overrides or {}).get(str(acc.id)) or {}
        plat_override = (revision.platform_overrides or {}).get(acc.platform.value) or {}
        effective_text = (
            acc_override.get("content")
            or (pt.custom_content if pt and pt.custom_content else None)
            or plat_override.get("content")
            or revision.base_content
        )
        target_meta = {
            **(pt.target_metadata if pt and pt.target_metadata else {}),
            **(acc_override.get("metadata") or {}),
        }

        adapter = get_publishing_adapter(acc.platform)
        errs = adapter.validate_payload(
            PublishingPayload(
                platform=acc.platform,
                connected_account_id=acc.connected_account_id,
                provider_user_id=acc.provider_user_id,
                platform_account_id=acc.platform_account_id,
                account_type=acc.account_type,
                text=effective_text,
                link_url=revision.link_url,
                media=media_items,
                target_metadata=target_meta,
            )
        )
        if errs:
            validation_errors.extend(f"{acc.account_name}: {e}" for e in errs)
        resolved_targets.append((acc, pt, effective_text, target_meta))

    if validation_errors:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Pre-publish validation failed: " + " | ".join(validation_errors),
        )

    return org, post, revision, resolved_targets, ordered_media


def _media_snapshot(ordered_media: list[MediaAsset]) -> list[dict[str, Any]]:
    return [
        {
            "id": str(m.id),
            "url": m.secure_url,
            "resource_type": m.resource_type.value,
            "mime_type": m.mime_type,
        }
        for m in ordered_media
    ]


async def build_job_response(
    db: AsyncSession, job: PublishingJob, *, include_attempts: bool = True
) -> PublishingJobResponse:
    post = await db.get(Post, job.post_id)
    targets = (
        await db.execute(
            select(PublishingTarget)
            .where(PublishingTarget.publishing_job_id == job.id)
            .order_by(PublishingTarget.created_at.asc())
        )
    ).scalars().all()
    acc_ids = [t.social_account_id for t in targets]
    accounts = (
        (await db.execute(select(SocialAccount).where(SocialAccount.id.in_(acc_ids)))).scalars().all()
        if acc_ids
        else []
    )
    acc_map = {a.id: a for a in accounts}

    attempts_by_target: dict[uuid.UUID, list[PublishingAttempt]] = {}
    if include_attempts and targets:
        target_ids = [t.id for t in targets]
        attempt_rows = (
            await db.execute(
                select(PublishingAttempt)
                .where(PublishingAttempt.publishing_target_id.in_(target_ids))
                .order_by(PublishingAttempt.attempt_number.asc())
            )
        ).scalars().all()
        for a in attempt_rows:
            attempts_by_target.setdefault(a.publishing_target_id, []).append(a)

    return PublishingJobResponse(
        id=job.id,
        organization_id=job.organization_id,
        post_id=job.post_id,
        post_title=post.title if post else None,
        post_content_preview=(post.base_content[:140] if post and post.base_content else None),
        content_revision_id=job.content_revision_id,
        idempotency_key=job.idempotency_key,
        trigger_type=job.trigger_type,
        status=job.status,
        total_targets=job.total_targets,
        completed_targets=job.completed_targets,
        failed_targets=job.failed_targets,
        scheduled_for=job.scheduled_for,
        organization_timezone=job.organization_timezone,
        created_by=job.created_by,
        started_at=job.started_at,
        completed_at=job.completed_at,
        cancelled_at=job.cancelled_at,
        created_at=job.created_at,
        updated_at=job.updated_at,
        targets=[
            PublishingTargetResponse(
                id=t.id,
                publishing_job_id=t.publishing_job_id,
                social_account_id=t.social_account_id,
                account_name=acc_map[t.social_account_id].account_name if t.social_account_id in acc_map else None,
                username=acc_map[t.social_account_id].username if t.social_account_id in acc_map else None,
                platform=t.platform,
                external_target_key=t.external_target_key,
                status=t.status,
                attempt_count=t.attempt_count,
                max_retries=t.max_retries,
                next_retry_at=t.next_retry_at,
                external_post_id=t.external_post_id,
                external_post_url=t.external_post_url,
                error_category=t.error_category,
                sanitized_error_message=t.sanitized_error_message,
                requires_reconnection=t.requires_reconnection,
                requires_verification=t.requires_verification,
                started_at=t.started_at,
                completed_at=t.completed_at,
                attempts=[
                    PublishingAttemptResponse(
                        id=a.id,
                        attempt_number=a.attempt_number,
                        worker_id=a.worker_id,
                        correlation_id=a.correlation_id,
                        status=a.status,
                        external_post_id=a.external_post_id,
                        external_post_url=a.external_post_url,
                        error_category=a.error_category,
                        sanitized_error_message=a.sanitized_error_message,
                        retry_after_seconds=a.retry_after_seconds,
                        started_at=a.started_at,
                        completed_at=a.completed_at,
                    )
                    for a in attempts_by_target.get(t.id, [])
                ],
            )
            for t in targets
        ],
    )


async def publish_now(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    membership: Membership,
    effective_permissions: set[str],
    payload: PublishNowRequest,
    immediate_dispatcher: Any = None,
) -> PublishingJobResponse:
    """Create immutable snapshot, durable job/target/outbox records, and dispatch immediately."""
    existing = (
        await db.execute(
            select(PublishingJob).where(
                PublishingJob.organization_id == organization_id,
                PublishingJob.idempotency_key == payload.idempotency_key,
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        return await build_job_response(db, existing)

    org, post, revision, resolved_targets, ordered_media = await _validate_and_resolve_publishing_inputs(
        db,
        organization_id=organization_id,
        post_id=payload.post_id,
        actor_user_id=actor_user_id,
        membership=membership,
        effective_permissions=effective_permissions,
        requested_account_ids=payload.social_account_ids,
    )

    now = datetime.now(UTC)
    media_snap = _media_snapshot(ordered_media)
    job = PublishingJob(
        organization_id=organization_id,
        post_id=post.id,
        content_revision_id=revision.id,
        idempotency_key=payload.idempotency_key,
        trigger_type=PublishingTriggerType.IMMEDIATE,
        status=PublishingJobStatus.QUEUED,
        total_targets=len(resolved_targets),
        snapshot_payload={
            "post_id": str(post.id),
            "revision_id": str(revision.id),
            "revision_number": revision.revision_number,
            "base_content": revision.base_content,
            "link_url": revision.link_url,
            "media": media_snap,
        },
        created_by=actor_user_id,
        organization_timezone=org.timezone or "UTC",
    )
    db.add(job)
    await db.flush()

    for acc, pt, effective_text, target_meta in resolved_targets:
        t = PublishingTarget(
            organization_id=organization_id,
            publishing_job_id=job.id,
            post_id=post.id,
            post_target_id=pt.id if pt else None,
            social_account_id=acc.id,
            platform=acc.platform,
            external_target_key=build_external_target_key(acc.platform, acc.platform_account_id),
            status=PublishingTargetStatus.QUEUED,
            target_snapshot={
                "text": effective_text,
                "link_url": revision.link_url,
                "media": media_snap,
                "target_metadata": target_meta,
            },
        )
        db.add(t)
        await db.flush()
        db.add(
            PublishingOutbox(
                organization_id=organization_id,
                aggregate_type="publishing_target",
                aggregate_id=t.id,
                event_type="dispatch_target",
                payload={"target_id": str(t.id), "job_id": str(job.id)},
                status=OutboxStatus.PENDING,
                available_at=now,
            )
        )

    post.status = PostStatus.PUBLISHING
    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action=OrganizationAuditEventType.PUBLISHING_REQUESTED,
        resource_type="publishing_job",
        resource_id=str(job.id),
        metadata={"trigger": "IMMEDIATE", "target_count": len(resolved_targets)},
    )
    await db.commit()
    await emit_publishing_event(
        organization_id=organization_id,
        event_type="publishing.queued",
        job_id=job.id,
        payload={"total_targets": len(resolved_targets)},
    )

    # Flush outbox immediately without waiting for Celery Beat
    if immediate_dispatcher is not None:
        try:
            await flush_outbox_entries(db, celery_sender=immediate_dispatcher)
        except Exception as exc:
            logger.warning("Immediate outbox flush failed (Beat will recover): %s", exc)

    await db.refresh(job)
    return await build_job_response(db, job)


async def schedule_post(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    membership: Membership,
    effective_permissions: set[str],
    payload: SchedulePostRequest,
) -> PublishingJobResponse:
    """Schedule a post for future publication in the organization's IANA timezone."""
    existing = (
        await db.execute(
            select(PublishingJob).where(
                PublishingJob.organization_id == organization_id,
                PublishingJob.idempotency_key == payload.idempotency_key,
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        return await build_job_response(db, existing)

    org, post, revision, resolved_targets, ordered_media = await _validate_and_resolve_publishing_inputs(
        db,
        organization_id=organization_id,
        post_id=payload.post_id,
        actor_user_id=actor_user_id,
        membership=membership,
        effective_permissions=effective_permissions,
        requested_account_ids=payload.social_account_ids,
    )

    iana_tz = org.timezone or "UTC"
    try:
        scheduled_utc, local_iso = resolve_local_datetime_to_utc(
            payload.scheduled_date,
            payload.scheduled_time,
            iana_tz,
            allow_past=False,
            min_lead_seconds=30,
        )
    except ScheduleTimeError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    media_snap = _media_snapshot(ordered_media)
    job = PublishingJob(
        organization_id=organization_id,
        post_id=post.id,
        content_revision_id=revision.id,
        idempotency_key=payload.idempotency_key,
        trigger_type=PublishingTriggerType.SCHEDULED,
        status=PublishingJobStatus.SCHEDULED,
        total_targets=len(resolved_targets),
        snapshot_payload={
            "post_id": str(post.id),
            "revision_id": str(revision.id),
            "revision_number": revision.revision_number,
            "base_content": revision.base_content,
            "link_url": revision.link_url,
            "media": media_snap,
        },
        created_by=actor_user_id,
        scheduled_for=scheduled_utc,
        organization_timezone=iana_tz,
    )
    db.add(job)
    await db.flush()

    sched = PostSchedule(
        organization_id=organization_id,
        post_id=post.id,
        content_revision_id=revision.id,
        publishing_job_id=job.id,
        scheduled_for=scheduled_utc,
        organization_timezone=iana_tz,
        local_scheduled_at=local_iso,
        status=PostScheduleStatus.PENDING,
        created_by=actor_user_id,
    )
    db.add(sched)
    await db.flush()
    job.post_schedule_id = sched.id

    for acc, pt, effective_text, target_meta in resolved_targets:
        db.add(
            PublishingTarget(
                organization_id=organization_id,
                publishing_job_id=job.id,
                post_id=post.id,
                post_target_id=pt.id if pt else None,
                social_account_id=acc.id,
                platform=acc.platform,
                external_target_key=build_external_target_key(acc.platform, acc.platform_account_id),
                status=PublishingTargetStatus.SCHEDULED,
                target_snapshot={
                    "text": effective_text,
                    "link_url": revision.link_url,
                    "media": media_snap,
                    "target_metadata": target_meta,
                },
            )
        )

    post.status = PostStatus.SCHEDULED
    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action=OrganizationAuditEventType.SCHEDULE_CREATED,
        resource_type="publishing_job",
        resource_id=str(job.id),
        metadata={"scheduled_for": scheduled_utc.isoformat(), "timezone": iana_tz},
    )
    recipients = await resolve_publishing_recipients(
        db, organization_id, post_id=post.id, author_user_id=post.created_by
    )
    await notify_safely(
        db,
        organization_id=organization_id,
        recipient_user_ids=recipients,
        actor_user_id=actor_user_id,
        event_id=f"publishing:scheduled:{job.id}",
        notification_type=NotificationType.POST_SCHEDULED,
        category=NotificationCategory.PUBLISHING,
        severity=NotificationSeverity.INFO,
        title="Post scheduled",
        message=f"Post '{post.title or 'Untitled'}' is scheduled for {local_iso}.",
        resource_type="publishing_job",
        resource_id=str(job.id),
        action_type="VIEW_PUBLISHING_PROGRESS",
        metadata={"post_id": str(post.id), "scheduled_for": scheduled_utc.isoformat()},
        commit_and_broadcast=True,
    )
    await db.commit()
    await db.refresh(job)
    return await build_job_response(db, job)


async def list_publishing_jobs(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    search: str | None = None,
    status_filter: PublishingJobStatus | None = None,
    platform_filter: SocialPlatform | None = None,
    social_account_id: uuid.UUID | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    history_only: bool = False,
    page: int = 1,
    page_size: int = 20,
) -> PublishingJobListResponse:
    # Summary counts across entire organization
    summary_rows = (
        await db.execute(
            select(PublishingJob.status, func.count(PublishingJob.id))
            .where(PublishingJob.organization_id == organization_id)
            .group_by(PublishingJob.status)
        )
    ).all()
    counts = {st: cnt for st, cnt in summary_rows}
    summary = PublishingQueueSummary(
        scheduled=counts.get(PublishingJobStatus.SCHEDULED, 0),
        queued=counts.get(PublishingJobStatus.QUEUED, 0),
        publishing=counts.get(PublishingJobStatus.PUBLISHING, 0)
        + counts.get(PublishingJobStatus.RETRY_SCHEDULED, 0),
        published=counts.get(PublishingJobStatus.PUBLISHED, 0),
        partially_published=counts.get(PublishingJobStatus.PARTIALLY_PUBLISHED, 0),
        failed=counts.get(PublishingJobStatus.FAILED, 0)
        + counts.get(PublishingJobStatus.VERIFICATION_REQUIRED, 0),
    )

    stmt = select(PublishingJob).where(PublishingJob.organization_id == organization_id)
    if history_only:
        stmt = stmt.where(
            PublishingJob.status.in_(
                [
                    PublishingJobStatus.PUBLISHED,
                    PublishingJobStatus.PARTIALLY_PUBLISHED,
                    PublishingJobStatus.FAILED,
                    PublishingJobStatus.CANCELLED,
                    PublishingJobStatus.VERIFICATION_REQUIRED,
                ]
            )
        )
    if status_filter is not None:
        stmt = stmt.where(PublishingJob.status == status_filter)
    if date_from is not None:
        stmt = stmt.where(PublishingJob.created_at >= date_from)
    if date_to is not None:
        stmt = stmt.where(PublishingJob.created_at <= date_to)
    if platform_filter is not None or social_account_id is not None:
        subq = select(PublishingTarget.publishing_job_id).where(
            PublishingTarget.organization_id == organization_id
        )
        if platform_filter is not None:
            subq = subq.where(PublishingTarget.platform == platform_filter)
        if social_account_id is not None:
            subq = subq.where(PublishingTarget.social_account_id == social_account_id)
        stmt = stmt.where(PublishingJob.id.in_(subq))
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        post_subq = select(Post.id).where(
            Post.organization_id == organization_id,
            or_(Post.title.ilike(pattern), Post.base_content.ilike(pattern)),
        )
        stmt = stmt.where(PublishingJob.post_id.in_(post_subq))

    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    jobs = (
        await db.execute(
            stmt.order_by(PublishingJob.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()
    items = [await build_job_response(db, j, include_attempts=True) for j in jobs]
    return PublishingJobListResponse(
        items=items, total=total, page=page, page_size=page_size, summary=summary
    )


async def reschedule_job(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    job_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    payload: ReschedulePostRequest,
) -> PublishingJobResponse:
    job = (
        await db.execute(
            select(PublishingJob)
            .where(PublishingJob.id == job_id, PublishingJob.organization_id == organization_id)
            .with_for_update()
        )
    ).scalar_one_or_none()
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Publishing job not found.")
    if job.status != PublishingJobStatus.SCHEDULED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot reschedule job in status {job.status.value}.",
        )

    org = await db.get(Organization, organization_id)
    iana_tz = (org.timezone if org else None) or job.organization_timezone or "UTC"
    try:
        new_utc, local_iso = resolve_local_datetime_to_utc(
            payload.scheduled_date,
            payload.scheduled_time,
            iana_tz,
            allow_past=False,
            min_lead_seconds=30,
        )
    except ScheduleTimeError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    job.scheduled_for = new_utc
    job.organization_timezone = iana_tz
    sched = (
        await db.execute(
            select(PostSchedule).where(
                PostSchedule.publishing_job_id == job.id,
                PostSchedule.status == PostScheduleStatus.PENDING,
            )
        )
    ).scalar_one_or_none()
    if sched is not None:
        sched.scheduled_for = new_utc
        sched.organization_timezone = iana_tz
        sched.local_scheduled_at = local_iso
        sched.updated_by = actor_user_id

    await invalidate_post_reminders(db, post_id=job.post_id)
    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action=OrganizationAuditEventType.SCHEDULE_UPDATED,
        resource_type="publishing_job",
        resource_id=str(job.id),
        metadata={"new_scheduled_for": new_utc.isoformat(), "timezone": iana_tz},
    )
    await db.commit()
    await db.refresh(job)
    return await build_job_response(db, job)


async def cancel_job(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    job_id: uuid.UUID,
    actor_user_id: uuid.UUID,
) -> PublishingJobResponse:
    job = (
        await db.execute(
            select(PublishingJob)
            .where(PublishingJob.id == job_id, PublishingJob.organization_id == organization_id)
            .with_for_update()
        )
    ).scalar_one_or_none()
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Publishing job not found.")

    if job.status in (PublishingJobStatus.PUBLISHED, PublishingJobStatus.CANCELLED):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Job is already {job.status.value} and cannot be cancelled.",
        )

    now = datetime.now(UTC)
    targets = (
        await db.execute(
            select(PublishingTarget)
            .where(PublishingTarget.publishing_job_id == job.id)
            .with_for_update()
        )
    ).scalars().all()

    cancellable_statuses = {
        PublishingTargetStatus.SCHEDULED,
        PublishingTargetStatus.QUEUED,
        PublishingTargetStatus.RETRY_SCHEDULED,
    }
    cancelled_any = False
    for t in targets:
        if t.status in cancellable_statuses:
            t.status = PublishingTargetStatus.CANCELLED
            t.next_retry_at = None
            t.completed_at = now
            cancelled_any = True

    if not cancelled_any and any(t.status == PublishingTargetStatus.PUBLISHING for t in targets):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="External publishing requests are already in flight and cannot be cancelled.",
        )

    sched = (
        await db.execute(
            select(PostSchedule).where(PostSchedule.publishing_job_id == job.id)
        )
    ).scalar_one_or_none()
    if sched is not None and sched.status == PostScheduleStatus.PENDING:
        sched.status = PostScheduleStatus.CANCELLED
        sched.updated_by = actor_user_id

    if all(t.status == PublishingTargetStatus.CANCELLED for t in targets):
        job.status = PublishingJobStatus.CANCELLED
        job.cancelled_at = now
        job.cancelled_by = actor_user_id
        job.completed_at = now
        post = await db.get(Post, job.post_id)
        if post:
            post.status = PostStatus.CANCELLED
    elif any(t.status == PublishingTargetStatus.PUBLISHED for t in targets):
        job.status = PublishingJobStatus.PARTIALLY_PUBLISHED
        job.cancelled_at = now
        job.cancelled_by = actor_user_id

    await invalidate_post_reminders(db, post_id=job.post_id)
    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action=OrganizationAuditEventType.PUBLISHING_CANCELLED,
        resource_type="publishing_job",
        resource_id=str(job.id),
    )
    recipients = await resolve_publishing_recipients(
        db, organization_id, post_id=job.post_id, author_user_id=job.created_by
    )
    await notify_safely(
        db,
        organization_id=organization_id,
        recipient_user_ids=recipients,
        actor_user_id=actor_user_id,
        event_id=f"publishing:cancelled:{job.id}",
        notification_type=NotificationType.PUBLICATION_CANCELLED,
        category=NotificationCategory.PUBLISHING,
        severity=NotificationSeverity.WARNING,
        title="Publication cancelled",
        message="A scheduled publication was cancelled.",
        resource_type="publishing_job",
        resource_id=str(job.id),
        action_type="VIEW_PUBLISHING_PROGRESS",
        metadata={"post_id": str(job.post_id)},
        commit_and_broadcast=True,
    )
    await db.commit()
    await emit_publishing_event(
        organization_id=organization_id,
        event_type="publishing.cancelled",
        job_id=job.id,
        payload={"job_status": job.status.value},
    )
    await db.refresh(job)
    return await build_job_response(db, job)


async def retry_failed_targets(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    job_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    membership: Membership,
    payload: RetryTargetsRequest,
    immediate_dispatcher: Any = None,
) -> PublishingJobResponse:
    job = (
        await db.execute(
            select(PublishingJob).where(
                PublishingJob.id == job_id, PublishingJob.organization_id == organization_id
            )
        )
    ).scalar_one_or_none()
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Publishing job not found.")

    targets = (
        await db.execute(
            select(PublishingTarget).where(PublishingTarget.publishing_job_id == job.id)
        )
    ).scalars().all()

    assigned_ids: set[uuid.UUID] | None = None
    if membership.role == MembershipRole.MEMBER:
        assigned_rows = (
            await db.execute(
                select(SocialAccountAssignment.social_account_id).where(
                    SocialAccountAssignment.organization_id == organization_id,
                    SocialAccountAssignment.membership_id == membership.id,
                )
            )
        ).scalars().all()
        assigned_ids = set(assigned_rows)

    now = datetime.now(UTC)
    requested_set = set(payload.target_ids) if payload.target_ids else None
    retried = 0
    for t in targets:
        if requested_set is not None and t.id not in requested_set:
            continue
        # Never retry already published targets!
        if t.status == PublishingTargetStatus.PUBLISHED:
            continue
        if t.status not in (
            PublishingTargetStatus.FAILED,
            PublishingTargetStatus.VERIFICATION_REQUIRED,
        ):
            continue
        if assigned_ids is not None and t.social_account_id not in assigned_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have access to retry one or more selected social accounts.",
            )
        t.status = PublishingTargetStatus.QUEUED
        t.next_retry_at = None
        t.requires_verification = False
        t.error_category = None
        t.sanitized_error_message = None
        t.max_retries = max(t.max_retries, t.attempt_count + 1)
        db.add(
            PublishingOutbox(
                organization_id=organization_id,
                aggregate_type="publishing_target",
                aggregate_id=t.id,
                event_type="dispatch_target",
                payload={"target_id": str(t.id), "job_id": str(job.id)},
                status=OutboxStatus.PENDING,
                available_at=now,
            )
        )
        retried += 1

    if retried == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No eligible failed or verification-required targets to retry.",
        )

    job.status = PublishingJobStatus.QUEUED
    job.completed_at = None
    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action=OrganizationAuditEventType.PUBLISHING_MANUAL_RETRY,
        resource_type="publishing_job",
        resource_id=str(job.id),
        metadata={"retried_targets": retried},
    )
    await db.commit()
    await emit_publishing_event(
        organization_id=organization_id,
        event_type="publishing.queued",
        job_id=job.id,
        payload={"retried_targets": retried},
    )
    if immediate_dispatcher is not None:
        try:
            await flush_outbox_entries(db, celery_sender=immediate_dispatcher)
        except Exception as exc:
            logger.warning("Retry outbox flush failed: %s", exc)
    await db.refresh(job)
    return await build_job_response(db, job)


def preview_recurring_dates(
    payload: RecurringPreviewRequest, iana_timezone: str
) -> list[RecurringPreviewItem]:
    """Compute upcoming occurrence timestamps in the organization's IANA timezone."""
    items: list[RecurringPreviewItem] = []
    cur_date = payload.start_date
    for idx in range(1, payload.count + 1):
        if payload.end_type == RecurrenceEndType.END_DATE and payload.end_date and cur_date > payload.end_date:
            break
        if (
            payload.end_type == RecurrenceEndType.MAX_OCCURRENCES
            and payload.max_occurrences
            and idx > payload.max_occurrences
        ):
            break
        try:
            utc_dt, local_iso = resolve_local_datetime_to_utc(
                cur_date, payload.publication_time, iana_timezone, allow_past=True
            )
        except ScheduleTimeError as exc:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
        items.append(
            RecurringPreviewItem(
                occurrence_index=idx,
                local_date=cur_date,
                local_iso=local_iso,
                utc_at=utc_dt,
                organization_timezone=iana_tz,
            )
        )
        cur_date = compute_next_occurrence_local_date(
            frequency=payload.frequency.value,
            interval_value=payload.interval_value,
            start_date=payload.start_date,
            current_date=cur_date,
            weekdays=payload.weekdays,
            monthly_day=payload.monthly_day,
        )
    return items


async def create_recurring_rule(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    membership: Membership,
    effective_permissions: set[str],
    payload: RecurringRuleCreateRequest,
) -> RecurringRuleResponse:
    org, post, revision, resolved_targets, _ = await _validate_and_resolve_publishing_inputs(
        db,
        organization_id=organization_id,
        post_id=payload.post_id,
        actor_user_id=actor_user_id,
        membership=membership,
        effective_permissions=effective_permissions,
        requested_account_ids=payload.social_account_ids,
    )
    iana_tz = org.timezone or "UTC"
    try:
        first_utc, _ = resolve_local_datetime_to_utc(
            payload.start_date, payload.publication_time, iana_tz, allow_past=False
        )
    except ScheduleTimeError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    rule = RecurringPostRule(
        organization_id=organization_id,
        post_id=post.id,
        content_revision_id=revision.id,
        frequency=payload.frequency,
        interval_value=payload.interval_value,
        weekdays=payload.weekdays,
        monthly_day=payload.monthly_day,
        start_date=payload.start_date,
        publication_time=payload.publication_time,
        organization_timezone=iana_tz,
        end_type=payload.end_type,
        end_date=payload.end_date,
        max_occurrences=payload.max_occurrences,
        status=RecurrenceStatus.ACTIVE,
        next_occurrence_at=first_utc,
        target_account_ids=[str(acc.id) for acc, _, _, _ in resolved_targets],
        created_by=actor_user_id,
    )
    db.add(rule)
    await db.flush()
    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action=OrganizationAuditEventType.RECURRENCE_CREATED,
        resource_type="recurring_post_rule",
        resource_id=str(rule.id),
        metadata={"frequency": rule.frequency.value, "timezone": iana_tz},
    )
    await db.commit()
    await db.refresh(rule)
    return RecurringRuleResponse(
        id=rule.id,
        organization_id=rule.organization_id,
        post_id=rule.post_id,
        post_title=post.title,
        content_revision_id=rule.content_revision_id,
        frequency=rule.frequency,
        interval_value=rule.interval_value,
        weekdays=rule.weekdays or [],
        monthly_day=rule.monthly_day,
        start_date=rule.start_date,
        publication_time=rule.publication_time,
        organization_timezone=rule.organization_timezone,
        end_type=rule.end_type,
        end_date=rule.end_date,
        max_occurrences=rule.max_occurrences,
        occurrences_generated=rule.occurrences_generated,
        status=rule.status,
        next_occurrence_at=rule.next_occurrence_at,
        target_account_ids=rule.target_account_ids or [],
        created_at=rule.created_at,
        updated_at=rule.updated_at,
    )


async def get_publishing_health(
    db: AsyncSession, *, organization_id: uuid.UUID
) -> PublishingHealthResponse:
    outbox_pending = (
        await db.execute(
            select(func.count(PublishingOutbox.id)).where(
                PublishingOutbox.organization_id == organization_id,
                PublishingOutbox.status == OutboxStatus.PENDING,
            )
        )
    ).scalar_one()
    outbox_failed = (
        await db.execute(
            select(func.count(PublishingOutbox.id)).where(
                PublishingOutbox.organization_id == organization_id,
                PublishingOutbox.status == OutboxStatus.FAILED,
            )
        )
    ).scalar_one()
    target_rows = (
        await db.execute(
            select(PublishingTarget.status, func.count(PublishingTarget.id))
            .where(PublishingTarget.organization_id == organization_id)
            .group_by(PublishingTarget.status)
        )
    ).all()
    tmap = {st: cnt for st, cnt in target_rows}
    return PublishingHealthResponse(
        status="healthy" if outbox_failed == 0 else "degraded",
        outbox_pending=outbox_pending,
        outbox_failed=outbox_failed,
        queued_targets=tmap.get(PublishingTargetStatus.QUEUED, 0),
        publishing_targets=tmap.get(PublishingTargetStatus.PUBLISHING, 0),
        retry_scheduled_targets=tmap.get(PublishingTargetStatus.RETRY_SCHEDULED, 0),
        verification_required_targets=tmap.get(PublishingTargetStatus.VERIFICATION_REQUIRED, 0),
    )
