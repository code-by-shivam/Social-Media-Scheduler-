from datetime import UTC, date, datetime
import uuid

from fastapi import HTTPException, status
from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.models import OrganizationAuditEvent
from app.modules.audit.service import OrganizationAuditEventType, log_organization_event
from app.modules.notifications.models import (
    NotificationCategory,
    NotificationSeverity,
    NotificationType,
)
from app.modules.notifications.recipients import resolve_campaign_recipients
from app.modules.notifications.triggers import notify_safely
from app.modules.campaigns.models import (
    Campaign,
    CampaignMember,
    CampaignSocialAccount,
    CampaignStatus,
)
from app.modules.campaigns.schemas import (
    CampaignAccountItem,
    CampaignActivityItem,
    CampaignCreateRequest,
    CampaignListResponse,
    CampaignListSummary,
    CampaignMemberItem,
    CampaignPendingImpactResponse,
    CampaignPostItem,
    CampaignPostsListResponse,
    CampaignPostStats,
    CampaignResponse,
    CampaignResumeRequest,
    CampaignUpdateRequest,
)
from app.modules.organizations.models import Membership, MembershipRole, MembershipStatus, Organization
from app.modules.permissions.service import get_effective_permissions
from app.modules.posts.models import MediaAsset, Post, PostStatus, PostTarget
from app.modules.publishing.events import emit_publishing_event
from app.modules.publishing.models import (
    PostSchedule,
    PostScheduleStatus,
    PublishingJob,
    PublishingJobStatus,
    RecurrenceStatus,
    RecurringPostRule,
)
from app.modules.publishing.timezone_utils import get_zoneinfo
from app.modules.social_accounts.models import SocialAccount
from app.modules.users.models import User


def compute_date_based_status(
    *, start_date: date | None, end_date: date | None, iana_timezone: str, save_as_draft: bool
) -> CampaignStatus:
    if save_as_draft or start_date is None or end_date is None:
        return CampaignStatus.DRAFT
    today_local = datetime.now(get_zoneinfo(iana_timezone)).date()
    if start_date > today_local:
        return CampaignStatus.PLANNED
    if end_date < today_local:
        return CampaignStatus.COMPLETED
    return CampaignStatus.ACTIVE


async def _ensure_campaign_access(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    campaign_id: uuid.UUID,
    membership: Membership,
) -> Campaign:
    campaign = (
        await db.execute(
            select(Campaign).where(
                Campaign.id == campaign_id,
                Campaign.organization_id == organization_id,
            )
        )
    ).scalar_one_or_none()
    if campaign is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found.")

    if membership.role == MembershipRole.MEMBER:
        assigned = (
            await db.execute(
                select(CampaignMember.id).where(
                    CampaignMember.campaign_id == campaign.id,
                    CampaignMember.membership_id == membership.id,
                )
            )
        ).scalar_one_or_none()
        if assigned is None and campaign.created_by != membership.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not assigned to this campaign.",
            )
    return campaign


