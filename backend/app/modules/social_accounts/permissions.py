import uuid

from fastapi import HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.service import AuditOutcome, AuditService, OrganizationAuditEventType
from app.modules.organizations.dependencies import OrgContext
from app.modules.organizations.models import Membership, MembershipRole
from app.modules.permissions.service import PermissionService
from app.modules.social_accounts.models import SocialAccount, SocialAccountStatus
from app.modules.social_accounts.repository import SocialAccountRepository


async def authorize_social_account_access(
    db: AsyncSession,
    ctx: OrgContext,
    account: SocialAccount,
    required_permission: str,
    *,
    request: Request | None = None,
) -> set[str]:
    """Enforce membership, granular permission, org scope, and account-level assignment."""
    if account.organization_id != ctx.organization.id:
        await AuditService(db).record_independent_organization_event(
            organization_id=ctx.organization.id,
            actor_id=ctx.auth.user.id,
            actor_membership_id=ctx.membership.id,
            actor_role_at_event=str(ctx.membership.role),
            actor_name_snapshot=ctx.auth.user.full_name,
            actor_email_snapshot=ctx.auth.user.email,
            event_type=OrganizationAuditEventType.UNAUTHORIZED_SOCIAL_ACCOUNT_ACCESS,
            resource_type="social_account",
            resource_id=str(account.id),
            outcome=AuditOutcome.DENIED,
            metadata={"reason": "cross_organization_access", "permission": required_permission},
            request_id=request.headers.get("x-request-id") if request else None,
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Social account not found.",
        )

    perm_service = PermissionService(db)
    effective = await perm_service.get_effective_permissions(ctx.membership, authoritative=True)

    if required_permission not in effective:
        await AuditService(db).record_independent_organization_event(
            organization_id=ctx.organization.id,
            actor_id=ctx.auth.user.id,
            actor_membership_id=ctx.membership.id,
            actor_role_at_event=str(ctx.membership.role),
            actor_name_snapshot=ctx.auth.user.full_name,
            actor_email_snapshot=ctx.auth.user.email,
            event_type=OrganizationAuditEventType.UNAUTHORIZED_SOCIAL_ACCOUNT_ACCESS,
            resource_type="social_account",
            resource_id=str(account.id),
            outcome=AuditOutcome.DENIED,
            metadata={"required_permission": required_permission},
            request_id=request.headers.get("x-request-id") if request else None,
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Missing required permission: {required_permission}",
        )

    if ctx.membership.role == MembershipRole.OWNER:
        return effective

    # Members can only access explicitly assigned accounts and never administrative actions.
    if ctx.membership.role == MembershipRole.MEMBER:
        if required_permission != "social_accounts.view":
            await AuditService(db).record_independent_organization_event(
                organization_id=ctx.organization.id,
                actor_id=ctx.auth.user.id,
                actor_membership_id=ctx.membership.id,
                actor_role_at_event=str(ctx.membership.role),
                actor_name_snapshot=ctx.auth.user.full_name,
                actor_email_snapshot=ctx.auth.user.email,
                event_type=OrganizationAuditEventType.UNAUTHORIZED_SOCIAL_ACCOUNT_ACCESS,
                resource_type="social_account",
                resource_id=str(account.id),
                outcome=AuditOutcome.DENIED,
                metadata={"reason": "member_admin_action_forbidden", "permission": required_permission},
                request_id=request.headers.get("x-request-id") if request else None,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Members cannot perform administrative social account actions.",
            )

        repo = SocialAccountRepository(db)
        assigned = await repo.is_assigned_to_membership(
            ctx.organization.id,
            account.id,
            ctx.membership.id,
        )
        if not assigned:
            await AuditService(db).record_independent_organization_event(
                organization_id=ctx.organization.id,
                actor_id=ctx.auth.user.id,
                actor_membership_id=ctx.membership.id,
                actor_role_at_event=str(ctx.membership.role),
                actor_name_snapshot=ctx.auth.user.full_name,
                actor_email_snapshot=ctx.auth.user.email,
                event_type=OrganizationAuditEventType.UNAUTHORIZED_SOCIAL_ACCOUNT_ACCESS,
                resource_type="social_account",
                resource_id=str(account.id),
                outcome=AuditOutcome.DENIED,
                metadata={"reason": "unassigned_social_account"},
                request_id=request.headers.get("x-request-id") if request else None,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have access to this social account.",
            )

    # Admin with restricted scope (without social_accounts.manage) may only operate on assigned accounts.
    if (
        ctx.membership.role == MembershipRole.ADMIN
        and "social_accounts.manage" not in effective
    ):
        repo = SocialAccountRepository(db)
        assigned = await repo.is_assigned_to_membership(
            ctx.organization.id,
            account.id,
            ctx.membership.id,
        )
        if not assigned:
            await AuditService(db).record_independent_organization_event(
                organization_id=ctx.organization.id,
                actor_id=ctx.auth.user.id,
                actor_membership_id=ctx.membership.id,
                actor_role_at_event=str(ctx.membership.role),
                actor_name_snapshot=ctx.auth.user.full_name,
                actor_email_snapshot=ctx.auth.user.email,
                event_type=OrganizationAuditEventType.UNAUTHORIZED_SOCIAL_ACCOUNT_ACCESS,
                resource_type="social_account",
                resource_id=str(account.id),
                outcome=AuditOutcome.DENIED,
                metadata={"reason": "admin_unassigned_restricted_scope"},
                request_id=request.headers.get("x-request-id") if request else None,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have delegated access to this social account.",
            )

    return effective


def compute_allowed_actions(
    effective_perms: set[str],
    membership: Membership,
    account: SocialAccount,
) -> list[str]:
    """Compute UI-safe allowed action keys for a social account."""
    actions: list[str] = []
    if "social_accounts.view" in effective_perms:
        actions.append("view")
    if membership.role == MembershipRole.MEMBER:
        return actions

    is_disconnected = account.status == SocialAccountStatus.DISCONNECTED
    if not is_disconnected and "social_accounts.sync" in effective_perms:
        actions.append("sync")
    if "social_accounts.reconnect" in effective_perms:
        actions.append("reconnect")
    if not is_disconnected and "social_accounts.disconnect" in effective_perms:
        actions.append("disconnect")
    if "social_accounts.assign" in effective_perms:
        actions.append("assign")
    if "social_accounts.manage" in effective_perms:
        actions.append("manage")
    return actions
