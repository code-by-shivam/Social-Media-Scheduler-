from datetime import date
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.audit.service import OrganizationAuditEventType, log_organization_event
from app.modules.notifications.models import (
    NotificationCategory,
    NotificationSeverity,
    NotificationType,
)
from app.modules.notifications.triggers import notify_safely
from app.modules.auth.dependencies import get_current_user
from app.modules.campaigns.models import (
    Campaign,
    CampaignMember,
    CampaignSocialAccount,
    CampaignStatus,
)
from app.modules.campaigns.schemas import (
    CampaignAccountsUpdateRequest,
    CampaignActivityItem,
    CampaignCreateRequest,
    CampaignListResponse,
    CampaignMemberAssignRequest,
    CampaignPendingImpactResponse,
    CampaignPostsAssociateRequest,
    CampaignPostsListResponse,
    CampaignPostStats,
    CampaignResponse,
    CampaignResumeRequest,
    CampaignUpdateRequest,
)
from app.modules.campaigns.service import (
    _build_campaign_response,
    _ensure_campaign_access,
    archive_campaign,
    associate_posts_with_campaign,
    create_campaign,
    get_campaign_pending_impact,
    list_campaign_activity,
    list_campaign_posts,
    list_campaigns,
    pause_campaign,
    remove_post_from_campaign,
    resume_campaign,
    update_campaign,
)
from app.modules.organizations.dependencies import OrgContext
from app.modules.organizations.models import Membership, MembershipStatus
from app.modules.permissions.dependencies import require_organization_permission
from app.modules.posts.models import PostStatus
from app.modules.publishing.events import emit_publishing_event
from app.modules.social_accounts.models import SocialAccount
from app.modules.users.models import User

campaigns_router = APIRouter(
    prefix="/organizations/{organization_id}/campaigns",
    tags=["Campaign Management"],
)


@campaigns_router.post("", response_model=CampaignResponse, status_code=status.HTTP_201_CREATED)
async def create_campaign_endpoint(
    organization_id: uuid.UUID,
    payload: CampaignCreateRequest,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("campaigns.create")),
    db: AsyncSession = Depends(get_db),
):
    return await create_campaign(
        db, organization_id=organization_id, actor_user_id=current_user.id, payload=payload
    )


@campaigns_router.get("", response_model=CampaignListResponse)
async def list_campaigns_endpoint(
    organization_id: uuid.UUID,
    search: str | None = Query(default=None),
    status_filter: CampaignStatus | None = Query(default=None, alias="status"),
    objective: str | None = Query(default=None),
    member_id: uuid.UUID | None = Query(default=None),
    start_from: date | None = Query(default=None),
    end_to: date | None = Query(default=None),
    sort_by: str = Query(default="created_at"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    ctx: OrgContext = Depends(require_organization_permission("campaigns.view")),
    db: AsyncSession = Depends(get_db),
):
    return await list_campaigns(
        db,
        organization_id=organization_id,
        membership=ctx.membership,
        search=search,
        status_filter=status_filter,
        objective_filter=objective,
        member_id=member_id,
        start_from=start_from,
        end_to=end_to,
        sort_by=sort_by,
        page=page,
        page_size=page_size,
    )


@campaigns_router.get("/{campaign_id}", response_model=CampaignResponse)
async def get_campaign_endpoint(
    organization_id: uuid.UUID,
    campaign_id: uuid.UUID,
    ctx: OrgContext = Depends(require_organization_permission("campaigns.view")),
    db: AsyncSession = Depends(get_db),
):
    campaign = await _ensure_campaign_access(
        db, organization_id=organization_id, campaign_id=campaign_id, membership=ctx.membership
    )
    return await _build_campaign_response(db, campaign)


@campaigns_router.put("/{campaign_id}", response_model=CampaignResponse)
async def update_campaign_endpoint(
    organization_id: uuid.UUID,
    campaign_id: uuid.UUID,
    payload: CampaignUpdateRequest,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("campaigns.edit")),
    db: AsyncSession = Depends(get_db),
):
    return await update_campaign(
        db,
        organization_id=organization_id,
        campaign_id=campaign_id,
        actor_user_id=current_user.id,
        membership=ctx.membership,
        payload=payload,
    )


@campaigns_router.get("/{campaign_id}/stats", response_model=CampaignPostStats)
async def get_campaign_stats_endpoint(
    organization_id: uuid.UUID,
    campaign_id: uuid.UUID,
    ctx: OrgContext = Depends(require_organization_permission("campaigns.view")),
    db: AsyncSession = Depends(get_db),
):
    campaign = await _ensure_campaign_access(
        db, organization_id=organization_id, campaign_id=campaign_id, membership=ctx.membership
    )
    return (await _build_campaign_response(db, campaign)).stats