async def _build_campaign_response(db: AsyncSession, campaign: Campaign) -> CampaignResponse:
    cover_url: str | None = None
    if campaign.cover_media_asset_id:
        asset = await db.get(MediaAsset, campaign.cover_media_asset_id)
        if asset:
            cover_url = asset.secure_url

    # Members
    cm_rows = (
        await db.execute(
            select(CampaignMember, Membership, User)
            .join(Membership, CampaignMember.membership_id == Membership.id)
            .join(User, Membership.user_id == User.id)
            .where(CampaignMember.campaign_id == campaign.id)
            .order_by(CampaignMember.assigned_at.asc())
        )
    ).all()
    member_items: list[CampaignMemberItem] = []
    for cm, mem, usr in cm_rows:
        perms = sorted(await get_effective_permissions(db, mem))
        member_items.append(
            CampaignMemberItem(
                id=cm.id,
                membership_id=mem.id,
                user_id=usr.id,
                full_name=usr.full_name,
                email=usr.email,
                role=mem.role,
                member_type=mem.member_type,
                permissions=perms,
                assigned_at=cm.assigned_at,
            )
        )

    # Target accounts
    ca_rows = (
        await db.execute(
            select(CampaignSocialAccount, SocialAccount)
            .join(SocialAccount, CampaignSocialAccount.social_account_id == SocialAccount.id)
            .where(CampaignSocialAccount.campaign_id == campaign.id)
            .order_by(CampaignSocialAccount.assigned_at.asc())
        )
    ).all()
    account_items = [
        CampaignAccountItem(
            id=ca.id,
            social_account_id=acc.id,
            platform=acc.platform,
            account_name=acc.account_name,
            username=acc.username,
            profile_image_url=acc.profile_image_url,
            status=acc.status,
        )
        for ca, acc in ca_rows
    ]

    # Real DB post stats
    status_rows = (
        await db.execute(
            select(Post.status, func.count(Post.id))
            .where(Post.campaign_id == campaign.id)
            .group_by(Post.status)
        )
    ).all()
    counts = {st: cnt for st, cnt in status_rows}
    total_posts = sum(counts.values())
    draft_posts = (
        counts.get(PostStatus.DRAFT, 0)
        + counts.get(PostStatus.PENDING_APPROVAL, 0)
        + counts.get(PostStatus.APPROVED, 0)
        + counts.get(PostStatus.REJECTED, 0)
    )
    scheduled_posts = counts.get(PostStatus.SCHEDULED, 0) + counts.get(PostStatus.PUBLISHING, 0)
    published_posts = counts.get(PostStatus.PUBLISHED, 0) + counts.get(
        PostStatus.PARTIALLY_PUBLISHED, 0
    )
    failed_posts = counts.get(PostStatus.FAILED, 0)
    completion = int(round((published_posts / total_posts) * 100)) if total_posts > 0 else 0

    return CampaignResponse(
        id=campaign.id,
        organization_id=campaign.organization_id,
        name=campaign.name,
        description=campaign.description,
        objective=campaign.objective,
        custom_objective=campaign.custom_objective,
        cover_media_asset_id=campaign.cover_media_asset_id,
        cover_image_url=cover_url,
        start_date=campaign.start_date,
        end_date=campaign.end_date,
        timezone=campaign.timezone,
        status=campaign.status,
        version=campaign.version,
        created_by=campaign.created_by,
        updated_by=campaign.updated_by,
        created_at=campaign.created_at,
        updated_at=campaign.updated_at,
        paused_at=campaign.paused_at,
        completed_at=campaign.completed_at,
        archived_at=campaign.archived_at,
        members=member_items,
        social_accounts=account_items,
        stats=CampaignPostStats(
            total_posts=total_posts,
            draft_posts=draft_posts,
            scheduled_posts=scheduled_posts,
            published_posts=published_posts,
            failed_posts=failed_posts,
            completion_percent=completion,
        ),
    )


