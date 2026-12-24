from datetime import datetime
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.audit.service import OrganizationAuditEventType, log_organization_event
from app.modules.auth.dependencies import get_current_user
from app.modules.calendar.schemas import (
    CalendarEventsResponse,
    CalendarSummaryResponse,
    ConflictAckRequest,
    ConflictCheckRequest,
    ConflictCheckResponse,
    UnscheduledDraftsResponse,
)
from app.modules.calendar.service import (
    check_scheduling_conflicts,
    duplicate_job_post_as_draft,
    get_calendar_events,
    get_calendar_summary,
    get_unscheduled_drafts,
)
from app.modules.organizations.dependencies import OrgContext
from app.modules.permissions.dependencies import require_organization_permission
from app.modules.permissions.service import get_effective_permissions
from app.modules.posts.schemas import PostResponse
from app.modules.social_accounts.models import SocialPlatform
from app.modules.users.models import User

calendar_router = APIRouter(
    prefix="/organizations/{organization_id}/calendar",
    tags=["Content Calendar"],
)


@calendar_router.get("/events", response_model=CalendarEventsResponse)
async def list_calendar_events_endpoint(
    organization_id: uuid.UUID,
    start: datetime = Query(...),
    end: datetime = Query(...),
    platforms: list[SocialPlatform] | None = Query(default=None),
    social_account_ids: list[uuid.UUID] | None = Query(default=None),
    statuses: list[str] | None = Query(default=None),
    author_ids: list[uuid.UUID] | None = Query(default=None),
    recurring_only: bool = Query(default=False),
    search: str | None = Query(default=None),
    campaign_id: uuid.UUID | None = Query(default=None),
    ctx: OrgContext = Depends(require_organization_permission("posts.view")),
    db: AsyncSession = Depends(get_db),
):
    perms = await get_effective_permissions(db, ctx.membership)
    return await get_calendar_events(
        db,
        organization_id=organization_id,
        membership=ctx.membership,
        effective_permissions=perms,
        start=start,
        end=end,
        platforms=platforms,
        social_account_ids=social_account_ids,
        statuses=statuses,
        author_ids=author_ids,
        recurring_only=recurring_only,
        search=search,
        campaign_id=campaign_id,
    )


@calendar_router.get("/summary", response_model=CalendarSummaryResponse)
async def calendar_summary_endpoint(
    organization_id: uuid.UUID,
    start: datetime = Query(...),
    end: datetime = Query(...),
    platforms: list[SocialPlatform] | None = Query(default=None),
    social_account_ids: list[uuid.UUID] | None = Query(default=None),
    statuses: list[str] | None = Query(default=None),
    author_ids: list[uuid.UUID] | None = Query(default=None),
    recurring_only: bool = Query(default=False),
    search: str | None = Query(default=None),
    campaign_id: uuid.UUID | None = Query(default=None),
    ctx: OrgContext = Depends(require_organization_permission("posts.view")),
    db: AsyncSession = Depends(get_db),
):
    perms = await get_effective_permissions(db, ctx.membership)
    return await get_calendar_summary(
        db,
        organization_id=organization_id,
        membership=ctx.membership,
        effective_permissions=perms,
        start=start,
        end=end,
        platforms=platforms,
        social_account_ids=social_account_ids,
        statuses=statuses,
        author_ids=author_ids,
        recurring_only=recurring_only,
        search=search,
        campaign_id=campaign_id,
    )


@calendar_router.get("/unscheduled", response_model=UnscheduledDraftsResponse)
async def list_unscheduled_drafts_endpoint(
    organization_id: uuid.UUID,
    search: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    ctx: OrgContext = Depends(require_organization_permission("posts.view")),
    db: AsyncSession = Depends(get_db),
):
    return await get_unscheduled_drafts(
        db,
        organization_id=organization_id,
        membership=ctx.membership,
        search=search,
        page=page,
        page_size=page_size,
    )


@calendar_router.post("/check-conflicts", response_model=ConflictCheckResponse)
async def check_conflicts_endpoint(
    organization_id: uuid.UUID,
    payload: ConflictCheckRequest,
    ctx: OrgContext = Depends(require_organization_permission("posts.view")),
    db: AsyncSession = Depends(get_db),
):
    return await check_scheduling_conflicts(
        db,
        organization_id=organization_id,
        membership=ctx.membership,
        payload=payload,
    )


@calendar_router.post(
    "/events/{job_id}/duplicate",
    response_model=PostResponse,
    status_code=status.HTTP_201_CREATED,
)
async def duplicate_calendar_post_endpoint(
    organization_id: uuid.UUID,
    job_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("posts.create")),
    db: AsyncSession = Depends(get_db),
):
    perms = await get_effective_permissions(db, ctx.membership)
    return await duplicate_job_post_as_draft(
        db,
        organization_id=organization_id,
        job_id=job_id,
        actor_user_id=current_user.id,
        membership=ctx.membership,
        effective_permissions=perms,
    )


@calendar_router.post("/audit-conflict-ack", status_code=status.HTTP_204_NO_CONTENT)
async def acknowledge_conflict_endpoint(
    organization_id: uuid.UUID,
    payload: ConflictAckRequest,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("posts.schedule")),
    db: AsyncSession = Depends(get_db),
):
    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=current_user.id,
        action=OrganizationAuditEventType.CALENDAR_CONFLICT_ACKNOWLEDGED,
        resource_type="publishing_job" if payload.job_id else "post",
        resource_id=str(payload.job_id or payload.post_id or organization_id),
        metadata={
            "requested_utc": payload.requested_utc.isoformat(),
            "overlapping_count": payload.overlapping_count,
        },
    )
    await db.commit()
