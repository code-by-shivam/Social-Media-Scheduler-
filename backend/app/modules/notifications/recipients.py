from typing import Iterable
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.campaigns.models import Campaign, CampaignMember
from app.modules.organizations.models import Membership, MembershipRole, MembershipStatus
from app.modules.permissions.service import get_effective_permissions
from app.modules.posts.models import Post
from app.modules.social_accounts.models import SocialAccountAssignment
from app.modules.users.models import User


async def get_active_org_memberships(
    db: AsyncSession,
    organization_id: uuid.UUID,
) -> list[tuple[Membership, set[str]]]:
    """Return active memberships in an organization paired with their effective permissions."""
    rows = (
        await db.execute(
            select(Membership)
            .join(User, User.id == Membership.user_id)
            .where(
                Membership.organization_id == organization_id,
                Membership.status == MembershipStatus.ACTIVE,
                User.is_active.is_(True),
            )
        )
    ).scalars().all()

    result: list[tuple[Membership, set[str]]] = []
    for membership in rows:
        if membership.role == MembershipRole.OWNER:
            result.append((membership, set()))
        else:
            perms = await get_effective_permissions(db, membership)
            result.append((membership, perms))
    return result


async def filter_authorized_org_users(
    db: AsyncSession,
    organization_id: uuid.UUID,
    candidate_user_ids: Iterable[uuid.UUID | None],
    *,
    required_any_permissions: set[str] | None = None,
) -> list[uuid.UUID]:
    """Filter candidate user IDs to active org members who still hold required permissions."""
    wanted = {uid for uid in candidate_user_ids if uid is not None}
    if not wanted:
        return []

    memberships = await get_active_org_memberships(db, organization_id)
    authorized: list[uuid.UUID] = []
    for membership, perms in memberships:
        if membership.user_id not in wanted:
            continue
        if membership.role == MembershipRole.OWNER:
            authorized.append(membership.user_id)
            continue
        if required_any_permissions is None or bool(perms & required_any_permissions):
            authorized.append(membership.user_id)
    return list(dict.fromkeys(authorized))


async def resolve_approval_reviewers(
    db: AsyncSession,
    organization_id: uuid.UUID,
    *,
    exclude_user_id: uuid.UUID | None = None,
) -> list[uuid.UUID]:
    """Return active owners and members with posts.approve permission."""
    memberships = await get_active_org_memberships(db, organization_id)
    recipients: list[uuid.UUID] = []
    for membership, perms in memberships:
        if exclude_user_id is not None and membership.user_id == exclude_user_id:
            continue
        if membership.role == MembershipRole.OWNER or "posts.approve" in perms:
            recipients.append(membership.user_id)
    return list(dict.fromkeys(recipients))


async def resolve_publishing_recipients(
    db: AsyncSession,
    organization_id: uuid.UUID,
    *,
    post_id: uuid.UUID | None = None,
    author_user_id: uuid.UUID | None = None,
) -> list[uuid.UUID]:
    """Return post author and authorized publishing managers in the organization."""
    candidates: set[uuid.UUID] = set()
    if author_user_id is not None:
        candidates.add(author_user_id)
    elif post_id is not None:
        post = (await db.execute(select(Post).where(Post.id == post_id))).scalar_one_or_none()
        if post is not None and post.created_by is not None:
            candidates.add(post.created_by)

    memberships = await get_active_org_memberships(db, organization_id)
    recipients: list[uuid.UUID] = []
    for membership, perms in memberships:
        if membership.user_id in candidates:
            recipients.append(membership.user_id)
            continue
        if membership.role == MembershipRole.OWNER or "publishing.history.view" in perms:
            recipients.append(membership.user_id)
    return list(dict.fromkeys(recipients))


async def resolve_social_account_managers(
    db: AsyncSession,
    organization_id: uuid.UUID,
    *,
    social_account_id: uuid.UUID | None = None,
) -> list[uuid.UUID]:
    """Return owners, account managers, and assigned users for a social account."""
    assigned_user_ids: set[uuid.UUID] = set()
    if social_account_id is not None:
        rows = (
            await db.execute(
                select(Membership.user_id)
                .join(
                    SocialAccountAssignment,
                    SocialAccountAssignment.membership_id == Membership.id,
                )
                .where(
                    SocialAccountAssignment.organization_id == organization_id,
                    SocialAccountAssignment.social_account_id == social_account_id,
                    Membership.organization_id == organization_id,
                    Membership.status == MembershipStatus.ACTIVE,
                )
            )
        ).scalars().all()
        assigned_user_ids.update(rows)

    memberships = await get_active_org_memberships(db, organization_id)
    recipients: list[uuid.UUID] = []
    for membership, perms in memberships:
        if (
            membership.role == MembershipRole.OWNER
            or "social_accounts.manage" in perms
            or "social_accounts.reconnect" in perms
            or membership.user_id in assigned_user_ids
        ):
            recipients.append(membership.user_id)
    return list(dict.fromkeys(recipients))


async def resolve_campaign_recipients(
    db: AsyncSession,
    organization_id: uuid.UUID,
    campaign_id: uuid.UUID,
) -> list[uuid.UUID]:
    """Return campaign creator, assigned campaign members, and organization owners."""
    campaign = (
        await db.execute(
            select(Campaign).where(
                Campaign.id == campaign_id,
                Campaign.organization_id == organization_id,
            )
        )
    ).scalar_one_or_none()
    assigned_rows = (
        await db.execute(
            select(Membership.user_id)
            .join(CampaignMember, CampaignMember.membership_id == Membership.id)
            .where(
                CampaignMember.campaign_id == campaign_id,
                CampaignMember.organization_id == organization_id,
                Membership.organization_id == organization_id,
                Membership.status == MembershipStatus.ACTIVE,
            )
        )
    ).scalars().all()

    candidates: set[uuid.UUID] = set(assigned_rows)
    if campaign is not None and campaign.created_by is not None:
        candidates.add(campaign.created_by)

    memberships = await get_active_org_memberships(db, organization_id)
    recipients: list[uuid.UUID] = []
    for membership, _ in memberships:
        if membership.role == MembershipRole.OWNER or membership.user_id in candidates:
            recipients.append(membership.user_id)
    return list(dict.fromkeys(recipients))


async def resolve_org_owners(
    db: AsyncSession,
    organization_id: uuid.UUID,
) -> list[uuid.UUID]:
    """Return active organization owners."""
    memberships = await get_active_org_memberships(db, organization_id)
    return [m.user_id for m, _ in memberships if m.role == MembershipRole.OWNER]


async def resolve_analytics_managers(
    db: AsyncSession,
    organization_id: uuid.UUID,
) -> list[uuid.UUID]:
    """Return active owners and users authorized to sync/view analytics."""
    memberships = await get_active_org_memberships(db, organization_id)
    recipients: list[uuid.UUID] = []
    for membership, perms in memberships:
        if membership.role == MembershipRole.OWNER or "analytics.refresh" in perms:
            recipients.append(membership.user_id)
    return list(dict.fromkeys(recipients))