async def create_campaign(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    payload: CampaignCreateRequest,
) -> CampaignResponse:
    org = await db.get(Organization, organization_id)
    if org is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")

    iana_tz = org.timezone or "UTC"
    status_val = compute_date_based_status(
        start_date=payload.start_date,
        end_date=payload.end_date,
        iana_timezone=iana_tz,
        save_as_draft=payload.save_as_draft,
    )

    if payload.cover_media_asset_id:
        asset = await db.get(MediaAsset, payload.cover_media_asset_id)
        if asset is None or asset.organization_id != organization_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cover media asset does not belong to this organization.",
            )

    campaign = Campaign(
        organization_id=organization_id,
        name=payload.name.strip(),
        description=payload.description,
        objective=payload.objective,
        custom_objective=payload.custom_objective.strip() if payload.custom_objective else None,
        cover_media_asset_id=payload.cover_media_asset_id,
        start_date=payload.start_date,
        end_date=payload.end_date,
        timezone=iana_tz,
        status=status_val,
        created_by=actor_user_id,
        updated_by=actor_user_id,
    )
    db.add(campaign)
    await db.flush()

    if payload.social_account_ids:
        accs = (
            await db.execute(
                select(SocialAccount).where(
                    SocialAccount.organization_id == organization_id,
                    SocialAccount.id.in_(payload.social_account_ids),
                )
            )
        ).scalars().all()
        if len(accs) != len(set(payload.social_account_ids)):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="One or more target social accounts do not belong to this organization.",
            )
        for acc in accs:
            db.add(
                CampaignSocialAccount(
                    organization_id=organization_id,
                    campaign_id=campaign.id,
                    social_account_id=acc.id,
                    assigned_by=actor_user_id,
                )
            )

    if payload.member_membership_ids:
        mems = (
            await db.execute(
                select(Membership).where(
                    Membership.organization_id == organization_id,
                    Membership.id.in_(payload.member_membership_ids),
                    Membership.status == MembershipStatus.ACTIVE,
                )
            )
        ).scalars().all()
        if len(mems) != len(set(payload.member_membership_ids)):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="One or more selected members are invalid or inactive.",
            )
        for m in mems:
            db.add(
                CampaignMember(
                    organization_id=organization_id,
                    campaign_id=campaign.id,
                    membership_id=m.id,
                    assigned_by=actor_user_id,
                )
            )

    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action=OrganizationAuditEventType.CAMPAIGN_CREATED,
        resource_type="campaign",
        resource_id=str(campaign.id),
        metadata={"name": campaign.name, "status": campaign.status.value},
    )
    await db.commit()
    await db.refresh(campaign)
    await emit_publishing_event(
        organization_id=organization_id,
        event_type="campaign.created",
        job_id=campaign.id,
        payload={"campaign_id": str(campaign.id), "status": campaign.status.value},
    )
    return await _build_campaign_response(db, campaign)


async def list_campaigns(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    membership: Membership,
    search: str | None = None,
    status_filter: CampaignStatus | None = None,
    objective_filter: str | None = None,
    member_id: uuid.UUID | None = None,
    start_from: date | None = None,
    end_to: date | None = None,
    sort_by: str = "created_at",
    page: int = 1,
    page_size: int = 20,
) -> CampaignListResponse:
    base_stmt = select(Campaign).where(Campaign.organization_id == organization_id)

    if membership.role == MembershipRole.MEMBER:
        assigned_camp_ids = select(CampaignMember.campaign_id).where(
            CampaignMember.organization_id == organization_id,
            CampaignMember.membership_id == membership.id,
        )
        base_stmt = base_stmt.where(
            or_(Campaign.id.in_(assigned_camp_ids), Campaign.created_by == membership.user_id)
        )

    # Summary counts
    summary_rows = (
        await db.execute(
            select(Campaign.status, func.count(Campaign.id))
            .where(Campaign.id.in_(select(base_stmt.subquery().c.id)))
            .group_by(Campaign.status)
        )
    ).all()
    scounts = {st: cnt for st, cnt in summary_rows}
    summary = CampaignListSummary(
        total=sum(scounts.values()),
        active=scounts.get(CampaignStatus.ACTIVE, 0),
        planned=scounts.get(CampaignStatus.PLANNED, 0),
        completed=scounts.get(CampaignStatus.COMPLETED, 0),
    )

    stmt = base_stmt
    if status_filter is not None:
        stmt = stmt.where(Campaign.status == status_filter)
    if objective_filter:
        stmt = stmt.where(Campaign.objective == objective_filter)
    if member_id is not None:
        mem_camp_ids = select(CampaignMember.campaign_id).where(
            CampaignMember.organization_id == organization_id,
            CampaignMember.membership_id == member_id,
        )
        stmt = stmt.where(Campaign.id.in_(mem_camp_ids))
    if start_from is not None:
        stmt = stmt.where(Campaign.end_date >= start_from)
    if end_to is not None:
        stmt = stmt.where(Campaign.start_date <= end_to)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(or_(Campaign.name.ilike(pattern), Campaign.description.ilike(pattern)))

    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()

    order_col = {
        "name": Campaign.name.asc(),
        "start_date": Campaign.start_date.asc().nullslast(),
        "updated_at": Campaign.updated_at.desc(),
    }.get(sort_by, Campaign.created_at.desc())

    rows = (
        await db.execute(
            stmt.order_by(order_col).offset((page - 1) * page_size).limit(page_size)
        )
    ).scalars().all()
    items = [await _build_campaign_response(db, c) for c in rows]
    return CampaignListResponse(
        items=items, total=total, page=page, page_size=page_size, summary=summary
    )


