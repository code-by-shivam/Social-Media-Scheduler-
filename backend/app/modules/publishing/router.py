from datetime import datetime
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.audit.service import OrganizationAuditEventType, log_organization_event
from app.modules.auth.dependencies import get_current_user
from app.modules.organizations.dependencies import OrgContext
from app.modules.organizations.models import Organization
from app.modules.permissions.dependencies import require_organization_permission
from app.modules.permissions.service import get_effective_permissions
from app.modules.posts.models import Post
from app.modules.publishing.models import (
    OccurrenceStatus,
    PublishingAttempt,
    PublishingJob,
    PublishingJobStatus,
    PublishingOccurrence,
    PublishingTarget,
    RecurrenceStatus,
    RecurringPostRule,
)
from app.modules.publishing.schemas import (
    PublishingAttemptResponse,
    PublishingHealthResponse,
    PublishingJobListResponse,
    PublishingJobResponse,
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
from app.modules.publishing.service import (
    build_job_response,
    cancel_job,
    create_recurring_rule,
    get_publishing_health,
    list_publishing_jobs,
    preview_recurring_dates,
    publish_now,
    reschedule_job,
    retry_failed_targets,
    schedule_post,
)
from app.modules.publishing.timezone_utils import ScheduleTimeError, resolve_local_datetime_to_utc
from app.modules.social_accounts.models import SocialPlatform
from app.modules.users.models import User
from app.worker.tasks import publish_target_task

publishing_router = APIRouter(
    prefix="/organizations/{organization_id}/publishing",
    tags=["Publishing Engine"],
)


def _celery_dispatch(target_id: str) -> None:
    publish_target_task.delay(target_id)


@publishing_router.post("/publish-now", response_model=PublishingJobResponse, status_code=status.HTTP_202_ACCEPTED)
async def publish_now_endpoint(
    organization_id: uuid.UUID,
    payload: PublishNowRequest,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("posts.publish")),
    db: AsyncSession = Depends(get_db),
):
    perms = await get_effective_permissions(db, ctx.membership)
    return await publish_now(
        db,
        organization_id=organization_id,
        actor_user_id=current_user.id,
        membership=ctx.membership,
        effective_permissions=perms,
        payload=payload,
        immediate_dispatcher=_celery_dispatch,
    )


@publishing_router.post("/schedule", response_model=PublishingJobResponse, status_code=status.HTTP_201_CREATED)
async def schedule_post_endpoint(
    organization_id: uuid.UUID,
    payload: SchedulePostRequest,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("posts.schedule")),
    db: AsyncSession = Depends(get_db),
):
    perms = await get_effective_permissions(db, ctx.membership)
    return await schedule_post(
        db,
        organization_id=organization_id,
        actor_user_id=current_user.id,
        membership=ctx.membership,
        effective_permissions=perms,
        payload=payload,
    )


@publishing_router.get("/jobs", response_model=PublishingJobListResponse)
async def list_jobs_endpoint(
    organization_id: uuid.UUID,
    search: str | None = Query(default=None),
    status_filter: PublishingJobStatus | None = Query(default=None, alias="status"),
    platform: SocialPlatform | None = Query(default=None),
    social_account_id: uuid.UUID | None = Query(default=None),
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    ctx: OrgContext = Depends(require_organization_permission("publishing.history.view")),
    db: AsyncSession = Depends(get_db),
):
    return await list_publishing_jobs(
        db,
        organization_id=organization_id,
        search=search,
        status_filter=status_filter,
        platform_filter=platform,
        social_account_id=social_account_id,
        date_from=date_from,
        date_to=date_to,
        history_only=False,
        page=page,
        page_size=page_size,
    )


@publishing_router.get("/history", response_model=PublishingJobListResponse)
async def list_history_endpoint(
    organization_id: uuid.UUID,
    search: str | None = Query(default=None),
    status_filter: PublishingJobStatus | None = Query(default=None, alias="status"),
    platform: SocialPlatform | None = Query(default=None),
    social_account_id: uuid.UUID | None = Query(default=None),
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    ctx: OrgContext = Depends(require_organization_permission("publishing.history.view")),
    db: AsyncSession = Depends(get_db),
):
    return await list_publishing_jobs(
        db,
        organization_id=organization_id,
        search=search,
        status_filter=status_filter,
        platform_filter=platform,
        social_account_id=social_account_id,
        date_from=date_from,
        date_to=date_to,
        history_only=True,
        page=page,
        page_size=page_size,
    )


