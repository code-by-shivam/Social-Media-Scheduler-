import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.organizations.models import MemberClassification, Membership, MembershipRole
from app.modules.permissions.models import (
    MembershipPermission,
    Permission,
    PermissionTemplate,
    TemplatePermission,
)


class PermissionRepository:
    """Data-access layer for permissions, templates, and membership permission assignments."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_catalog(self, *, active_only: bool = True) -> list[Permission]:
        stmt = select(Permission).order_by(Permission.category.asc(), Permission.permission_key.asc())
        if active_only:
            stmt = stmt.where(Permission.is_active.is_(True))
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_permissions_by_keys(
        self,
        keys: list[str] | set[str],
        *,
        active_only: bool = True,
    ) -> list[Permission]:
        if not keys:
            return []
        stmt = select(Permission).where(Permission.permission_key.in_(list(keys)))
        if active_only:
            stmt = stmt.where(Permission.is_active.is_(True))
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def list_templates(
        self,
        *,
        role: MembershipRole | None = None,
        member_type: MemberClassification | None = None,
    ) -> list[PermissionTemplate]:
        stmt = (
            select(PermissionTemplate)
            .options(
                selectinload(PermissionTemplate.template_permissions).selectinload(
                    TemplatePermission.permission
                )
            )
            .order_by(PermissionTemplate.applicable_role.asc(), PermissionTemplate.name.asc())
        )
        if role is not None:
            stmt = stmt.where(PermissionTemplate.applicable_role == role)
        if member_type is not None:
            stmt = stmt.where(PermissionTemplate.applicable_member_type == member_type)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_template_by_id(self, template_id: uuid.UUID) -> PermissionTemplate | None:
        stmt = (
            select(PermissionTemplate)
            .options(
                selectinload(PermissionTemplate.template_permissions).selectinload(
                    TemplatePermission.permission
                )
            )
            .where(PermissionTemplate.id == template_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_template_by_slug(self, slug: str) -> PermissionTemplate | None:
        stmt = (
            select(PermissionTemplate)
            .options(
                selectinload(PermissionTemplate.template_permissions).selectinload(
                    TemplatePermission.permission
                )
            )
            .where(PermissionTemplate.slug == slug)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_membership_permission_keys(self, membership_id: uuid.UUID) -> list[str]:
        stmt = (
            select(Permission.permission_key)
            .join(MembershipPermission, MembershipPermission.permission_id == Permission.id)
            .where(
                MembershipPermission.membership_id == membership_id,
                Permission.is_active.is_(True),
            )
            .order_by(Permission.permission_key.asc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_membership_for_update(
        self,
        organization_id: uuid.UUID,
        membership_id: uuid.UUID,
    ) -> Membership | None:
        """Lock the target membership row to prevent concurrent permission modifications."""
        stmt = (
            select(Membership)
            .options(selectinload(Membership.user))
            .where(
                Membership.id == membership_id,
                Membership.organization_id == organization_id,
            )
            .with_for_update()
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def replace_membership_permissions(
        self,
        *,
        membership_id: uuid.UUID,
        permissions: list[Permission],
        granted_by: uuid.UUID | None,
    ) -> None:
        await self.db.execute(
            delete(MembershipPermission).where(
                MembershipPermission.membership_id == membership_id
            )
        )
        for perm in permissions:
            self.db.add(
                MembershipPermission(
                    membership_id=membership_id,
                    permission_id=perm.id,
                    granted_by=granted_by,
                )
            )
        await self.db.flush()

    async def get_permission_counts_by_membership(
        self,
        membership_ids: list[uuid.UUID],
    ) -> dict[uuid.UUID, int]:
        if not membership_ids:
            return {}
        from sqlalchemy import func

        stmt = (
            select(
                MembershipPermission.membership_id,
                func.count(MembershipPermission.id),
            )
            .join(Permission, Permission.id == MembershipPermission.permission_id)
            .where(
                MembershipPermission.membership_id.in_(membership_ids),
                Permission.is_active.is_(True),
            )
            .group_by(MembershipPermission.membership_id)
        )
        result = await self.db.execute(stmt)
        return {row[0]: int(row[1]) for row in result.all()}