async def update_campaign(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    campaign_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    membership: Membership,
    payload: CampaignUpdateRequest,
) -> CampaignResponse:
    campaign = await _ensure_campaign_access(
        db, organization_id=organization_id, campaign_id=campaign_id, membership=membership
    )
    if campaign.status == CampaignStatus.ARCHIVED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Archived campaigns are read-only and cannot be modified.",
        )
    if payload.expected_version is not None and payload.expected_version != campaign.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Campaign was modified by another user. Refresh and try again.",
        )

    org = await db.get(Organization, organization_id)
    iana_tz = (org.timezone if org else None) or campaign.timezone
    campaign.name = payload.name.strip()
    campaign.description = payload.description
    campaign.objective = payload.objective
    campaign.custom_objective = payload.custom_objective.strip() if payload.custom_objective else None
    campaign.cover_media_asset_id = payload.cover_media_asset_id
    campaign.start_date = payload.start_date
    campaign.end_date = payload.end_date
    campaign.timezone = iana_tz
    campaign.updated_by = actor_user_id
    campaign.version += 1

    if campaign.status != CampaignStatus.PAUSED:
        campaign.status = compute_date_based_status(
            start_date=payload.start_date,
            end_date=payload.end_date,
            iana_timezone=iana_tz,
            save_as_draft=payload.save_as_draft,
        )

    await db.execute(
        delete(CampaignSocialAccount).where(CampaignSocialAccount.campaign_id == campaign.id)
    )
    if payload.social_account_ids:
        accs = (
            await db.execute(
                select(SocialAccount).where(
                    SocialAccount.organization_id == organization_id,
                    SocialAccount.id.in_(payload.social_account_ids),
                )
            )
        ).scalars().all()
        for acc in accs:
            db.add(
                CampaignSocialAccount(
                    organization_id=organization_id,
                    campaign_id=campaign.id,
                    social_account_id=acc.id,
                    assigned_by=actor_user_id,
                )
            )

    await db.execute(delete(CampaignMember).where(CampaignMember.campaign_id == campaign.id))
    if payload.member_membership_ids:
        mems = (
            await db.execute(
                select(Membership).where(
                    Membership.organization_id == organization_id,
                    Membership.id.in_(payload.member_membership_ids),
                    Membership.status == MembershipStatus.ACTIVE,
                )
            )
        ).scalars().all()
        for m in mems:
            db.add(
                CampaignMember(
                    organization_id=organization_id,
                    campaign_id=campaign.id,
                    membership_id=m.id,
                    assigned_by=actor_user_id,
                )
            )

    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action=OrganizationAuditEventType.CAMPAIGN_UPDATED,
        resource_type="campaign",
        resource_id=str(campaign.id),
        metadata={"name": campaign.name, "version": campaign.version},
    )
    await db.commit()
    await db.refresh(campaign)
    await emit_publishing_event(
        organization_id=organization_id,
        event_type="campaign.updated",
        job_id=campaign.id,
        payload={"campaign_id": str(campaign.id), "status": campaign.status.value},
    )
    return await _build_campaign_response(db, campaign)


