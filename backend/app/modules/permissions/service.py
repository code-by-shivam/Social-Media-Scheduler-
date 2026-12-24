import json
import logging
import uuid

from fastapi import HTTPException, status
from redis.exceptions import RedisError
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.redis import get_redis_client
from app.modules.audit.service import (
    AuditOutcome,
    AuditService,
    OrganizationAuditEventType,
)
from app.modules.notifications.models import (
    NotificationCategory,
    NotificationSeverity,
    NotificationType,
)
from app.modules.notifications.triggers import notify_safely
from app.modules.organizations.models import Membership, MembershipRole, MembershipStatus
from app.modules.permissions.catalog import (
    PERMISSION_SPEC_BY_KEY,
    seed_permissions_and_templates,
)
from app.modules.permissions.models import Permission, PermissionTemplate
from app.modules.permissions.repository import PermissionRepository
from app.modules.permissions.schemas import (
    EffectivePermissionsResponse,
    MemberPermissionsResponse,
    MemberPermissionsUpdateRequest,
    PermissionCatalogResponse,
    PermissionResponse,
    PermissionTemplateResponse,
)

logger = logging.getLogger(__name__)
_PERM_CACHE_TTL_SECONDS = 60


def _perm_cache_key(organization_id: uuid.UUID, membership_id: uuid.UUID) -> str:
    return f"perm:{organization_id}:{membership_id}"


def to_permission_response(perm: Permission) -> PermissionResponse:
    return PermissionResponse(
        id=perm.id,
        permission_key=perm.permission_key,
        display_name=perm.display_name,
        description=perm.description,
        category=perm.category,
        applicable_roles=list(perm.applicable_roles or []),
        is_active=perm.is_active,
        is_delegable=perm.is_delegable,
        is_owner_only=perm.is_owner_only,
        is_future=perm.is_future,
    )


def to_template_response(template: PermissionTemplate) -> PermissionTemplateResponse:
    keys = sorted(
        tp.permission.permission_key
        for tp in template.template_permissions
        if tp.permission is not None and tp.permission.is_active
    )
    return PermissionTemplateResponse(
        id=template.id,
        name=template.name,
        slug=template.slug,
        applicable_role=template.applicable_role,
        applicable_member_type=template.applicable_member_type,
        description=template.description,
        is_system=template.is_system,
        permission_keys=keys,
    )


async def invalidate_membership_permission_cache(
    organization_id: uuid.UUID,
    membership_id: uuid.UUID,
) -> None:
    """Safely invalidate cached effective permissions and analytics cache for an org."""
    try:
        redis = get_redis_client()
        await redis.delete(_perm_cache_key(organization_id, membership_id))
        await redis.incr(f"analytics:ver:{organization_id}")
    except RedisError:
        logger.debug("Redis unavailable while invalidating permission cache", exc_info=True)


