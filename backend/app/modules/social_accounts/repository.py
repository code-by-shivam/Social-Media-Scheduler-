from datetime import datetime, timezone
import uuid

from sqlalchemy import Select, delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.audit.models import OrganizationAuditEvent
from app.modules.organizations.models import Membership, MembershipStatus
from app.modules.social_accounts.models import (
    ConnectionAttemptStatus,
    SocialAccount,
    SocialAccountAssignment,
    SocialAccountConnectionAttempt,
    SocialAccountStatus,
    SocialPlatform,
)


class SocialAccountRepository:
    """Data access layer for organization-scoped social accounts and assignments."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_account_by_id(
        self,
        organization_id: uuid.UUID,
        account_id: uuid.UUID,
        *,
        include_assignments: bool = False,
    ) -> SocialAccount | None:
        stmt = select(SocialAccount).where(
            SocialAccount.id == account_id,
            SocialAccount.organization_id == organization_id,
        )
        if include_assignments:
            stmt = stmt.options(
                selectinload(SocialAccount.assignments).selectinload(
                    SocialAccountAssignment.membership
                ).selectinload(Membership.user)
            )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def get_active_by_target(
        self,
        organization_id: uuid.UUID,
        platform: SocialPlatform,
        platform_account_id: str,
    ) -> SocialAccount | None:
        stmt = select(SocialAccount).where(
            SocialAccount.organization_id == organization_id,
            SocialAccount.platform == platform,
            SocialAccount.platform_account_id == platform_account_id,
            SocialAccount.status != SocialAccountStatus.DISCONNECTED,
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def count_active_by_connected_account_id(
        self,
        organization_id: uuid.UUID,
        connected_account_id: str,
        *,
        exclude_account_id: uuid.UUID | None = None,
    ) -> int:
        stmt = select(func.count(SocialAccount.id)).where(
            SocialAccount.organization_id == organization_id,
            SocialAccount.connected_account_id == connected_account_id,
            SocialAccount.status != SocialAccountStatus.DISCONNECTED,
        )
        if exclude_account_id is not None:
            stmt = stmt.where(SocialAccount.id != exclude_account_id)
        return int((await self.db.execute(stmt)).scalar_one() or 0)

    def _base_scoped_query(
        self,
        organization_id: uuid.UUID,
        *,
        assigned_membership_id: uuid.UUID | None = None,
    ) -> Select[tuple[SocialAccount]]:
        stmt = select(SocialAccount).where(SocialAccount.organization_id == organization_id)
        if assigned_membership_id is not None:
            stmt = stmt.join(
                SocialAccountAssignment,
                SocialAccountAssignment.social_account_id == SocialAccount.id,
            ).where(
                SocialAccountAssignment.organization_id == organization_id,
                SocialAccountAssignment.membership_id == assigned_membership_id,
            )
        return stmt

    async def list_accounts(
        self,
        organization_id: uuid.UUID,
        *,
        assigned_membership_id: uuid.UUID | None = None,
        search: str | None = None,
        platform: SocialPlatform | None = None,
        status_filter: SocialAccountStatus | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[SocialAccount], int]:
        stmt = self._base_scoped_query(
            organization_id,
            assigned_membership_id=assigned_membership_id,
        )
        if search:
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    SocialAccount.account_name.ilike(term),
                    SocialAccount.username.ilike(term),
                )
            )
        if platform is not None:
            stmt = stmt.where(SocialAccount.platform == platform)
        if status_filter is not None:
            stmt = stmt.where(SocialAccount.status == status_filter)

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = int((await self.db.execute(count_stmt)).scalar_one() or 0)

        stmt = (
            stmt.options(selectinload(SocialAccount.assignments))
            .order_by(SocialAccount.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        rows = list((await self.db.execute(stmt)).scalars().all())
        return rows, total

    async def get_summary_counts(
        self,
        organization_id: uuid.UUID,
        *,
        assigned_membership_id: uuid.UUID | None = None,
    ) -> dict[str, int]:
        stmt = self._base_scoped_query(
            organization_id,
            assigned_membership_id=assigned_membership_id,
        )
        rows = list((await self.db.execute(stmt)).scalars().all())
        connected = sum(1 for r in rows if r.status == SocialAccountStatus.CONNECTED)
        needs_attention = sum(
            1
            for r in rows
            if r.status
            in (
                SocialAccountStatus.PENDING,
                SocialAccountStatus.RECONNECT_REQUIRED,
                SocialAccountStatus.FAILED,
                SocialAccountStatus.CONFIGURATION_REQUIRED,
            )
        )
        disconnected = sum(1 for r in rows if r.status == SocialAccountStatus.DISCONNECTED)
        platforms = {r.platform for r in rows if r.status != SocialAccountStatus.DISCONNECTED}
        return {
            "total_accounts": len(rows),
            "connected_accounts": connected,
            "needs_attention": needs_attention,
            "disconnected_accounts": disconnected,
            "platforms_count": len(platforms),
        }

    async def count_by_platform(
        self,
        organization_id: uuid.UUID,
        *,
        assigned_membership_id: uuid.UUID | None = None,
    ) -> dict[SocialPlatform, int]:
        stmt = self._base_scoped_query(
            organization_id,
            assigned_membership_id=assigned_membership_id,
        ).where(SocialAccount.status != SocialAccountStatus.DISCONNECTED)
        rows = list((await self.db.execute(stmt)).scalars().all())
        counts: dict[SocialPlatform, int] = {}
        for r in rows:
            counts[r.platform] = counts.get(r.platform, 0) + 1
        return counts

    async def is_assigned_to_membership(
        self,
        organization_id: uuid.UUID,
        social_account_id: uuid.UUID,
        membership_id: uuid.UUID,
    ) -> bool:
        stmt = select(SocialAccountAssignment.id).where(
            SocialAccountAssignment.organization_id == organization_id,
            SocialAccountAssignment.social_account_id == social_account_id,
            SocialAccountAssignment.membership_id == membership_id,
        )
        return (await self.db.execute(stmt)).scalar_one_or_none() is not None

    async def list_assigned_account_ids_for_membership(
        self,
        organization_id: uuid.UUID,
        membership_id: uuid.UUID,
    ) -> set[uuid.UUID]:
        stmt = select(SocialAccountAssignment.social_account_id).where(
            SocialAccountAssignment.organization_id == organization_id,
            SocialAccountAssignment.membership_id == membership_id,
        )
        return set((await self.db.execute(stmt)).scalars().all())

    async def list_active_org_memberships(
        self,
        organization_id: uuid.UUID,
    ) -> list[Membership]:
        stmt = (
            select(Membership)
            .where(
                Membership.organization_id == organization_id,
                Membership.status == MembershipStatus.ACTIVE,
            )
            .options(selectinload(Membership.user))
            .order_by(Membership.created_at.asc())
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def replace_account_assignments(
        self,
        organization_id: uuid.UUID,
        social_account_id: uuid.UUID,
        membership_ids: set[uuid.UUID],
        assigned_by: uuid.UUID,
    ) -> None:
        await self.db.execute(
            delete(SocialAccountAssignment).where(
                SocialAccountAssignment.organization_id == organization_id,
                SocialAccountAssignment.social_account_id == social_account_id,
            )
        )
        for mid in membership_ids:
            self.db.add(
                SocialAccountAssignment(
                    organization_id=organization_id,
                    social_account_id=social_account_id,
                    membership_id=mid,
                    assigned_by=assigned_by,
                )
            )
        await self.db.flush()

    async def replace_member_assignments(
        self,
        organization_id: uuid.UUID,
        membership_id: uuid.UUID,
        social_account_ids: set[uuid.UUID],
        assigned_by: uuid.UUID,
    ) -> None:
        await self.db.execute(
            delete(SocialAccountAssignment).where(
                SocialAccountAssignment.organization_id == organization_id,
                SocialAccountAssignment.membership_id == membership_id,
            )
        )
        for aid in social_account_ids:
            self.db.add(
                SocialAccountAssignment(
                    organization_id=organization_id,
                    social_account_id=aid,
                    membership_id=membership_id,
                    assigned_by=assigned_by,
                )
            )
        await self.db.flush()

    async def create_connection_attempt(
        self,
        attempt: SocialAccountConnectionAttempt,
    ) -> SocialAccountConnectionAttempt:
        self.db.add(attempt)
        await self.db.flush()
        return attempt

    async def get_connection_attempt(
        self,
        attempt_id: uuid.UUID,
        *,
        organization_id: uuid.UUID | None = None,
    ) -> SocialAccountConnectionAttempt | None:
        stmt = select(SocialAccountConnectionAttempt).where(
            SocialAccountConnectionAttempt.id == attempt_id
        )
        if organization_id is not None:
            stmt = stmt.where(
                SocialAccountConnectionAttempt.organization_id == organization_id
            )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def expire_stale_attempts(self, organization_id: uuid.UUID) -> None:
        now = datetime.now(timezone.utc)
        stmt = select(SocialAccountConnectionAttempt).where(
            SocialAccountConnectionAttempt.organization_id == organization_id,
            SocialAccountConnectionAttempt.status == ConnectionAttemptStatus.PENDING,
            SocialAccountConnectionAttempt.expires_at < now,
        )
        rows = list((await self.db.execute(stmt)).scalars().all())
        for row in rows:
            row.status = ConnectionAttemptStatus.EXPIRED
            row.sanitized_error_code = "ATTEMPT_EXPIRED"
        if rows:
            await self.db.flush()

    async def list_account_audit_events(
        self,
        organization_id: uuid.UUID,
        account_id: uuid.UUID,
        *,
        limit: int = 15,
    ) -> list[OrganizationAuditEvent]:
        stmt = (
            select(OrganizationAuditEvent)
            .where(
                OrganizationAuditEvent.organization_id == organization_id,
                OrganizationAuditEvent.resource_type == "social_account",
                OrganizationAuditEvent.resource_id == str(account_id),
            )
            .order_by(OrganizationAuditEvent.created_at.desc())
            .limit(limit)
        )
        return list((await self.db.execute(stmt)).scalars().all())