async def get_campaign_pending_impact(
    db: AsyncSession, *, organization_id: uuid.UUID, campaign_id: uuid.UUID
) -> CampaignPendingImpactResponse:
    now = datetime.now(UTC)
    post_ids_subq = select(Post.id).where(
        Post.organization_id == organization_id, Post.campaign_id == campaign_id
    )
    jobs = (
        await db.execute(
            select(PublishingJob).where(
                PublishingJob.organization_id == organization_id,
                PublishingJob.post_id.in_(post_ids_subq),
            )
        )
    ).scalars().all()

    pending_statuses = {
        PublishingJobStatus.SCHEDULED,
        PublishingJobStatus.QUEUED,
        PublishingJobStatus.RETRY_SCHEDULED,
    }
    held_or_pending = sum(1 for j in jobs if j.status in pending_statuses)
    in_flight = sum(1 for j in jobs if j.status == PublishingJobStatus.PUBLISHING)
    published = sum(
        1
        for j in jobs
        if j.status in (PublishingJobStatus.PUBLISHED, PublishingJobStatus.PARTIALLY_PUBLISHED)
    )
    upcoming_held = sum(
        1
        for j in jobs
        if j.is_held_by_campaign
        and j.status in pending_statuses
        and (j.scheduled_for is None or j.scheduled_for > now)
    )
    missed_held = sum(
        1
        for j in jobs
        if j.is_held_by_campaign
        and j.status in pending_statuses
        and j.scheduled_for is not None
        and j.scheduled_for <= now
    )
    active_recs = (
        await db.execute(
            select(func.count(RecurringPostRule.id)).where(
                RecurringPostRule.organization_id == organization_id,
                RecurringPostRule.post_id.in_(post_ids_subq),
                RecurringPostRule.status == RecurrenceStatus.ACTIVE,
            )
        )
    ).scalar_one()

    return CampaignPendingImpactResponse(
        campaign_id=campaign_id,
        held_or_pending_jobs=held_or_pending,
        in_flight_jobs=in_flight,
        published_jobs=published,
        upcoming_held_jobs=upcoming_held,
        missed_held_jobs=missed_held,
        active_recurrences=active_recs,
    )


async def pause_campaign(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    campaign_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    membership: Membership,
) -> CampaignResponse:
    campaign = await _ensure_campaign_access(
        db, organization_id=organization_id, campaign_id=campaign_id, membership=membership
    )
    if campaign.status in (CampaignStatus.ARCHIVED, CampaignStatus.COMPLETED):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot pause a {campaign.status.value} campaign.",
        )

    now = datetime.now(UTC)
    campaign.status = CampaignStatus.PAUSED
    campaign.paused_at = now
    campaign.updated_by = actor_user_id
    campaign.version += 1

    post_ids_subq = select(Post.id).where(
        Post.organization_id == organization_id, Post.campaign_id == campaign.id
    )
    pending_jobs = (
        await db.execute(
            select(PublishingJob)
            .where(
                PublishingJob.organization_id == organization_id,
                PublishingJob.post_id.in_(post_ids_subq),
                PublishingJob.status.in_(
                    [
                        PublishingJobStatus.SCHEDULED,
                        PublishingJobStatus.QUEUED,
                        PublishingJobStatus.RETRY_SCHEDULED,
                    ]
                ),
            )
            .with_for_update()
        )
    ).scalars().all()
    for job in pending_jobs:
        job.is_held_by_campaign = True

    pending_scheds = (
        await db.execute(
            select(PostSchedule)
            .where(
                PostSchedule.organization_id == organization_id,
                PostSchedule.post_id.in_(post_ids_subq),
                PostSchedule.status == PostScheduleStatus.PENDING,
            )
            .with_for_update()
        )
    ).scalars().all()
    for sched in pending_scheds:
        sched.is_held_by_campaign = True

    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action=OrganizationAuditEventType.CAMPAIGN_PAUSED,
        resource_type="campaign",
        resource_id=str(campaign.id),
        metadata={"held_jobs": len(pending_jobs)},
    )
    await db.commit()
    await db.refresh(campaign)
    recipients = await resolve_campaign_recipients(db, organization_id, campaign.id)
    await notify_safely(
        db,
        organization_id=organization_id,
        recipient_user_ids=recipients,
        actor_user_id=actor_user_id,
        event_id=f"campaign:paused:{campaign.id}:{campaign.version}",
        notification_type=NotificationType.CAMPAIGN_PAUSED,
        category=NotificationCategory.CAMPAIGNS,
        severity=NotificationSeverity.WARNING,
        title="Campaign paused",
        message=f"Campaign '{campaign.name}' has been paused.",
        resource_type="campaign",
        resource_id=str(campaign.id),
        action_type="VIEW_CAMPAIGN",
        commit_and_broadcast=True,
    )
    await emit_publishing_event(
        organization_id=organization_id,
        event_type="campaign.paused",
        job_id=campaign.id,
        payload={"campaign_id": str(campaign.id)},
    )
    return await _build_campaign_response(db, campaign)