@campaigns_router.get("/{campaign_id}/pending-impact", response_model=CampaignPendingImpactResponse)
async def get_campaign_pending_impact_endpoint(
    organization_id: uuid.UUID,
    campaign_id: uuid.UUID,
    ctx: OrgContext = Depends(require_organization_permission("campaigns.view")),
    db: AsyncSession = Depends(get_db),
):
    await _ensure_campaign_access(
        db, organization_id=organization_id, campaign_id=campaign_id, membership=ctx.membership
    )
    return await get_campaign_pending_impact(
        db, organization_id=organization_id, campaign_id=campaign_id
    )


@campaigns_router.post("/{campaign_id}/pause", response_model=CampaignResponse)
async def pause_campaign_endpoint(
    organization_id: uuid.UUID,
    campaign_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("campaigns.pause")),
    db: AsyncSession = Depends(get_db),
):
    return await pause_campaign(
        db,
        organization_id=organization_id,
        campaign_id=campaign_id,
        actor_user_id=current_user.id,
        membership=ctx.membership,
    )


@campaigns_router.post("/{campaign_id}/resume", response_model=CampaignResponse)
async def resume_campaign_endpoint(
    organization_id: uuid.UUID,
    campaign_id: uuid.UUID,
    payload: CampaignResumeRequest,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("campaigns.resume")),
    db: AsyncSession = Depends(get_db),
):
    return await resume_campaign(
        db,
        organization_id=organization_id,
        campaign_id=campaign_id,
        actor_user_id=current_user.id,
        membership=ctx.membership,
        payload=payload,
    )


@campaigns_router.post("/{campaign_id}/archive", response_model=CampaignResponse)
async def archive_campaign_endpoint(
    organization_id: uuid.UUID,
    campaign_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("campaigns.archive")),
    db: AsyncSession = Depends(get_db),
):
    return await archive_campaign(
        db,
        organization_id=organization_id,
        campaign_id=campaign_id,
        actor_user_id=current_user.id,
        membership=ctx.membership,
    )


@campaigns_router.post("/{campaign_id}/members", response_model=CampaignResponse)
async def assign_campaign_members_endpoint(
    organization_id: uuid.UUID,
    campaign_id: uuid.UUID,
    payload: CampaignMemberAssignRequest,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("campaigns.assign_members")),
    db: AsyncSession = Depends(get_db),
):
    campaign = await _ensure_campaign_access(
        db, organization_id=organization_id, campaign_id=campaign_id, membership=ctx.membership
    )
    if campaign.status == CampaignStatus.ARCHIVED:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Campaign is archived.")

    mems = (
        await db.execute(
            select(Membership).where(
                Membership.organization_id == organization_id,
                Membership.id.in_(payload.membership_ids),
                Membership.status == MembershipStatus.ACTIVE,
            )
        )
    ).scalars().all()
    if len(mems) != len(set(payload.membership_ids)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid membership ID.")

    existing = set(
        (
            await db.execute(
                select(CampaignMember.membership_id).where(CampaignMember.campaign_id == campaign.id)
            )
        )
        .scalars()
        .all()
    )
    for m in mems:
        if m.id not in existing:
            db.add(
                CampaignMember(
                    organization_id=organization_id,
                    campaign_id=campaign.id,
                    membership_id=m.id,
                    assigned_by=current_user.id,
                )
            )
    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=current_user.id,
        action=OrganizationAuditEventType.CAMPAIGN_MEMBER_ASSIGNED,
        resource_type="campaign",
        resource_id=str(campaign.id),
        metadata={"membership_ids": [str(mid) for mid in payload.membership_ids]},
    )
    await db.commit()
    assigned_user_ids = [m.user_id for m in valid_memberships if m.user_id != current_user.id]
    if assigned_user_ids:
        await notify_safely(
            db,
            organization_id=organization_id,
            recipient_user_ids=assigned_user_ids,
            actor_user_id=current_user.id,
            event_id=f"campaign:assigned:{campaign.id}:{uuid.uuid4()}",
            notification_type=NotificationType.CAMPAIGN_ASSIGNED,
            category=NotificationCategory.CAMPAIGNS,
            severity=NotificationSeverity.INFO,
            title="Assigned to campaign",
            message=f"You were assigned to campaign '{campaign.name}'.",
            resource_type="campaign",
            resource_id=str(campaign.id),
            action_type="VIEW_CAMPAIGN",
            commit_and_broadcast=True,
        )
    await emit_publishing_event(
        organization_id=organization_id,
        event_type="campaign.updated",
        job_id=campaign.id,
        payload={"campaign_id": str(campaign.id)},
    )
    return await _build_campaign_response(db, campaign)


