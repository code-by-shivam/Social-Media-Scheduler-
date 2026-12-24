import csv
from datetime import datetime
import io
import json
import math
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.audit.models import OrganizationAuditEvent
from app.modules.audit.repository import AuditRepository
from app.modules.audit.schemas import AuditLogResponse, PaginatedAuditLogsResponse
from app.modules.audit.service import sanitize_audit_payload
from app.modules.organizations.models import MembershipRole
from app.modules.permissions.dependencies import OrgContext, require_permission

audit_router = APIRouter(prefix="/organizations", tags=["Audit Logs"])


def _to_audit_response(entry: OrganizationAuditEvent) -> AuditLogResponse:
    return AuditLogResponse(
        id=entry.id,
        organization_id=entry.organization_id,
        actor_user_id=entry.actor_user_id,
        actor_membership_id=entry.actor_membership_id,
        actor_role_at_event=entry.actor_role_at_event,
        actor_name=entry.actor_name_snapshot,
        actor_email=entry.actor_email_snapshot,
        action=entry.action,
        resource_type=entry.resource_type,
        resource_id=entry.resource_id,
        target_user_id=entry.target_user_id,
        outcome=entry.outcome,
        old_values=sanitize_audit_payload(entry.old_values),
        new_values=sanitize_audit_payload(entry.new_values),
        metadata=sanitize_audit_payload(entry.event_metadata),
        request_id=entry.request_id,
        created_at=entry.created_at,
    )


@audit_router.get(
    "/{organization_id}/audit-logs",
    response_model=PaginatedAuditLogsResponse,
    summary="List organization audit logs",
)
async def list_audit_logs(
    search: str | None = Query(default=None, max_length=120),
    actor_user_id: uuid.UUID | None = Query(default=None),
    action: str | None = Query(default=None, max_length=64),
    resource_type: str | None = Query(default=None, max_length=64),
    outcome: str | None = Query(default=None, max_length=32),
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    ctx: OrgContext = Depends(require_permission("audit.members.view", authoritative=True)),
    db: AsyncSession = Depends(get_db),
) -> PaginatedAuditLogsResponse:
    """List organization audit logs scoped to the caller's role and visibility policy."""
    only_member_actors = ctx.membership.role != MembershipRole.OWNER
    repo = AuditRepository(db)
    rows, total = await repo.list_organization_logs(
        organization_id=ctx.organization.id,
        only_member_actors=only_member_actors,
        actor_user_id=actor_user_id,
        action=action,
        resource_type=resource_type,
        outcome=outcome,
        date_from=date_from,
        date_to=date_to,
        search=search,
        page=page,
        page_size=page_size,
    )
    total_pages = max(1, math.ceil(total / page_size)) if total else 1
    return PaginatedAuditLogsResponse(
        items=[_to_audit_response(row) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@audit_router.get(
    "/{organization_id}/audit-logs/me",
    response_model=PaginatedAuditLogsResponse,
    summary="List current user's own organization activity history",
)
async def list_my_audit_logs(
    search: str | None = Query(default=None, max_length=120),
    action: str | None = Query(default=None, max_length=64),
    resource_type: str | None = Query(default=None, max_length=64),
    outcome: str | None = Query(default=None, max_length=32),
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    ctx: OrgContext = Depends(require_permission("audit.self.view")),
    db: AsyncSession = Depends(get_db),
) -> PaginatedAuditLogsResponse:
    """List the authenticated user's own activity history within the organization."""
    repo = AuditRepository(db)
    rows, total = await repo.list_organization_logs(
        organization_id=ctx.organization.id,
        only_actor_user_id=ctx.auth.user.id,
        action=action,
        resource_type=resource_type,
        outcome=outcome,
        date_from=date_from,
        date_to=date_to,
        search=search,
        page=page,
        page_size=page_size,
    )
    total_pages = max(1, math.ceil(total / page_size)) if total else 1
    return PaginatedAuditLogsResponse(
        items=[_to_audit_response(row) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@audit_router.get(
    "/{organization_id}/audit-logs/export",
    summary="Export permitted organization audit logs as CSV",
)
async def export_audit_logs(
    search: str | None = Query(default=None, max_length=120),
    actor_user_id: uuid.UUID | None = Query(default=None),
    action: str | None = Query(default=None, max_length=64),
    resource_type: str | None = Query(default=None, max_length=64),
    outcome: str | None = Query(default=None, max_length=32),
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    ctx: OrgContext = Depends(require_permission("audit.members.export", authoritative=True)),
    db: AsyncSession = Depends(get_db),
) -> Response:
    """Export organization audit logs as CSV respecting role visibility boundaries."""
    only_member_actors = ctx.membership.role != MembershipRole.OWNER
    repo = AuditRepository(db)
    rows = await repo.list_for_export(
        organization_id=ctx.organization.id,
        only_member_actors=only_member_actors,
        actor_user_id=actor_user_id,
        action=action,
        resource_type=resource_type,
        outcome=outcome,
        date_from=date_from,
        date_to=date_to,
        search=search,
    )

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "timestamp",
            "actor_name",
            "actor_email",
            "actor_role_at_event",
            "action",
            "resource_type",
            "resource_id",
            "outcome",
            "old_values",
            "new_values",
            "metadata",
            "request_id",
        ]
    )
    for row in rows:
        writer.writerow(
            [
                row.created_at.isoformat(),
                row.actor_name_snapshot or "",
                row.actor_email_snapshot or "",
                row.actor_role_at_event or "",
                row.action,
                row.resource_type,
                row.resource_id or "",
                row.outcome,
                json.dumps(sanitize_audit_payload(row.old_values)),
                json.dumps(sanitize_audit_payload(row.new_values)),
                json.dumps(sanitize_audit_payload(row.event_metadata)),
                row.request_id or "",
            ]
        )

    filename = f"audit-logs-{ctx.organization.id}.csv"
    return Response(
        content=buffer.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


@audit_router.get(
    "/{organization_id}/audit-logs/{log_id}",
    response_model=AuditLogResponse,
    summary="Get audit log entry details",
)
async def get_audit_log_detail(
    log_id: uuid.UUID,
    ctx: OrgContext = Depends(require_permission("audit.members.view", authoritative=True)),
    db: AsyncSession = Depends(get_db),
) -> AuditLogResponse:
    """Retrieve a single audit log entry if visible to the caller's role."""
    repo = AuditRepository(db)
    entry = await repo.get_by_id_in_org(
        organization_id=ctx.organization.id,
        log_id=log_id,
    )
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audit log entry not found.",
        )

    if ctx.membership.role != MembershipRole.OWNER and entry.actor_role_at_event != "MEMBER":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view privileged audit records.",
        )

    return _to_audit_response(entry)