async def resume_campaign(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    campaign_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    membership: Membership,
    payload: CampaignResumeRequest,
) -> CampaignResponse:
    campaign = await _ensure_campaign_access(
        db, organization_id=organization_id, campaign_id=campaign_id, membership=membership
    )
    if campaign.status != CampaignStatus.PAUSED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only paused campaigns can be resumed.",
        )

    now = datetime.now(UTC)
    post_ids_subq = select(Post.id).where(
        Post.organization_id == organization_id, Post.campaign_id == campaign.id
    )
    held_jobs = (
        await db.execute(
            select(PublishingJob)
            .where(
                PublishingJob.organization_id == organization_id,
                PublishingJob.post_id.in_(post_ids_subq),
                PublishingJob.is_held_by_campaign.is_(True),
            )
            .with_for_update()
        )
    ).scalars().all()

    for job in held_jobs:
        is_missed = job.scheduled_for is not None and job.scheduled_for <= now
        job.is_held_by_campaign = False
        if is_missed:
            job.status = PublishingJobStatus.CANCELLED
            job.cancelled_at = now
            job.cancelled_by = actor_user_id
            sched = (
                await db.execute(
                    select(PostSchedule).where(PostSchedule.publishing_job_id == job.id)
                )
            ).scalar_one_or_none()
            if sched:
                sched.is_held_by_campaign = False
                sched.status = (
                    PostScheduleStatus.CANCELLED
                    if payload.missed_policy == "return_to_draft"
                    else PostScheduleStatus.MISSED_EXPIRED
                )
            if payload.missed_policy == "return_to_draft":
                post = await db.get(Post, job.post_id)
                if post and post.status == PostStatus.SCHEDULED:
                    post.status = PostStatus.DRAFT
        else:
            sched = (
                await db.execute(
                    select(PostSchedule).where(PostSchedule.publishing_job_id == job.id)
                )
            ).scalar_one_or_none()
            if sched:
                sched.is_held_by_campaign = False

    campaign.paused_at = None
    campaign.updated_by = actor_user_id
    campaign.version += 1
    campaign.status = compute_date_based_status(
        start_date=campaign.start_date,
        end_date=campaign.end_date,
        iana_timezone=campaign.timezone,
        save_as_draft=(campaign.start_date is None or campaign.end_date is None),
    )

    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action=OrganizationAuditEventType.CAMPAIGN_RESUMED,
        resource_type="campaign",
        resource_id=str(campaign.id),
        metadata={"missed_policy": payload.missed_policy, "new_status": campaign.status.value},
    )
    await db.commit()
    await db.refresh(campaign)
    recipients = await resolve_campaign_recipients(db, organization_id, campaign.id)
    await notify_safely(
        db,
        organization_id=organization_id,
        recipient_user_ids=recipients,
        actor_user_id=actor_user_id,
        event_id=f"campaign:resumed:{campaign.id}:{campaign.version}",
        notification_type=NotificationType.CAMPAIGN_RESUMED,
        category=NotificationCategory.CAMPAIGNS,
        severity=NotificationSeverity.SUCCESS,
        title="Campaign resumed",
        message=f"Campaign '{campaign.name}' has been resumed.",
        resource_type="campaign",
        resource_id=str(campaign.id),
        action_type="VIEW_CAMPAIGN",
        commit_and_broadcast=True,
    )
    await emit_publishing_event(
        organization_id=organization_id,
        event_type="campaign.resumed",
        job_id=campaign.id,
        payload={"campaign_id": str(campaign.id), "status": campaign.status.value},
    )
    return await _build_campaign_response(db, campaign)


