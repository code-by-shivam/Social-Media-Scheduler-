from dataclasses import dataclass
import uuid

from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.auth.dependencies import AuthContext, get_current_auth
from app.modules.organizations.models import (
    Membership,
    MembershipRole,
    MembershipStatus,
    Organization,
    OrganizationStatus,
)
from app.modules.organizations.repository import OrganizationRepository


@dataclass(frozen=True, slots=True)
class OrgContext:
    """Verified organization-scoped request context."""

    auth: AuthContext
    organization: Organization
    membership: Membership


async def get_current_organization(
    organization_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> Organization:
    """Resolve an organization by UUID or raise 404."""
    repo = OrganizationRepository(db)
    org = await repo.get_by_id(organization_id)
    if org is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found.",
        )
    return org


async def get_active_membership(
    organization: Organization = Depends(get_current_organization),
    auth: AuthContext = Depends(get_current_auth),
    db: AsyncSession = Depends(get_db),
) -> OrgContext:
    """Validate that the authenticated user holds an active membership in the organization."""
    repo = OrganizationRepository(db)
    membership = await repo.get_membership(organization.id, auth.user.id)
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this organization.",
        )
    if membership.status == MembershipStatus.SUSPENDED:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your membership in this organization has been suspended.",
        )
    if membership.status != MembershipStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your membership in this organization is not active.",
        )
    return OrgContext(auth=auth, organization=organization, membership=membership)


async def require_active_organization(
    ctx: OrgContext = Depends(get_active_membership),
) -> OrgContext:
    """Ensure the organization itself is active (not archived)."""
    if ctx.organization.status != OrganizationStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This organization is archived.",
        )
    return ctx


async def require_owner(
    ctx: OrgContext = Depends(get_active_membership),
) -> OrgContext:
    """Require OWNER role in the current organization."""
    if ctx.membership.role != MembershipRole.OWNER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Owner privileges are required for this action.",
        )
    return ctx


async def require_owner_or_admin(
    ctx: OrgContext = Depends(get_active_membership),
) -> OrgContext:
    """Require OWNER or ADMIN role in the current organization."""
    if ctx.membership.role not in (MembershipRole.OWNER, MembershipRole.ADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator or Owner privileges are required for this action.",
        )
    return ctx
