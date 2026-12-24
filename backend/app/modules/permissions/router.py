import uuid

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.auth.dependencies import AuthContext, get_current_auth
from app.modules.organizations.dependencies import OrgContext, get_active_membership
from app.modules.organizations.models import MemberClassification, MembershipRole
from app.modules.permissions.schemas import (
    EffectivePermissionsResponse,
    MemberPermissionsResponse,
    MemberPermissionsUpdateRequest,
    PermissionCatalogResponse,
    PermissionTemplateResponse,
)
from app.modules.permissions.service import PermissionService

permissions_router = APIRouter(prefix="/permissions", tags=["Permissions"])
org_permissions_router = APIRouter(prefix="/organizations", tags=["Permissions"])


@permissions_router.get(
    "/catalog",
    response_model=PermissionCatalogResponse,
    summary="Get the centralized permission catalog",
)
async def get_permission_catalog(
    _auth: AuthContext = Depends(get_current_auth),
    db: AsyncSession = Depends(get_db),
) -> PermissionCatalogResponse:
    """Return all active permission definitions grouped with their categories."""
    service = PermissionService(db)
    return await service.get_catalog()


@permissions_router.get(
    "/templates",
    response_model=list[PermissionTemplateResponse],
    summary="List default permission templates",
)
async def list_permission_templates(
    role: MembershipRole | None = Query(default=None),
    member_type: MemberClassification | None = Query(default=None),
    _auth: AuthContext = Depends(get_current_auth),
    db: AsyncSession = Depends(get_db),
) -> list[PermissionTemplateResponse]:
    """Return reusable permission templates, optionally filtered by role or member classification."""
    service = PermissionService(db)
    return await service.list_templates(role=role, member_type=member_type)


@org_permissions_router.get(
    "/{organization_id}/permissions/me",
    response_model=EffectivePermissionsResponse,
    summary="Get current user's effective permissions in the organization",
)
async def get_my_effective_permissions(
    ctx: OrgContext = Depends(get_active_membership),
    db: AsyncSession = Depends(get_db),
) -> EffectivePermissionsResponse:
    """Resolve and return the authenticated user's effective permissions in the organization."""
    service = PermissionService(db)
    return await service.get_my_effective_permissions_response(ctx.membership)


@org_permissions_router.get(
    "/{organization_id}/members/{membership_id}/permissions",
    response_model=MemberPermissionsResponse,
    summary="Get a member's effective permissions and delegable scope",
)
async def get_member_permissions(
    membership_id: uuid.UUID,
    ctx: OrgContext = Depends(get_active_membership),
    db: AsyncSession = Depends(get_db),
) -> MemberPermissionsResponse:
    """Retrieve a target member's permissions along with what the caller can delegate."""
    service = PermissionService(db)
    return await service.get_member_permissions(
        actor=ctx.membership,
        organization_id=ctx.organization.id,
        membership_id=membership_id,
    )


@org_permissions_router.put(
    "/{organization_id}/members/{membership_id}/permissions",
    response_model=MemberPermissionsResponse,
    summary="Update a member's explicit permissions",
)
async def update_member_permissions(
    membership_id: uuid.UUID,
    payload: MemberPermissionsUpdateRequest,
    request: Request,
    ctx: OrgContext = Depends(get_active_membership),
    db: AsyncSession = Depends(get_db),
) -> MemberPermissionsResponse:
    """Replace a target member's or admin's explicit permissions within delegation rules."""
    service = PermissionService(db)
    return await service.update_member_permissions(
        actor=ctx.membership,
        actor_user_email=ctx.auth.user.email,
        actor_user_name=ctx.auth.user.full_name,
        organization_id=ctx.organization.id,
        membership_id=membership_id,
        payload=payload,
        request_id=request.headers.get("x-request-id"),
    )
