from datetime import datetime
import uuid

from sqlalchemy import Select, and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.models import OrganizationAuditEvent


class AuditRepository:
    """Read-only, organization-scoped query layer for audit logs (append-only enforcement)."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    def _build_filters(
        self,
        *,
        organization_id: uuid.UUID,
        only_member_actors: bool = False,
        only_actor_user_id: uuid.UUID | None = None,
        actor_user_id: uuid.UUID | None = None,
        action: str | None = None,
        resource_type: str | None = None,
        outcome: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        search: str | None = None,
    ) -> list:
        conditions = [OrganizationAuditEvent.organization_id == organization_id]

        if only_member_actors:
            conditions.append(OrganizationAuditEvent.actor_role_at_event == "MEMBER")

        if only_actor_user_id is not None:
            conditions.append(OrganizationAuditEvent.actor_user_id == only_actor_user_id)
        elif actor_user_id is not None:
            conditions.append(OrganizationAuditEvent.actor_user_id == actor_user_id)

        if action:
            conditions.append(OrganizationAuditEvent.action == action.strip())

        if resource_type:
            conditions.append(OrganizationAuditEvent.resource_type == resource_type.strip())

        if outcome:
            conditions.append(OrganizationAuditEvent.outcome == outcome.strip().lower())

        if date_from is not None:
            conditions.append(OrganizationAuditEvent.created_at >= date_from)

        if date_to is not None:
            conditions.append(OrganizationAuditEvent.created_at <= date_to)

        if search and search.strip():
            term = f"%{search.strip()}%"
            conditions.append(
                or_(
                    OrganizationAuditEvent.action.ilike(term),
                    OrganizationAuditEvent.resource_type.ilike(term),
                    OrganizationAuditEvent.resource_id.ilike(term),
                    OrganizationAuditEvent.actor_name_snapshot.ilike(term),
                    OrganizationAuditEvent.actor_email_snapshot.ilike(term),
                )
            )

        return conditions

    async def list_organization_logs(
        self,
        *,
        organization_id: uuid.UUID,
        only_member_actors: bool = False,
        only_actor_user_id: uuid.UUID | None = None,
        actor_user_id: uuid.UUID | None = None,
        action: str | None = None,
        resource_type: str | None = None,
        outcome: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[OrganizationAuditEvent], int]:
        conditions = self._build_filters(
            organization_id=organization_id,
            only_member_actors=only_member_actors,
            only_actor_user_id=only_actor_user_id,
            actor_user_id=actor_user_id,
            action=action,
            resource_type=resource_type,
            outcome=outcome,
            date_from=date_from,
            date_to=date_to,
            search=search,
        )

        count_stmt = select(func.count(OrganizationAuditEvent.id)).where(and_(*conditions))
        total = int((await self.db.execute(count_stmt)).scalar_one())

        offset = (page - 1) * page_size
        stmt: Select = (
            select(OrganizationAuditEvent)
            .where(and_(*conditions))
            .order_by(OrganizationAuditEvent.created_at.desc())
            .offset(offset)
            .limit(page_size)
        )
        rows = list((await self.db.execute(stmt)).scalars().all())
        return rows, total

    async def list_for_export(
        self,
        *,
        organization_id: uuid.UUID,
        only_member_actors: bool = False,
        actor_user_id: uuid.UUID | None = None,
        action: str | None = None,
        resource_type: str | None = None,
        outcome: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        search: str | None = None,
        limit: int = 5000,
    ) -> list[OrganizationAuditEvent]:
        conditions = self._build_filters(
            organization_id=organization_id,
            only_member_actors=only_member_actors,
            actor_user_id=actor_user_id,
            action=action,
            resource_type=resource_type,
            outcome=outcome,
            date_from=date_from,
            date_to=date_to,
            search=search,
        )
        stmt = (
            select(OrganizationAuditEvent)
            .where(and_(*conditions))
            .order_by(OrganizationAuditEvent.created_at.desc())
            .limit(limit)
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def get_by_id_in_org(
        self,
        *,
        organization_id: uuid.UUID,
        log_id: uuid.UUID,
    ) -> OrganizationAuditEvent | None:
        stmt = select(OrganizationAuditEvent).where(
            OrganizationAuditEvent.id == log_id,
            OrganizationAuditEvent.organization_id == organization_id,
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()
