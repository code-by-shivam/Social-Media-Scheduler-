import math
from pathlib import Path
import re
import secrets
import uuid

from fastapi import HTTPException, status
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import (
    hash_password,
    normalize_email,
)
from app.infrastructure.rate_limiter import check_rate_limit
from app.infrastructure.storage import LocalMediaStorageService, ValidatedImage
from app.modules.audit.service import (
    AuditService,
    OrganizationAuditEventType,
)
from app.modules.notifications.models import (
    NotificationCategory,
    NotificationSeverity,
    NotificationType,
)
from app.modules.notifications.triggers import notify_safely
from app.modules.organizations.dependencies import OrgContext
from app.modules.permissions.models import MembershipPermission
from app.modules.social_accounts.models import SocialAccountAssignment
from app.modules.organizations.models import (
    MemberClassification,
    Membership,
    MembershipRole,
    MembershipStatus,
    Organization,
    OrganizationStatus,
    OrganizationType,
)
from app.modules.organizations.repository import OrganizationRepository
from app.modules.organizations.schemas import (
    MemberProvisionRequest,
    MembershipResponse,
    MembershipSummaryStats,
    MembershipUpdateRequest,
    OrganizationCreateRequest,
    OrganizationResponse,
    OrganizationUpdateRequest,
    PaginatedMembersResponse,
)
from app.modules.permissions.catalog import ALL_PERMISSION_KEYS, seed_permissions_and_templates
from app.modules.permissions.repository import PermissionRepository
from app.modules.permissions.service import (
    PermissionService,
    invalidate_membership_permission_cache,
)
from app.modules.users.models import User
from app.modules.users.repository import UserRepository


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug[:100] or "organization"


def to_organization_response(
    org: Organization,
    membership: Membership | None = None,
) -> OrganizationResponse:
    return OrganizationResponse(
        id=org.id,
        name=org.name,
        slug=org.slug,
        organization_type=org.organization_type,
        industry=org.industry,
        description=org.description,
        logo_url=org.logo_url,
        website_url=org.website_url,
        timezone=org.timezone,
        status=org.status,
        created_by=org.created_by,
        created_at=org.created_at,
        updated_at=org.updated_at,
        current_role=membership.role if membership else None,
        current_member_type=membership.member_type if membership else None,
    )


def to_membership_response(
    membership: Membership,
    user: User | None = None,
    *,
    permission_count: int = 0,
) -> MembershipResponse:
    target_user = user or membership.user
    resolved_count = (
        len(ALL_PERMISSION_KEYS)
        if membership.role == MembershipRole.OWNER
        else permission_count
    )
    return MembershipResponse(
        id=membership.id,
        organization_id=membership.organization_id,
        user_id=membership.user_id,
        full_name=target_user.full_name,
        email=target_user.email,
        avatar_url=target_user.avatar_url,
        role=membership.role,
        member_type=membership.member_type,
        status=membership.status,
        invited_by=membership.invited_by,
        joined_at=membership.joined_at,
        created_at=membership.created_at,
        updated_at=membership.updated_at,
        permission_count=resolved_count,
    )