@publishing_router.get("/jobs/{job_id}", response_model=PublishingJobResponse)
async def get_job_details_endpoint(
    organization_id: uuid.UUID,
    job_id: uuid.UUID,
    ctx: OrgContext = Depends(require_organization_permission("publishing.history.view")),
    db: AsyncSession = Depends(get_db),
):
    job = (
        await db.execute(
            select(PublishingJob).where(
                PublishingJob.id == job_id, PublishingJob.organization_id == organization_id
            )
        )
    ).scalar_one_or_none()
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Publishing job not found.")
    return await build_job_response(db, job, include_attempts=True)


@publishing_router.get("/jobs/{job_id}/targets", response_model=list[PublishingTargetResponse])
async def get_job_targets_endpoint(
    organization_id: uuid.UUID,
    job_id: uuid.UUID,
    ctx: OrgContext = Depends(require_organization_permission("publishing.history.view")),
    db: AsyncSession = Depends(get_db),
):
    job = (
        await db.execute(
            select(PublishingJob).where(
                PublishingJob.id == job_id, PublishingJob.organization_id == organization_id
            )
        )
    ).scalar_one_or_none()
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Publishing job not found.")
    return (await build_job_response(db, job, include_attempts=True)).targets


@publishing_router.post("/jobs/{job_id}/reschedule", response_model=PublishingJobResponse)
async def reschedule_job_endpoint(
    organization_id: uuid.UUID,
    job_id: uuid.UUID,
    payload: ReschedulePostRequest,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("posts.reschedule")),
    db: AsyncSession = Depends(get_db),
):
    return await reschedule_job(
        db,
        organization_id=organization_id,
        job_id=job_id,
        actor_user_id=current_user.id,
        payload=payload,
    )


@publishing_router.post("/jobs/{job_id}/cancel", response_model=PublishingJobResponse)
async def cancel_job_endpoint(
    organization_id: uuid.UUID,
    job_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("posts.cancel")),
    db: AsyncSession = Depends(get_db),
):
    return await cancel_job(
        db,
        organization_id=organization_id,
        job_id=job_id,
        actor_user_id=current_user.id,
    )


@publishing_router.post("/jobs/{job_id}/retry", response_model=PublishingJobResponse)
async def retry_job_targets_endpoint(
    organization_id: uuid.UUID,
    job_id: uuid.UUID,
    payload: RetryTargetsRequest,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("posts.retry")),
    db: AsyncSession = Depends(get_db),
):
    return await retry_failed_targets(
        db,
        organization_id=organization_id,
        job_id=job_id,
        actor_user_id=current_user.id,
        membership=ctx.membership,
        payload=payload,
        immediate_dispatcher=_celery_dispatch,
    )


@publishing_router.get("/targets/{target_id}/attempts", response_model=list[PublishingAttemptResponse])
async def get_target_attempts_endpoint(
    organization_id: uuid.UUID,
    target_id: uuid.UUID,
    ctx: OrgContext = Depends(require_organization_permission("publishing.history.view")),
    db: AsyncSession = Depends(get_db),
):
    target = (
        await db.execute(
            select(PublishingTarget).where(
                PublishingTarget.id == target_id,
                PublishingTarget.organization_id == organization_id,
            )
        )
    ).scalar_one_or_none()
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Publishing target not found.")
    attempts = (
        await db.execute(
            select(PublishingAttempt)
            .where(PublishingAttempt.publishing_target_id == target.id)
            .order_by(PublishingAttempt.attempt_number.asc())
        )
    ).scalars().all()
    return [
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
        for a in attempts
    ]


@publishing_router.post("/recurrences/preview", response_model=list[RecurringPreviewItem])
async def preview_recurrence_endpoint(
    organization_id: uuid.UUID,
    payload: RecurringPreviewRequest,
    ctx: OrgContext = Depends(require_organization_permission("posts.recurring")),
    db: AsyncSession = Depends(get_db),
):
    org = await db.get(Organization, organization_id)
    iana_tz = (org.timezone if org else None) or "UTC"
    return preview_recurring_dates(payload, iana_tz)


