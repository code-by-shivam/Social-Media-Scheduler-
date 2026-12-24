from datetime import datetime
import uuid

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.users.models import User

from app.modules.organizations.models import (
    MemberClassification,
    Membership,
    MembershipRole,
    MembershipStatus,
    Organization,
    OrganizationStatus,
    OrganizationType,
)


class OrganizationRepository:
    """Data-access layer for organizations, memberships, and invitations."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_organization(
        self,
        *,
        name: str,
        slug: str,
        organization_type: OrganizationType,
        industry: str | None,
        description: str | None,
        website_url: str | None,
        timezone: str,
        created_by: uuid.UUID,
    ) -> Organization:
        org = Organization(
            name=name,
            slug=slug,
            organization_type=organization_type,
            industry=industry,
            description=description,
            website_url=website_url,
            timezone=timezone,
            status=OrganizationStatus.ACTIVE,
            created_by=created_by,
        )
        self.db.add(org)
        await self.db.flush()
        return org

    async def get_by_id(self, organization_id: uuid.UUID) -> Organization | None:
        stmt = select(Organization).where(Organization.id == organization_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def slug_exists(self, slug: str) -> bool:
        stmt = select(Organization.id).where(Organization.slug == slug)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def list_for_user(self, user_id: uuid.UUID) -> list[tuple[Organization, Membership]]:
        stmt = (
            select(Organization, Membership)
            .join(Membership, Membership.organization_id == Organization.id)
            .where(
                Membership.user_id == user_id,
                Membership.status == MembershipStatus.ACTIVE,
            )
            .order_by(Organization.created_at.asc())
        )
        result = await self.db.execute(stmt)
        return list(result.all())

    async def get_membership(
        self,
        organization_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> Membership | None:
        stmt = (
            select(Membership)
            .options(selectinload(Membership.user))
            .where(
                Membership.organization_id == organization_id,
                Membership.user_id == user_id,
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_membership_by_id_in_org(
        self,
        organization_id: uuid.UUID,
        membership_id: uuid.UUID,
    ) -> Membership | None:
        stmt = (
            select(Membership)
            .options(selectinload(Membership.user))
            .where(
                Membership.id == membership_id,
                Membership.organization_id == organization_id,
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def create_membership(
        self,
        *,
        organization_id: uuid.UUID,
        user_id: uuid.UUID,
        role: MembershipRole,
        member_type: MemberClassification | None = None,
        invited_by: uuid.UUID | None = None,
    ) -> Membership:
        membership = Membership(
            organization_id=organization_id,
            user_id=user_id,
            role=role,
            member_type=member_type,
            status=MembershipStatus.ACTIVE,
            invited_by=invited_by,
        )
        self.db.add(membership)
        await self.db.flush()
        return membership

    async def list_memberships_in_org(
        self,
        organization_id: uuid.UUID,
        *,
        roles: tuple[MembershipRole, ...] | None = None,
        role_filter: MembershipRole | None = None,
        member_type: MemberClassification | None = None,
        status_filter: MembershipStatus | None = None,
        search: str | None = None,
        page: int | None = None,
        page_size: int | None = None,
    ) -> list[Membership]:
        stmt = (
            select(Membership)
            .join(User, User.id == Membership.user_id)
            .options(selectinload(Membership.user))
            .where(Membership.organization_id == organization_id)
            .order_by(Membership.joined_at.asc())
        )
        if roles is not None:
            stmt = stmt.where(Membership.role.in_(roles))
        if role_filter is not None:
            stmt = stmt.where(Membership.role == role_filter)
        if member_type is not None:
            stmt = stmt.where(Membership.member_type == member_type)
        if status_filter is not None:
            stmt = stmt.where(Membership.status == status_filter)
        if search and search.strip():
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    User.full_name.ilike(term),
                    User.email.ilike(term),
                )
            )
        if page is not None and page_size is not None:
            stmt = stmt.offset((page - 1) * page_size).limit(page_size)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def count_memberships_in_org(
        self,
        organization_id: uuid.UUID,
        *,
        roles: tuple[MembershipRole, ...] | None = None,
        role_filter: MembershipRole | None = None,
        member_type: MemberClassification | None = None,
        status_filter: MembershipStatus | None = None,
        search: str | None = None,
    ) -> int:
        stmt = (
            select(func.count(Membership.id))
            .join(User, User.id == Membership.user_id)
            .where(Membership.organization_id == organization_id)
        )
        if roles is not None:
            stmt = stmt.where(Membership.role.in_(roles))
        if role_filter is not None:
            stmt = stmt.where(Membership.role == role_filter)
        if member_type is not None:
            stmt = stmt.where(Membership.member_type == member_type)
        if status_filter is not None:
            stmt = stmt.where(Membership.status == status_filter)
        if search and search.strip():
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    User.full_name.ilike(term),
                    User.email.ilike(term),
                )
            )
        return int((await self.db.execute(stmt)).scalar_one())

    async def get_membership_summary(
        self,
        organization_id: uuid.UUID,
        *,
        roles: tuple[MembershipRole, ...] | None = None,
    ) -> dict[str, int]:
        base = [
            Membership.organization_id == organization_id,
            Membership.status != MembershipStatus.REMOVED,
        ]
        if roles is not None:
            base.append(Membership.role.in_(roles))

        total_stmt = select(func.count(Membership.id)).where(and_(*base))
        admins_stmt = select(func.count(Membership.id)).where(
            and_(*base, Membership.role == MembershipRole.ADMIN)
        )
        active_stmt = select(func.count(Membership.id)).where(
            and_(*base, Membership.status == MembershipStatus.ACTIVE)
        )
        suspended_stmt = select(func.count(Membership.id)).where(
            and_(*base, Membership.status == MembershipStatus.SUSPENDED)
        )
        return {
            "total_members": int((await self.db.execute(total_stmt)).scalar_one()),
            "administrators": int((await self.db.execute(admins_stmt)).scalar_one()),
            "active_members": int((await self.db.execute(active_stmt)).scalar_one()),
            "suspended_members": int((await self.db.execute(suspended_stmt)).scalar_one()),
        }

    async def count_active_owners(self, organization_id: uuid.UUID) -> int:
        stmt = select(func.count(Membership.id)).where(
            Membership.organization_id == organization_id,
            Membership.role == MembershipRole.OWNER,
            Membership.status == MembershipStatus.ACTIVE,
        )
        result = await self.db.execute(stmt)
        return int(result.scalar_one())