class OrganizationService:
    """Business logic for multi-tenant organizations, memberships, and invitations."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.settings = get_settings()
        self.repo = OrganizationRepository(db)
        self.users = UserRepository(db)
        self.audit = AuditService(db)
        self.perm_repo = PermissionRepository(db)
        self.perm_service = PermissionService(db)

    async def _generate_unique_slug(self, name: str) -> str:
        base = _slugify(name)
        if not await self.repo.slug_exists(base):
            return base
        for _ in range(10):
            candidate = f"{base[:120]}-{secrets.token_hex(3)}"
            if not await self.repo.slug_exists(candidate):
                return candidate
        return f"{base[:100]}-{uuid.uuid4().hex[:8]}"

    async def create_organization_in_tx(
        self,
        *,
        user: User,
        name: str,
        organization_type: OrganizationType,
        industry: str | None,
        description: str | None,
        website_url: str | None,
        timezone: str,
        validated_logo: ValidatedImage | None = None,
    ) -> tuple[Organization, Membership]:
        """Create an organization, assign OWNER membership, and record audit event without committing."""
        slug = await self._generate_unique_slug(name)
        org = await self.repo.create_organization(
            name=name,
            slug=slug,
            organization_type=organization_type,
            industry=industry,
            description=description,
            website_url=website_url,
            timezone=timezone,
            created_by=user.id,
        )
        if validated_logo is not None:
            storage = LocalMediaStorageService()
            org.logo_url = storage.save_organization_logo(org.id, validated_logo)
        membership = await self.repo.create_membership(
            organization_id=org.id,
            user_id=user.id,
            role=MembershipRole.OWNER,
            member_type=None,
            invited_by=None,
        )
        await self.audit.record_organization_event(
            organization_id=org.id,
            actor_id=user.id,
            event_type=OrganizationAuditEventType.ORGANIZATION_CREATED,
            resource_type="organization",
            resource_id=org.id,
            metadata={
                "name": org.name,
                "organization_type": str(org.organization_type),
                "timezone": org.timezone,
            },
        )
        return org, membership

    async def create_organization(
        self,
        user: User,
        payload: OrganizationCreateRequest,
        *,
        validated_logo: ValidatedImage | None = None,
    ) -> OrganizationResponse:
        existing_memberships = await self.repo.list_for_user(user.id)
        if existing_memberships and not any(
            m.role == MembershipRole.OWNER for _, m in existing_memberships
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only Organization Owners or new accounts can create a workspace.",
            )
        org, membership = await self.create_organization_in_tx(
            user=user,
            name=payload.name,
            organization_type=payload.organization_type,
            industry=payload.industry,
            description=payload.description,
            website_url=payload.website_url,
            timezone=payload.timezone,
            validated_logo=validated_logo,
        )
        try:
            await self.db.commit()
        except Exception:
            if org.logo_url:
                LocalMediaStorageService().delete_file(org.logo_url)
            raise
        await self.db.refresh(org)
        await self.db.refresh(membership)
        return to_organization_response(org, membership)

    async def upload_organization_logo(
        self,
        ctx: OrgContext,
        image: ValidatedImage,
    ) -> OrganizationResponse:
        storage = LocalMediaStorageService()
        old_logo = ctx.organization.logo_url
        new_logo = storage.save_organization_logo(ctx.organization.id, image)
        ctx.organization.logo_url = new_logo
        await self.audit.record_organization_event(
            organization_id=ctx.organization.id,
            actor_id=ctx.auth.user.id,
            event_type=OrganizationAuditEventType.ORGANIZATION_UPDATED,
            resource_type="organization",
            resource_id=ctx.organization.id,
            metadata={"updated_fields": ["logo_url"]},
        )
        try:
            await self.db.commit()
        except Exception:
            storage.delete_file(new_logo)
            raise
        if old_logo and old_logo != new_logo:
            storage.delete_file(old_logo)
        await self.db.refresh(ctx.organization)
        await self.db.refresh(ctx.membership)
        return to_organization_response(ctx.organization, ctx.membership)

    async def remove_organization_logo(self, ctx: OrgContext) -> OrganizationResponse:
        old_logo = ctx.organization.logo_url
        if old_logo:
            ctx.organization.logo_url = None
            await self.audit.record_organization_event(
                organization_id=ctx.organization.id,
                actor_id=ctx.auth.user.id,
                event_type=OrganizationAuditEventType.ORGANIZATION_UPDATED,
                resource_type="organization",
                resource_id=ctx.organization.id,
                metadata={"updated_fields": ["logo_url"]},
            )
            await self.db.commit()
            LocalMediaStorageService().delete_file(old_logo)
            await self.db.refresh(ctx.organization)
            await self.db.refresh(ctx.membership)
        return to_organization_response(ctx.organization, ctx.membership)

    def get_organization_logo_path(self, ctx: OrgContext) -> Path:
        file_path = LocalMediaStorageService().get_file_path(ctx.organization.logo_url)
        if file_path is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization logo not found.",
            )
        return file_path

    async def list_user_organizations(self, user: User) -> list[OrganizationResponse]:
        rows = await self.repo.list_for_user(user.id)
        return [to_organization_response(org, membership) for org, membership in rows]

    async def update_organization(
        self,
        ctx: OrgContext,
        payload: OrganizationUpdateRequest,
    ) -> OrganizationResponse:
        org = ctx.organization
        previous_status = org.status
        if (
            payload.status is not None
            and payload.status != previous_status
            and ctx.membership.role != MembershipRole.OWNER
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the Organization Owner can archive or restore a workspace.",
            )
        updated_fields: list[str] = []

        for field in (
            "name",
            "organization_type",
            "industry",
            "description",
            "logo_url",
            "website_url",
            "timezone",
            "status",
        ):
            value = getattr(payload, field)
            if value is not None or field in payload.model_fields_set:
                if getattr(org, field) != value:
                    setattr(org, field, value)
                    updated_fields.append(field)

        if updated_fields:
            await self.audit.record_organization_event(
                organization_id=org.id,
                actor_id=ctx.auth.user.id,
                event_type=OrganizationAuditEventType.ORGANIZATION_UPDATED,
                resource_type="organization",
                resource_id=org.id,
                metadata={"updated_fields": updated_fields},
            )
            if (
                previous_status != OrganizationStatus.ARCHIVED
                and org.status == OrganizationStatus.ARCHIVED
            ):
                await self.audit.record_organization_event(
                    organization_id=org.id,
                    actor_id=ctx.auth.user.id,
                    event_type=OrganizationAuditEventType.ORGANIZATION_ARCHIVED,
                    resource_type="organization",
                    resource_id=org.id,
                )

        await self.db.commit()
        await self.db.refresh(org)
        return to_organization_response(org, ctx.membership)

    async def list_members(
        self,
        ctx: OrgContext,
        *,
        search: str | None = None,
        role_filter: MembershipRole | None = None,
        member_type: MemberClassification | None = None,
        status_filter: MembershipStatus | None = None,
    ) -> list[MembershipResponse]:
        roles = None
        if ctx.membership.role == MembershipRole.ADMIN:
            roles = (MembershipRole.MEMBER,)
            if role_filter is not None and role_filter != MembershipRole.MEMBER:
                return []
        memberships = await self.repo.list_memberships_in_org(
            ctx.organization.id,
            roles=roles,
            role_filter=role_filter,
            member_type=member_type,
            status_filter=status_filter,
            search=search,
        )
        counts = await self.perm_repo.get_permission_counts_by_membership(
            [m.id for m in memberships]
        )
        return [
            to_membership_response(m, permission_count=counts.get(m.id, 0))
            for m in memberships
        ]

    async def list_members_paginated(
        self,
        ctx: OrgContext,
        *,
        search: str | None = None,
        role_filter: MembershipRole | None = None,
        member_type: MemberClassification | None = None,
        status_filter: MembershipStatus | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedMembersResponse:
        roles = None
        if ctx.membership.role == MembershipRole.ADMIN:
            roles = (MembershipRole.MEMBER,)

        summary_dict = await self.repo.get_membership_summary(
            ctx.organization.id,
            roles=roles,
        )

        if ctx.membership.role == MembershipRole.ADMIN and role_filter not in (
            None,
            MembershipRole.MEMBER,
        ):
            return PaginatedMembersResponse(
                items=[],
                total=0,
                page=page,
                page_size=page_size,
                total_pages=1,
                summary=MembershipSummaryStats(**summary_dict),
            )

        total = await self.repo.count_memberships_in_org(
            ctx.organization.id,
            roles=roles,
            role_filter=role_filter,
            member_type=member_type,
            status_filter=status_filter,
            search=search,
        )
        memberships = await self.repo.list_memberships_in_org(
            ctx.organization.id,
            roles=roles,
            role_filter=role_filter,
            member_type=member_type,
            status_filter=status_filter,
            search=search,
            page=page,
            page_size=page_size,
        )
        counts = await self.perm_repo.get_permission_counts_by_membership(
            [m.id for m in memberships]
        )
        total_pages = max(1, math.ceil(total / page_size)) if total else 1
        return PaginatedMembersResponse(
            items=[
                to_membership_response(m, permission_count=counts.get(m.id, 0))
                for m in memberships
            ],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            summary=MembershipSummaryStats(**summary_dict),
        )

    async def get_member_detail(
        self,
        ctx: OrgContext,
        membership_id: uuid.UUID,
    ) -> MembershipResponse:
        target = await self.repo.get_membership_by_id_in_org(ctx.organization.id, membership_id)
        if target is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Membership not found.",
            )
        if ctx.membership.role == MembershipRole.ADMIN and target.role != MembershipRole.MEMBER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Administrators can only view ordinary members.",
            )
        counts = await self.perm_repo.get_permission_counts_by_membership([target.id])
        return to_membership_response(target, permission_count=counts.get(target.id, 0))

    async def update_member(
        self,
        ctx: OrgContext,
        membership_id: uuid.UUID,
        payload: MembershipUpdateRequest,
    ) -> MembershipResponse:
        target = await self.repo.get_membership_by_id_in_org(ctx.organization.id, membership_id)
        if target is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Membership not found.",
            )
        if target.role == MembershipRole.OWNER and target.user_id != ctx.auth.user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Owner membership cannot be modified by another user.",
            )
        if ctx.membership.role == MembershipRole.ADMIN and target.role != MembershipRole.MEMBER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Administrators can only update ordinary members.",
            )

        old_type = str(target.member_type) if target.member_type else None
        new_type = str(payload.member_type) if payload.member_type else None
        if old_type != new_type:
            target.member_type = payload.member_type
            await self.audit.record_organization_event(
                organization_id=ctx.organization.id,
                actor_id=ctx.auth.user.id,
                actor_membership_id=ctx.membership.id,
                actor_role_at_event=str(ctx.membership.role),
                actor_name_snapshot=ctx.auth.user.full_name,
                actor_email_snapshot=ctx.auth.user.email,
                event_type=OrganizationAuditEventType.MEMBER_UPDATED,
                resource_type="membership",
                resource_id=target.id,
                target_user_id=target.user_id,
                old_values={"member_type": old_type},
                new_values={"member_type": new_type},
                metadata={"target_user_email": target.user.email},
            )
            await self.db.commit()
            await self.db.refresh(target)

        counts = await self.perm_repo.get_permission_counts_by_membership([target.id])
        return to_membership_response(target, permission_count=counts.get(target.id, 0))

    async def update_member_status(
        self,
        ctx: OrgContext,
        membership_id: uuid.UUID,
        new_status: MembershipStatus,
    ) -> MembershipResponse:
        target = await self.repo.get_membership_by_id_in_org(ctx.organization.id, membership_id)
        if target is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Membership not found.",
            )

        if target.user_id == ctx.auth.user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot modify your own membership status.",
            )

        if target.role == MembershipRole.OWNER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Owner membership cannot be suspended or modified.",
            )

        if ctx.membership.role == MembershipRole.ADMIN and target.role != MembershipRole.MEMBER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Administrators can only manage ordinary members.",
            )

        if target.status == new_status:
            return to_membership_response(target)

        old_status = str(target.status)
        target.status = new_status
        event_type = (
            OrganizationAuditEventType.MEMBER_SUSPENDED
            if new_status == MembershipStatus.SUSPENDED
            else OrganizationAuditEventType.MEMBER_REACTIVATED
        )
        await self.audit.record_organization_event(
            organization_id=ctx.organization.id,
            actor_id=ctx.auth.user.id,
            actor_membership_id=ctx.membership.id,
            actor_role_at_event=str(ctx.membership.role),
            actor_name_snapshot=ctx.auth.user.full_name,
            actor_email_snapshot=ctx.auth.user.email,
            event_type=event_type,
            resource_type="membership",
            resource_id=target.id,
            target_user_id=target.user_id,
            old_values={"status": old_status},
            new_values={"status": str(new_status)},
            metadata={"target_user_email": target.user.email, "role": str(target.role)},
        )
        await self.db.commit()
        await invalidate_membership_permission_cache(ctx.organization.id, target.id)
        if new_status == MembershipStatus.SUSPENDED:
            await notify_safely(
                self.db,
                organization_id=ctx.organization.id,
                recipient_user_ids=[target.user_id],
                actor_user_id=ctx.auth.user.id,
                event_id=f"team:membership_suspended:{target.id}:{uuid.uuid4()}",
                notification_type=NotificationType.MEMBERSHIP_DEACTIVATED,
                category=NotificationCategory.TEAM_MANAGEMENT,
                severity=NotificationSeverity.WARNING,
                title="Workspace membership suspended",
                message=f"Your membership in {ctx.organization.name} was suspended.",
                resource_type="organization",
                resource_id=str(ctx.organization.id),
                skip_org_membership_check=True,
                commit_and_broadcast=True,
            )
        await self.db.refresh(target)
        counts = await self.perm_repo.get_permission_counts_by_membership([target.id])
        return to_membership_response(target, permission_count=counts.get(target.id, 0))

    async def remove_member(self, ctx: OrgContext, membership_id: uuid.UUID) -> None:
        target = await self.repo.get_membership_by_id_in_org(ctx.organization.id, membership_id)
        if target is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Membership not found.",
            )

        if target.user_id == ctx.auth.user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot remove your own membership.",
            )

        if target.role == MembershipRole.OWNER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Owner membership cannot be removed.",
            )

        if ctx.membership.role == MembershipRole.ADMIN and target.role != MembershipRole.MEMBER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Administrators can only remove ordinary members.",
            )

        if target.status == MembershipStatus.REMOVED:
            return

        old_status = str(target.status)
        target.status = MembershipStatus.REMOVED
        await self.db.execute(
            delete(MembershipPermission).where(MembershipPermission.membership_id == target.id)
        )
        await self.db.execute(
            delete(SocialAccountAssignment).where(
                SocialAccountAssignment.organization_id == ctx.organization.id,
                SocialAccountAssignment.membership_id == target.id,
            )
        )
        await self.audit.record_organization_event(
            organization_id=ctx.organization.id,
            actor_id=ctx.auth.user.id,
            actor_membership_id=ctx.membership.id,
            actor_role_at_event=str(ctx.membership.role),
            actor_name_snapshot=ctx.auth.user.full_name,
            actor_email_snapshot=ctx.auth.user.email,
            event_type=OrganizationAuditEventType.MEMBER_REMOVED,
            resource_type="membership",
            resource_id=target.id,
            target_user_id=target.user_id,
            old_values={"status": old_status},
            new_values={"status": str(MembershipStatus.REMOVED)},
            metadata={"target_user_email": target.user.email, "role": str(target.role)},
        )
        await self.db.commit()
        await invalidate_membership_permission_cache(ctx.organization.id, target.id)
        await notify_safely(
            self.db,
            organization_id=ctx.organization.id,
            recipient_user_ids=[target.user_id],
            actor_user_id=ctx.auth.user.id,
            event_id=f"team:membership_removed:{target.id}:{uuid.uuid4()}",
            notification_type=NotificationType.MEMBERSHIP_DEACTIVATED,
            category=NotificationCategory.TEAM_MANAGEMENT,
            severity=NotificationSeverity.WARNING,
            title="Workspace membership removed",
            message=f"Your membership in {ctx.organization.name} was removed.",
            resource_type="organization",
            resource_id=str(ctx.organization.id),
            skip_org_membership_check=True,
            commit_and_broadcast=True,
        )


    async def provision_member(
        self,
        ctx: OrgContext,
        payload: MemberProvisionRequest,
    ) -> MembershipResponse:
        """Directly provision a new user (email + password) or add an existing user to the organization."""
        if ctx.organization.status != OrganizationStatus.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot add users to an archived organization.",
            )

        rate_result = await check_rate_limit(
            f"rl:member:create:{ctx.auth.user.id}:{ctx.organization.id}",
            self.settings.MEMBER_CREATE_RATE_LIMIT,
            self.settings.MEMBER_CREATE_RATE_LIMIT_WINDOW_SECONDS,
        )
        if not rate_result.allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many user creation requests. Please try again later.",
                headers={"Retry-After": str(rate_result.retry_after)},
            )

        if ctx.membership.role == MembershipRole.ADMIN and payload.role != MembershipRole.MEMBER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Administrators can only create ordinary members.",
            )

        # Resolve and validate initial permissions before creating user/membership
        if payload.permission_keys is not None or payload.template_id is not None:
            validated_perms = await self.perm_service.validate_requested_permissions(
                actor=ctx.membership,
                target_role=payload.role,
                requested_keys=payload.permission_keys or [],
                template_id=payload.template_id,
            )
        else:
            default_slug = None
            if payload.role == MembershipRole.ADMIN:
                default_slug = "admin"
            elif payload.member_type is not None:
                default_slug = payload.member_type.value.lower()

            resolved_keys: list[str] = ["audit.self.view", "organization.view"]
            if default_slug:
                tmpl = await self.perm_repo.get_template_by_slug(default_slug)
                if tmpl is None:
                    await seed_permissions_and_templates(self.db)
                    tmpl = await self.perm_repo.get_template_by_slug(default_slug)
                if tmpl is not None:
                    tmpl_keys = [
                        tp.permission.permission_key
                        for tp in tmpl.template_permissions
                        if tp.permission is not None and tp.permission.is_active
                    ]
                    if ctx.membership.role == MembershipRole.OWNER:
                        resolved_keys = sorted(tmpl_keys)
                    else:
                        actor_effective = await self.perm_service.get_effective_permissions(
                            ctx.membership, authoritative=True
                        )
                        resolved_keys = sorted(k for k in tmpl_keys if k in actor_effective)
            validated_perms = await self.perm_repo.get_permissions_by_keys(
                resolved_keys, active_only=True
            )

        normalized_email = normalize_email(str(payload.email))
        existing_user = await self.users.get_by_email(normalized_email)
        created_new_user = False

        if existing_user is not None:
            existing_membership = await self.repo.get_membership(
                ctx.organization.id, existing_user.id
            )
            if existing_membership is not None:
                if existing_membership.status == MembershipStatus.ACTIVE:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="This user is already an active member of the organization.",
                    )
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="This user has an existing suspended or removed membership. Restore their membership instead.",
                )
            target_user = existing_user
        else:
            if not payload.password:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Password and confirmation are required when creating a new user.",
                )
            target_user = await self.users.create(
                full_name=payload.full_name,
                email=normalized_email,
                password_hash=hash_password(payload.password),
            )
            created_new_user = True

        membership = await self.repo.create_membership(
            organization_id=ctx.organization.id,
            user_id=target_user.id,
            role=payload.role,
            member_type=payload.member_type,
            invited_by=ctx.auth.user.id,
        )

        assigned_keys = sorted(p.permission_key for p in validated_perms)
        if validated_perms:
            await self.perm_repo.replace_membership_permissions(
                membership_id=membership.id,
                permissions=validated_perms,
                granted_by=ctx.auth.user.id,
            )

        create_event = (
            OrganizationAuditEventType.ADMIN_CREATED
            if payload.role == MembershipRole.ADMIN
            else OrganizationAuditEventType.MEMBER_CREATED
        )
        await self.audit.record_organization_event(
            organization_id=ctx.organization.id,
            actor_id=ctx.auth.user.id,
            actor_membership_id=ctx.membership.id,
            actor_role_at_event=str(ctx.membership.role),
            actor_name_snapshot=ctx.auth.user.full_name,
            actor_email_snapshot=ctx.auth.user.email,
            event_type=create_event,
            resource_type="membership",
            resource_id=membership.id,
            target_user_id=target_user.id,
            new_values={
                "role": str(membership.role),
                "member_type": str(membership.member_type) if membership.member_type else None,
                "permissions": assigned_keys,
            },
            metadata={
                "target_user_email": target_user.email,
                "created_new_user": created_new_user,
                "template_id": str(payload.template_id) if payload.template_id else None,
            },
        )
        if assigned_keys:
            await self.audit.record_organization_event(
                organization_id=ctx.organization.id,
                actor_id=ctx.auth.user.id,
                actor_membership_id=ctx.membership.id,
                actor_role_at_event=str(ctx.membership.role),
                actor_name_snapshot=ctx.auth.user.full_name,
                actor_email_snapshot=ctx.auth.user.email,
                event_type=OrganizationAuditEventType.PERMISSIONS_ASSIGNED,
                resource_type="membership_permissions",
                resource_id=membership.id,
                target_user_id=target_user.id,
                new_values={"permissions": assigned_keys},
                metadata={"source": "direct_provisioning"},
            )

        await self.db.commit()
        await self.db.refresh(membership)
        await notify_safely(
            self.db,
            organization_id=ctx.organization.id,
            recipient_user_ids=[target_user.id],
            actor_user_id=ctx.auth.user.id,
            event_id=f"team:membership_created:{membership.id}",
            notification_type=NotificationType.WORKSPACE_MEMBERSHIP_CREATED,
            category=NotificationCategory.TEAM_MANAGEMENT,
            severity=NotificationSeverity.INFO,
            title="Added to workspace",
            message=f"You were added to {ctx.organization.name} as {str(membership.role).title()}.",
            resource_type="organization",
            resource_id=str(ctx.organization.id),
            commit_and_broadcast=True,
        )
        return to_membership_response(
            membership,
            user=target_user,
            permission_count=len(assigned_keys),
        )