@publishing_router.post("/recurrences", response_model=RecurringRuleResponse, status_code=status.HTTP_201_CREATED)
async def create_recurrence_endpoint(
    organization_id: uuid.UUID,
    payload: RecurringRuleCreateRequest,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("posts.recurring")),
    db: AsyncSession = Depends(get_db),
):
    perms = await get_effective_permissions(db, ctx.membership)
    return await create_recurring_rule(
        db,
        organization_id=organization_id,
        actor_user_id=current_user.id,
        membership=ctx.membership,
        effective_permissions=perms,
        payload=payload,
    )


@publishing_router.get("/recurrences", response_model=list[RecurringRuleResponse])
async def list_recurrences_endpoint(
    organization_id: uuid.UUID,
    ctx: OrgContext = Depends(require_organization_permission("publishing.history.view")),
    db: AsyncSession = Depends(get_db),
):
    rules = (
        await db.execute(
            select(RecurringPostRule)
            .where(RecurringPostRule.organization_id == organization_id)
            .order_by(RecurringPostRule.created_at.desc())
        )
    ).scalars().all()
    post_ids = list({r.post_id for r in rules})
    posts = (
        (await db.execute(select(Post).where(Post.id.in_(post_ids)))).scalars().all()
        if post_ids
        else []
    )
    pmap = {p.id: p.title for p in posts}
    return [
        RecurringRuleResponse(
            id=r.id,
            organization_id=r.organization_id,
            post_id=r.post_id,
            post_title=pmap.get(r.post_id),
            content_revision_id=r.content_revision_id,
            frequency=r.frequency,
            interval_value=r.interval_value,
            weekdays=r.weekdays or [],
            monthly_day=r.monthly_day,
            start_date=r.start_date,
            publication_time=r.publication_time,
            organization_timezone=r.organization_timezone,
            end_type=r.end_type,
            end_date=r.end_date,
            max_occurrences=r.max_occurrences,
            occurrences_generated=r.occurrences_generated,
            status=r.status,
            next_occurrence_at=r.next_occurrence_at,
            target_account_ids=r.target_account_ids or [],
            created_at=r.created_at,
            updated_at=r.updated_at,
        )
        for r in rules
    ]