class PermissionService:
    """Centralized permission evaluation, catalog, templates, and delegation engine."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = PermissionRepository(db)
        self.audit = AuditService(db)

    async def get_catalog(self) -> PermissionCatalogResponse:
        perms = await self.repo.list_catalog(active_only=True)
        if not perms:
            await seed_permissions_and_templates(self.db)
            await self.db.commit()
            perms = await self.repo.list_catalog(active_only=True)

        categories: list[str] = []
        seen: set[str] = set()
        for p in perms:
            if p.category not in seen:
                seen.add(p.category)
                categories.append(p.category)
        return PermissionCatalogResponse(
            permissions=[to_permission_response(p) for p in perms],
            categories=categories,
        )

    async def list_templates(
        self,
        *,
        role: MembershipRole | None = None,
        member_type=None,
    ) -> list[PermissionTemplateResponse]:
        templates = await self.repo.list_templates(role=role, member_type=member_type)
        if not templates and role is None and member_type is None:
            await seed_permissions_and_templates(self.db)
            await self.db.commit()
            templates = await self.repo.list_templates(role=role, member_type=member_type)
        return [to_template_response(t) for t in templates]

    async def get_effective_permissions(
        self,
        membership: Membership,
        *,
        authoritative: bool = False,
    ) -> set[str]:
        """Resolve effective permissions for an organization membership (deny-by-default)."""
        if membership.status != MembershipStatus.ACTIVE:
            return set()

        if membership.role == MembershipRole.OWNER:
            perms = await self.repo.list_catalog(active_only=True)
            if perms:
                return {p.permission_key for p in perms}
            return set(PERMISSION_SPEC_BY_KEY.keys())

        cache_key = _perm_cache_key(membership.organization_id, membership.id)
        if not authoritative:
            try:
                redis = get_redis_client()
                cached = await redis.get(cache_key)
                if cached is not None:
                    data = json.loads(cached)
                    if isinstance(data, list):
                        return set(data)
            except (RedisError, ValueError):
                logger.debug("Permission cache read failed; falling back to DB", exc_info=True)

        keys = await self.repo.get_membership_permission_keys(membership.id)
        if not authoritative:
            try:
                redis = get_redis_client()
                await redis.setex(cache_key, _PERM_CACHE_TTL_SECONDS, json.dumps(keys))
            except RedisError:
                logger.debug("Permission cache write failed", exc_info=True)
        return set(keys)

    async def has_permission(
        self,
        membership: Membership,
        permission_key: str,
        *,
        authoritative: bool = False,
    ) -> bool:
        if not permission_key or permission_key not in PERMISSION_SPEC_BY_KEY:
            return False
        effective = await self.get_effective_permissions(membership, authoritative=authoritative)
        return permission_key in effective

    async def get_my_effective_permissions_response(
        self,
        membership: Membership,
    ) -> EffectivePermissionsResponse:
        effective = sorted(await self.get_effective_permissions(membership, authoritative=True))
        return EffectivePermissionsResponse(
            organization_id=membership.organization_id,
            membership_id=membership.id,
            role=membership.role,
            member_type=membership.member_type,
            is_owner=membership.role == MembershipRole.OWNER,
            permissions=effective,
        )

    async def get_delegable_keys_for_actor(
        self,
        actor: Membership,
        target_role: MembershipRole,
    ) -> list[str]:
        """Return permission keys that `actor` is allowed to delegate to `target_role`."""
        if target_role == MembershipRole.OWNER:
            return []
        if actor.status != MembershipStatus.ACTIVE:
            return []
        catalog = await self.repo.list_catalog(active_only=True)
        if actor.role == MembershipRole.OWNER:
            return sorted(
                p.permission_key
                for p in catalog
                if p.is_delegable
                and not p.is_owner_only
                and target_role.value in (p.applicable_roles or [])
            )
        if actor.role == MembershipRole.ADMIN:
            if target_role != MembershipRole.MEMBER:
                return []
            actor_effective = await self.get_effective_permissions(actor, authoritative=True)
            if "members.permissions.manage" not in actor_effective:
                return []
            return sorted(
                p.permission_key
                for p in catalog
                if p.is_delegable
                and not p.is_owner_only
                and target_role.value in (p.applicable_roles or [])
                and p.permission_key in actor_effective
            )
        return []

    async def validate_requested_permissions(
        self,
        *,
        actor: Membership,
        target_role: MembershipRole,
        requested_keys: list[str],
        template_id: uuid.UUID | None = None,
    ) -> list[Permission]:
        """Validate requested permissions for assignment or invitation against delegation rules.

        Rejects the entire request if any single permission is unknown, inactive,
        non-delegable, inapplicable to target_role, or outside the actor's authority.
        """
        if target_role == MembershipRole.OWNER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Owner permissions are inherent and cannot be modified.",
            )

        if actor.role == MembershipRole.MEMBER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Members cannot assign or delegate permissions.",
            )

        if actor.role == MembershipRole.ADMIN:
            if target_role != MembershipRole.MEMBER:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Administrators can only manage permissions for ordinary members.",
                )
            actor_effective = await self.get_effective_permissions(actor, authoritative=True)
            if "members.permissions.manage" not in actor_effective:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You do not have permission to manage member permissions.",
                )
        else:
            actor_effective = set()

        deduped_keys = sorted(set(requested_keys))

        if template_id is not None:
            template = await self.repo.get_template_by_id(template_id)
            if template is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Permission template not found.",
                )
            if template.applicable_role != target_role:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Template '{template.name}' is not applicable to role {target_role.value}.",
                )
            if not deduped_keys:
                deduped_keys = sorted(
                    tp.permission.permission_key
                    for tp in template.template_permissions
                    if tp.permission is not None and tp.permission.is_active
                )

        if not deduped_keys:
            return []

        perms = await self.repo.get_permissions_by_keys(deduped_keys, active_only=True)
        perms_by_key = {p.permission_key: p for p in perms}
        missing = [k for k in deduped_keys if k not in perms_by_key]
        if missing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown or inactive permission key(s): {', '.join(missing)}",
            )

        validated: list[Permission] = []
        for key in deduped_keys:
            perm = perms_by_key[key]
            if not perm.is_delegable or perm.is_owner_only:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Permission '{key}' is reserved for Owners and cannot be delegated.",
                )
            if target_role.value not in (perm.applicable_roles or []):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Permission '{key}' cannot be assigned to role {target_role.value}.",
                )
            if actor.role == MembershipRole.ADMIN and key not in actor_effective:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"You cannot grant '{key}' because it is outside your delegated authority.",
                )
            validated.append(perm)

        return validated

    async def get_member_permissions(
        self,
        *,
        actor: Membership,
        organization_id: uuid.UUID,
        membership_id: uuid.UUID,
    ) -> MemberPermissionsResponse:
        target = await self.repo.get_membership_for_update(organization_id, membership_id)
        if target is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Membership not found.",
            )

        is_self = target.user_id == actor.user_id
        if actor.role == MembershipRole.MEMBER and not is_self:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only view your own permissions.",
            )
        if actor.role == MembershipRole.ADMIN and target.role != MembershipRole.MEMBER and not is_self:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Administrators cannot view Owner or other Administrator permissions.",
            )

        if not is_self and actor.role == MembershipRole.ADMIN:
            actor_effective = await self.get_effective_permissions(actor, authoritative=True)
            if (
                "members.view" not in actor_effective
                and "members.permissions.manage" not in actor_effective
            ):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You do not have permission to view member permissions.",
                )

        if target.role == MembershipRole.OWNER:
            catalog = await self.repo.list_catalog(active_only=True)
            effective_keys = sorted(p.permission_key for p in catalog)
        else:
            effective_keys = sorted(await self.repo.get_membership_permission_keys(target.id))

        delegable = await self.get_delegable_keys_for_actor(actor, target.role)
        editable = (
            not is_self
            and target.role != MembershipRole.OWNER
            and target.status != MembershipStatus.REMOVED
            and len(delegable) > 0
        )
        if actor.role == MembershipRole.OWNER and not is_self and target.role != MembershipRole.OWNER:
            editable = target.status != MembershipStatus.REMOVED

        return MemberPermissionsResponse(
            organization_id=target.organization_id,
            membership_id=target.id,
            user_id=target.user_id,
            full_name=target.user.full_name,
            email=target.user.email,
            avatar_url=target.user.avatar_url,
            role=target.role,
            member_type=target.member_type,
            status=target.status,
            is_owner=target.role == MembershipRole.OWNER,
            permissions=effective_keys,
            editable=editable,
            delegable_permissions=delegable,
        )

    async def update_member_permissions(
        self,
        *,
        actor: Membership,
        actor_user_email: str,
        actor_user_name: str,
        organization_id: uuid.UUID,
        membership_id: uuid.UUID,
        payload: MemberPermissionsUpdateRequest,
        request_id: str | None = None,
    ) -> MemberPermissionsResponse:
        target = await self.repo.get_membership_for_update(organization_id, membership_id)
        if target is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Membership not found.",
            )

        target_id = target.id
        target_user_id = target.user_id
        actor_user_id = actor.user_id
        actor_membership_id = actor.id
        actor_role = str(actor.role)

        if target_user_id == actor_user_id:
            await self.db.rollback()
            await self._record_denied(
                organization_id=organization_id,
                actor_user_id=actor_user_id,
                actor_membership_id=actor_membership_id,
                actor_role=actor_role,
                actor_name=actor_user_name,
                actor_email=actor_user_email,
                action=OrganizationAuditEventType.PERMISSION_DENIED,
                resource_type="membership_permissions",
                resource_id=target_id,
                target_user_id=target_user_id,
                reason="Cannot modify own permissions",
                request_id=request_id,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot modify your own permissions.",
            )

        if target.status == MembershipStatus.REMOVED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot modify permissions of a removed membership.",
            )

        try:
            validated_perms = await self.validate_requested_permissions(
                actor=actor,
                target_role=target.role,
                requested_keys=payload.permission_keys,
                template_id=payload.template_id,
            )
        except HTTPException as exc:
            if exc.status_code == status.HTTP_403_FORBIDDEN:
                await self.db.rollback()
                await self._record_denied(
                    organization_id=organization_id,
                    actor_user_id=actor_user_id,
                    actor_membership_id=actor_membership_id,
                    actor_role=actor_role,
                    actor_name=actor_user_name,
                    actor_email=actor_user_email,
                    action=OrganizationAuditEventType.PERMISSION_DENIED,
                    resource_type="membership_permissions",
                    resource_id=target_id,
                    target_user_id=target_user_id,
                    reason=str(exc.detail),
                    request_id=request_id,
                )
            raise

        old_keys = sorted(await self.repo.get_membership_permission_keys(target.id))
        new_keys = sorted(p.permission_key for p in validated_perms)
        added = sorted(set(new_keys) - set(old_keys))
        removed = sorted(set(old_keys) - set(new_keys))

        await self.repo.replace_membership_permissions(
            membership_id=target.id,
            permissions=validated_perms,
            granted_by=actor.user_id,
        )

        if not old_keys and new_keys:
            event_type = OrganizationAuditEventType.PERMISSIONS_ASSIGNED
        elif old_keys and not new_keys:
            event_type = OrganizationAuditEventType.PERMISSIONS_REVOKED
        else:
            event_type = OrganizationAuditEventType.PERMISSIONS_UPDATED

        await self.audit.record_organization_event(
            organization_id=organization_id,
            actor_id=actor.user_id,
            actor_membership_id=actor.id,
            actor_role_at_event=str(actor.role),
            actor_name_snapshot=actor_user_name,
            actor_email_snapshot=actor_user_email,
            event_type=event_type,
            resource_type="membership_permissions",
            resource_id=target.id,
            target_user_id=target.user_id,
            outcome=AuditOutcome.SUCCESS,
            old_values={"permissions": old_keys},
            new_values={"permissions": new_keys},
            metadata={
                "target_user_email": target.user.email,
                "target_role": str(target.role),
                "added": added,
                "removed": removed,
                "template_id": str(payload.template_id) if payload.template_id else None,
                "reason": payload.reason,
            },
            request_id=request_id,
        )
        await self.db.commit()
        await invalidate_membership_permission_cache(organization_id, target.id)
        await notify_safely(
            self.db,
            organization_id=organization_id,
            recipient_user_ids=[target.user_id],
            actor_user_id=actor.user_id,
            event_id=f"team:permissions_updated:{target.id}:{uuid.uuid4()}",
            notification_type=NotificationType.PERMISSION_UPDATED,
            category=NotificationCategory.TEAM_MANAGEMENT,
            severity=NotificationSeverity.INFO,
            title="Workspace permissions updated",
            message="Your workspace permissions have been updated.",
            resource_type="organization",
            resource_id=str(organization_id),
            commit_and_broadcast=True,
        )

        return await self.get_member_permissions(
            actor=actor,
            organization_id=organization_id,
            membership_id=target.id,
        )

    async def _record_denied(
        self,
        *,
        organization_id: uuid.UUID,
        actor_user_id: uuid.UUID,
        actor_membership_id: uuid.UUID,
        actor_role: str,
        actor_name: str,
        actor_email: str,
        action: OrganizationAuditEventType,
        resource_type: str,
        resource_id: uuid.UUID | str | None,
        target_user_id: uuid.UUID | None,
        reason: str,
        request_id: str | None,
    ) -> None:
        """Persist a failed security audit event in an isolated transaction."""
        await self.audit.record_independent_organization_event(
            organization_id=organization_id,
            actor_id=actor_user_id,
            actor_membership_id=actor_membership_id,
            actor_role_at_event=actor_role,
            actor_name_snapshot=actor_name,
            actor_email_snapshot=actor_email,
            event_type=action,
            resource_type=resource_type,
            resource_id=resource_id,
            target_user_id=target_user_id,
            outcome=AuditOutcome.DENIED,
            metadata={"reason": reason},
            request_id=request_id,
        )


async def get_effective_permissions(db: AsyncSession, membership: Membership) -> set[str]:
    """Convenience helper to resolve effective permissions for a membership."""
    return await PermissionService(db).get_effective_permissions(membership)