async def archive_campaign(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    campaign_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    membership: Membership,
) -> CampaignResponse:
    campaign = await _ensure_campaign_access(
        db, organization_id=organization_id, campaign_id=campaign_id, membership=membership
    )
    if campaign.status == CampaignStatus.ARCHIVED:
        return await _build_campaign_response(db, campaign)

    impact = await get_campaign_pending_impact(
        db, organization_id=organization_id, campaign_id=campaign.id
    )
    if impact.held_or_pending_jobs > 0 or impact.in_flight_jobs > 0 or impact.active_recurrences > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Cannot archive campaign while pending publications, retries, or active "
                "recurring rules remain. Resolve or cancel them first."
            ),
        )

    campaign.status = CampaignStatus.ARCHIVED
    campaign.archived_at = datetime.now(UTC)
    campaign.updated_by = actor_user_id
    campaign.version += 1

    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action=OrganizationAuditEventType.CAMPAIGN_ARCHIVED,
        resource_type="campaign",
        resource_id=str(campaign.id),
    )
    await db.commit()
    await db.refresh(campaign)
    await emit_publishing_event(
        organization_id=organization_id,
        event_type="campaign.archived",
        job_id=campaign.id,
        payload={"campaign_id": str(campaign.id)},
    )
    return await _build_campaign_response(db, campaign)


async def associate_posts_with_campaign(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    campaign_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    membership: Membership,
    post_ids: list[uuid.UUID],
) -> CampaignResponse:
    campaign = await _ensure_campaign_access(
        db, organization_id=organization_id, campaign_id=campaign_id, membership=membership
    )
    if campaign.status == CampaignStatus.ARCHIVED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot associate posts with an archived campaign.",
        )

    posts = (
        await db.execute(
            select(Post)
            .where(Post.organization_id == organization_id, Post.id.in_(post_ids))
            .with_for_update()
        )
    ).scalars().all()
    if len(posts) != len(set(post_ids)):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="One or more selected posts were not found in this organization.",
        )

    for p in posts:
        if p.campaign_id is not None and p.campaign_id != campaign.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Post '{p.title or p.id}' already belongs to another campaign.",
            )
        p.campaign_id = campaign.id

    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action=OrganizationAuditEventType.CAMPAIGN_POST_ASSOCIATED,
        resource_type="campaign",
        resource_id=str(campaign.id),
        metadata={"post_ids": [str(pid) for pid in post_ids]},
    )
    await db.commit()
    await emit_publishing_event(
        organization_id=organization_id,
        event_type="campaign.updated",
        job_id=campaign.id,
        payload={"campaign_id": str(campaign.id)},
    )
    return await _build_campaign_response(db, campaign)