@publishing_router.put("/recurrences/{rule_id}", response_model=RecurringRuleResponse)
async def update_recurrence_endpoint(
    organization_id: uuid.UUID,
    rule_id: uuid.UUID,
    payload: RecurringRuleUpdateRequest,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("posts.recurring")),
    db: AsyncSession = Depends(get_db),
):
    rule = (
        await db.execute(
            select(RecurringPostRule).where(
                RecurringPostRule.id == rule_id,
                RecurringPostRule.organization_id == organization_id,
            )
        )
    ).scalar_one_or_none()
    if rule is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recurring rule not found.")
    if rule.status == RecurrenceStatus.CANCELLED:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cannot edit a cancelled rule.")

    org = await db.get(Organization, organization_id)
    iana_tz = (org.timezone if org else None) or rule.organization_timezone
    try:
        next_utc, _ = resolve_local_datetime_to_utc(
            payload.start_date, payload.publication_time, iana_tz, allow_past=True
        )
    except ScheduleTimeError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    rule.frequency = payload.frequency
    rule.interval_value = payload.interval_value
    rule.weekdays = payload.weekdays
    rule.monthly_day = payload.monthly_day
    rule.start_date = payload.start_date
    rule.publication_time = payload.publication_time
    rule.organization_timezone = iana_tz
    rule.end_type = payload.end_type
    rule.end_date = payload.end_date
    rule.max_occurrences = payload.max_occurrences
    if payload.social_account_ids is not None:
        rule.target_account_ids = [str(aid) for aid in payload.social_account_ids]
    rule.next_occurrence_at = next_utc
    rule.updated_by = current_user.id

    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=current_user.id,
        action=OrganizationAuditEventType.RECURRENCE_UPDATED,
        resource_type="recurring_post_rule",
        resource_id=str(rule.id),
    )
    await db.commit()
    await db.refresh(rule)
    post = await db.get(Post, rule.post_id)
    return RecurringRuleResponse(
        id=rule.id,
        organization_id=rule.organization_id,
        post_id=rule.post_id,
        post_title=post.title if post else None,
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


@publishing_router.post("/recurrences/{rule_id}/pause", response_model=RecurringRuleResponse)
async def pause_recurrence_endpoint(
    organization_id: uuid.UUID,
    rule_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("posts.recurring")),
    db: AsyncSession = Depends(get_db),
):
    rule = (
        await db.execute(
            select(RecurringPostRule).where(
                RecurringPostRule.id == rule_id,
                RecurringPostRule.organization_id == organization_id,
            )
        )
    ).scalar_one_or_none()
    if rule is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recurring rule not found.")
    rule.status = RecurrenceStatus.PAUSED
    rule.updated_by = current_user.id
    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=current_user.id,
        action=OrganizationAuditEventType.RECURRENCE_PAUSED,
        resource_type="recurring_post_rule",
        resource_id=str(rule.id),
    )
    await db.commit()
    await db.refresh(rule)
    post = await db.get(Post, rule.post_id)
    return RecurringRuleResponse(
        id=rule.id,
        organization_id=rule.organization_id,
        post_id=rule.post_id,
        post_title=post.title if post else None,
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


@publishing_router.post("/recurrences/{rule_id}/resume", response_model=RecurringRuleResponse)
async def resume_recurrence_endpoint(
    organization_id: uuid.UUID,
    rule_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("posts.recurring")),
    db: AsyncSession = Depends(get_db),
):
    rule = (
        await db.execute(
            select(RecurringPostRule).where(
                RecurringPostRule.id == rule_id,
                RecurringPostRule.organization_id == organization_id,
            )
        )
    ).scalar_one_or_none()
    if rule is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recurring rule not found.")
    if rule.status == RecurrenceStatus.CANCELLED:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cancelled rules cannot be resumed.")
    rule.status = RecurrenceStatus.ACTIVE
    rule.updated_by = current_user.id
    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=current_user.id,
        action=OrganizationAuditEventType.RECURRENCE_RESUMED,
        resource_type="recurring_post_rule",
        resource_id=str(rule.id),
    )
    await db.commit()
    await db.refresh(rule)
    post = await db.get(Post, rule.post_id)
    return RecurringRuleResponse(
        id=rule.id,
        organization_id=rule.organization_id,
        post_id=rule.post_id,
        post_title=post.title if post else None,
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


@publishing_router.post("/recurrences/{rule_id}/cancel", response_model=RecurringRuleResponse)
async def cancel_recurrence_endpoint(
    organization_id: uuid.UUID,
    rule_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("posts.recurring")),
    db: AsyncSession = Depends(get_db),
):
    rule = (
        await db.execute(
            select(RecurringPostRule).where(
                RecurringPostRule.id == rule_id,
                RecurringPostRule.organization_id == organization_id,
            )
        )
    ).scalar_one_or_none()
    if rule is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recurring rule not found.")
    rule.status = RecurrenceStatus.CANCELLED
    rule.next_occurrence_at = None
    rule.updated_by = current_user.id

    pending_occs = (
        await db.execute(
            select(PublishingOccurrence).where(
                PublishingOccurrence.recurring_rule_id == rule.id,
                PublishingOccurrence.status == OccurrenceStatus.PENDING,
            )
        )
    ).scalars().all()
    for occ in pending_occs:
        occ.status = OccurrenceStatus.CANCELLED

    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=current_user.id,
        action=OrganizationAuditEventType.RECURRENCE_CANCELLED,
        resource_type="recurring_post_rule",
        resource_id=str(rule.id),
    )
    await db.commit()
    await db.refresh(rule)
    post = await db.get(Post, rule.post_id)
    return RecurringRuleResponse(
        id=rule.id,
        organization_id=rule.organization_id,
        post_id=rule.post_id,
        post_title=post.title if post else None,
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


@publishing_router.get("/health", response_model=PublishingHealthResponse)
async def publishing_health_endpoint(
    organization_id: uuid.UUID,
    ctx: OrgContext = Depends(require_organization_permission("publishing.history.view")),
    db: AsyncSession = Depends(get_db),
):
    return await get_publishing_health(db, organization_id=organization_id)
