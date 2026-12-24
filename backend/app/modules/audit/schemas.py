from datetime import datetime
from typing import Any
import uuid

from pydantic import BaseModel


class AuditLogResponse(BaseModel):
    """Organization-scoped audit log entry."""

    id: uuid.UUID
    organization_id: uuid.UUID
    actor_user_id: uuid.UUID | None = None
    actor_membership_id: uuid.UUID | None = None
    actor_role_at_event: str | None = None
    actor_name: str | None = None
    actor_email: str | None = None
    action: str
    resource_type: str
    resource_id: str | None = None
    target_user_id: uuid.UUID | None = None
    outcome: str
    old_values: dict[str, Any]
    new_values: dict[str, Any]
    metadata: dict[str, Any]
    request_id: str | None = None
    created_at: datetime


class PaginatedAuditLogsResponse(BaseModel):
    """Paginated audit log list with filter metadata."""

    items: list[AuditLogResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
