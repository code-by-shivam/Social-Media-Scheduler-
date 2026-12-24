from collections.abc import Callable
import uuid

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.audit.service import AuditOutcome, AuditService, OrganizationAuditEventType
from app.modules.organizations.dependencies import (
    OrgContext,
    get_active_membership,
    require_active_organization,
    require_owner,
)
from app.modules.organizations.models import Membership, MembershipRole
from app.modules.permissions.service import PermissionService


def require_permission(
    permission_key: str,
    *,
    authoritative: bool = False,
) -> Callable[..., OrgContext]:
    """FastAPI dependency enforcing a single organization-scoped permission."""

    async def _dependency(
        request: Request,
        ctx: OrgContext = Depends(get_active_membership),
        db: AsyncSession = Depends(get_db),
    ) -> OrgContext:
        service = PermissionService(db)
        allowed = await service.has_permission(
            ctx.membership,
            permission_key,
            authoritative=authoritative,
        )
        if not allowed:
            await AuditService(db).record_independent_organization_event(
                organization_id=ctx.organization.id,
                actor_id=ctx.auth.user.id,
                actor_membership_id=ctx.membership.id,
                actor_role_at_event=str(ctx.membership.role),
                actor_name_snapshot=ctx.auth.user.full_name,
                actor_email_snapshot=ctx.auth.user.email,
                event_type=OrganizationAuditEventType.PERMISSION_DENIED,
                resource_type="endpoint",
                resource_id=request.url.path,
                outcome=AuditOutcome.DENIED,
                metadata={
                    "required_permission": permission_key,
                    "method": request.method,
                },
                request_id=request.headers.get("x-request-id"),
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required permission: {permission_key}",
            )
        return ctx

    return _dependency


def require_permissions(
    *permission_keys: str,
    require_all: bool = True,
    authoritative: bool = False,
) -> Callable[..., OrgContext]:
    """FastAPI dependency enforcing multiple permissions (all or any)."""

    async def _dependency(
        request: Request,
        ctx: OrgContext = Depends(get_active_membership),
        db: AsyncSession = Depends(get_db),
    ) -> OrgContext:
        service = PermissionService(db)
        effective = await service.get_effective_permissions(
            ctx.membership,
            authoritative=authoritative,
        )
        if require_all:
            missing = [k for k in permission_keys if k not in effective]
            allowed = len(missing) == 0
        else:
            allowed = any(k in effective for k in permission_keys)
            missing = [] if allowed else list(permission_keys)

        if not allowed:
            await AuditService(db).record_independent_organization_event(
                organization_id=ctx.organization.id,
                actor_id=ctx.auth.user.id,
                actor_membership_id=ctx.membership.id,
                actor_role_at_event=str(ctx.membership.role),
                actor_name_snapshot=ctx.auth.user.full_name,
                actor_email_snapshot=ctx.auth.user.email,
                event_type=OrganizationAuditEventType.PERMISSION_DENIED,
                resource_type="endpoint",
                resource_id=request.url.path,
                outcome=AuditOutcome.DENIED,
                metadata={
                    "required_permissions": list(permission_keys),
                    "require_all": require_all,
                    "missing": missing,
                    "method": request.method,
                },
                request_id=request.headers.get("x-request-id"),
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have the required permissions for this action.",
            )
        return ctx

    return _dependency


def validate_organization_resource(
    resource_organization_id: uuid.UUID,
    ctx: OrgContext,
) -> None:
    """Ensure a resource belongs to the resolved organization context."""
    if resource_organization_id != ctx.organization.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resource not found in this organization.",
        )


def validate_membership_target(
    actor_ctx: OrgContext,
    target: Membership,
    *,
    allow_self: bool = False,
) -> None:
    """Validate hierarchical target membership rules (Owner > Admin > Member)."""
    validate_organization_resource(target.organization_id, actor_ctx)

    if not allow_self and target.user_id == actor_ctx.auth.user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot perform this action on your own membership.",
        )

    if target.role == MembershipRole.OWNER and not (
        allow_self and target.user_id == actor_ctx.auth.user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Owner membership cannot be modified or removed by this action.",
        )

    if actor_ctx.membership.role == MembershipRole.ADMIN and target.role != MembershipRole.MEMBER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrators can only manage ordinary members.",
        )

    if actor_ctx.membership.role == MembershipRole.MEMBER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Members cannot manage other organization memberships.",
        )


__all__ = [
    "OrgContext",
    "get_active_membership",
    "require_active_organization",
    "require_owner",
    "require_permission",
    "require_permissions",
    "validate_membership_target",
    "validate_organization_resource",
]

require_organization_permission = require_permission