async def remove_post_from_campaign(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    campaign_id: uuid.UUID,
    post_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    membership: Membership,
) -> CampaignResponse:
    campaign = await _ensure_campaign_access(
        db, organization_id=organization_id, campaign_id=campaign_id, membership=membership
    )
    if campaign.status == CampaignStatus.ARCHIVED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Archived campaigns are read-only.",
        )

    post = (
        await db.execute(
            select(Post)
            .where(
                Post.id == post_id,
                Post.organization_id == organization_id,
                Post.campaign_id == campaign.id,
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    if post is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign post not found.")

    active_job = (
        await db.execute(
            select(PublishingJob.id).where(
                PublishingJob.post_id == post.id,
                PublishingJob.status.in_(
                    [PublishingJobStatus.QUEUED, PublishingJobStatus.PUBLISHING]
                ),
            )
        )
    ).scalar_one_or_none()
    if active_job is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot remove a post while publishing is actively in progress.",
        )

    post.campaign_id = None
    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action=OrganizationAuditEventType.CAMPAIGN_POST_REMOVED,
        resource_type="campaign",
        resource_id=str(campaign.id),
        metadata={"post_id": str(post.id)},
    )
    await db.commit()
    return await _build_campaign_response(db, campaign)


async def list_campaign_posts(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    campaign_id: uuid.UUID,
    membership: Membership,
    search: str | None = None,
    status_filter: PostStatus | None = None,
    page: int = 1,
    page_size: int = 20,
) -> CampaignPostsListResponse:
    await _ensure_campaign_access(
        db, organization_id=organization_id, campaign_id=campaign_id, membership=membership
    )
    stmt = select(Post).where(
        Post.organization_id == organization_id, Post.campaign_id == campaign_id
    )
    if status_filter is not None:
        stmt = stmt.where(Post.status == status_filter)
    if search and search.strip():
        pat = f"%{search.strip()}%"
        stmt = stmt.where(or_(Post.title.ilike(pat), Post.base_content.ilike(pat)))

    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    posts = (
        await db.execute(
            stmt.order_by(Post.updated_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()

    items: list[CampaignPostItem] = []
    for p in posts:
        pts = (await db.execute(select(PostTarget).where(PostTarget.post_id == p.id))).scalars().all()
        acc_ids = [pt.social_account_id for pt in pts]
        accs = (
            (await db.execute(select(SocialAccount).where(SocialAccount.id.in_(acc_ids)))).scalars().all()
            if acc_ids
            else []
        )
        author = await db.get(User, p.created_by) if p.created_by else None
        latest_sched = (
            await db.execute(
                select(PublishingJob.scheduled_for)
                .where(PublishingJob.post_id == p.id, PublishingJob.scheduled_for.is_not(None))
                .order_by(PublishingJob.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        items.append(
            CampaignPostItem(
                id=p.id,
                title=p.title,
                caption_preview=(p.base_content or "")[:140],
                status=p.status,
                approval_status=p.approval_status,
                author_id=p.created_by,
                author_name=author.full_name if author else None,
                platforms=list(dict.fromkeys(a.platform for a in accs)),
                scheduled_for=latest_sched,
                updated_at=p.updated_at,
            )
        )
    return CampaignPostsListResponse(items=items, total=total, page=page, page_size=page_size)


async def list_campaign_activity(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    campaign_id: uuid.UUID,
    membership: Membership,
) -> list[CampaignActivityItem]:
    await _ensure_campaign_access(
        db, organization_id=organization_id, campaign_id=campaign_id, membership=membership
    )
    rows = (
        await db.execute(
            select(OrganizationAuditEvent, User)
            .outerjoin(User, OrganizationAuditEvent.actor_user_id == User.id)
            .where(
                OrganizationAuditEvent.organization_id == organization_id,
                OrganizationAuditEvent.resource_type == "campaign",
                OrganizationAuditEvent.resource_id == str(campaign_id),
            )
            .order_by(OrganizationAuditEvent.created_at.desc())
            .limit(100)
        )
    ).all()
    return [
        CampaignActivityItem(
            id=ev.id,
            action=ev.action,
            actor_name=usr.full_name if usr else ev.actor_name_snapshot,
            resource_type=ev.resource_type,
            resource_id=ev.resource_id,
            outcome=ev.outcome,
            metadata=ev.event_metadata or {},
            created_at=ev.created_at,
        )
        for ev, usr in rows
    ]