@campaigns_router.delete("/{campaign_id}/members/{membership_id}", response_model=CampaignResponse)
async def remove_campaign_member_endpoint(
    organization_id: uuid.UUID,
    campaign_id: uuid.UUID,
    membership_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("campaigns.assign_members")),
    db: AsyncSession = Depends(get_db),
):
    campaign = await _ensure_campaign_access(
        db, organization_id=organization_id, campaign_id=campaign_id, membership=ctx.membership
    )
    if campaign.status == CampaignStatus.ARCHIVED:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Campaign is archived.")

    await db.execute(
        delete(CampaignMember).where(
            CampaignMember.campaign_id == campaign.id,
            CampaignMember.membership_id == membership_id,
        )
    )
    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=current_user.id,
        action=OrganizationAuditEventType.CAMPAIGN_MEMBER_REMOVED,
        resource_type="campaign",
        resource_id=str(campaign.id),
        metadata={"membership_id": str(membership_id)},
    )
    await db.commit()
    return await _build_campaign_response(db, campaign)


@campaigns_router.put("/{campaign_id}/accounts", response_model=CampaignResponse)
async def update_campaign_accounts_endpoint(
    organization_id: uuid.UUID,
    campaign_id: uuid.UUID,
    payload: CampaignAccountsUpdateRequest,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("campaigns.manage_accounts")),
    db: AsyncSession = Depends(get_db),
):
    campaign = await _ensure_campaign_access(
        db, organization_id=organization_id, campaign_id=campaign_id, membership=ctx.membership
    )
    if campaign.status == CampaignStatus.ARCHIVED:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Campaign is archived.")

    accs = (
        (
            await db.execute(
                select(SocialAccount).where(
                    SocialAccount.organization_id == organization_id,
                    SocialAccount.id.in_(payload.social_account_ids),
                )
            )
        )
        .scalars()
        .all()
        if payload.social_account_ids
        else []
    )
    await db.execute(
        delete(CampaignSocialAccount).where(CampaignSocialAccount.campaign_id == campaign.id)
    )
    for acc in accs:
        db.add(
            CampaignSocialAccount(
                organization_id=organization_id,
                campaign_id=campaign.id,
                social_account_id=acc.id,
                assigned_by=current_user.id,
            )
        )
    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=current_user.id,
        action=OrganizationAuditEventType.CAMPAIGN_ACCOUNTS_UPDATED,
        resource_type="campaign",
        resource_id=str(campaign.id),
        metadata={"account_count": len(accs)},
    )
    await db.commit()
    return await _build_campaign_response(db, campaign)


@campaigns_router.get("/{campaign_id}/posts", response_model=CampaignPostsListResponse)
async def list_campaign_posts_endpoint(
    organization_id: uuid.UUID,
    campaign_id: uuid.UUID,
    search: str | None = Query(default=None),
    status_filter: PostStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    ctx: OrgContext = Depends(require_organization_permission("campaigns.view")),
    db: AsyncSession = Depends(get_db),
):
    return await list_campaign_posts(
        db,
        organization_id=organization_id,
        campaign_id=campaign_id,
        membership=ctx.membership,
        search=search,
        status_filter=status_filter,
        page=page,
        page_size=page_size,
    )


@campaigns_router.post("/{campaign_id}/posts", response_model=CampaignResponse)
async def associate_campaign_posts_endpoint(
    organization_id: uuid.UUID,
    campaign_id: uuid.UUID,
    payload: CampaignPostsAssociateRequest,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("campaigns.manage_posts")),
    db: AsyncSession = Depends(get_db),
):
    return await associate_posts_with_campaign(
        db,
        organization_id=organization_id,
        campaign_id=campaign_id,
        actor_user_id=current_user.id,
        membership=ctx.membership,
        post_ids=payload.post_ids,
    )


@campaigns_router.delete("/{campaign_id}/posts/{post_id}", response_model=CampaignResponse)
async def remove_campaign_post_endpoint(
    organization_id: uuid.UUID,
    campaign_id: uuid.UUID,
    post_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("campaigns.manage_posts")),
    db: AsyncSession = Depends(get_db),
):
    return await remove_post_from_campaign(
        db,
        organization_id=organization_id,
        campaign_id=campaign_id,
        post_id=post_id,
        actor_user_id=current_user.id,
        membership=ctx.membership,
    )


@campaigns_router.get("/{campaign_id}/activity", response_model=list[CampaignActivityItem])
async def list_campaign_activity_endpoint(
    organization_id: uuid.UUID,
    campaign_id: uuid.UUID,
    ctx: OrgContext = Depends(require_organization_permission("campaigns.view")),
    db: AsyncSession = Depends(get_db),
):
    return await list_campaign_activity(
        db,
        organization_id=organization_id,
        campaign_id=campaign_id,
        membership=ctx.membership,
    )
