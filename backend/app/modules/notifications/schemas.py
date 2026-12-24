from datetime import datetime
from typing import Any
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.modules.notifications.models import NotificationCategory, NotificationSeverity


class NotificationResponse(BaseModel):
    """Serialized notification item returned to clients."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: uuid.UUID
    organization_id: uuid.UUID | None
    recipient_user_id: uuid.UUID
    actor_user_id: uuid.UUID | None
    event_id: str
    notification_type: str
    category: NotificationCategory
    severity: NotificationSeverity
    title: str
    message: str
    resource_type: str | None
    resource_id: str | None
    action_type: str | None
    metadata: dict[str, Any] = Field(validation_alias="event_metadata")
    is_read: bool
    read_at: datetime | None
    created_at: datetime
    expires_at: datetime


class NotificationListResponse(BaseModel):
    """Paginated notification list response."""

    items: list[NotificationResponse]
    total: int
    unread_count: int
    limit: int
    offset: int
    has_more: bool


class UnreadCountResponse(BaseModel):
    """Unread notification count response."""

    organization_id: uuid.UUID | None = None
    unread_count: int


class BulkReadStatusRequest(BaseModel):
    """Bulk mark notifications as read or unread."""

    notification_ids: list[uuid.UUID] = Field(min_length=1, max_length=200)
    is_read: bool


class BulkReadStatusResponse(BaseModel):
    """Result of a bulk read-state update."""

    updated_count: int
    unread_count: int


class MarkAllReadResponse(BaseModel):
    """Result of marking all notifications as read."""

    updated_count: int
    unread_count: int


class NotificationPreferenceItem(BaseModel):
    """Single category notification preference."""

    category: NotificationCategory
    is_enabled: bool
    sound_enabled: bool
    is_required: bool = False
    updated_at: datetime | None = None


class NotificationPreferencesResponse(BaseModel):
    """Full notification preferences response for a user/organization."""

    organization_id: uuid.UUID | None = None
    sound_enabled: bool = False
    preferences: list[NotificationPreferenceItem]


class NotificationPreferenceUpdateItem(BaseModel):
    """Update item for a category preference."""

    category: NotificationCategory
    is_enabled: bool
    sound_enabled: bool | None = None


class NotificationPreferencesUpdateRequest(BaseModel):
    """Request to update notification preferences or restore defaults."""

    organization_id: uuid.UUID | None = None
    sound_enabled: bool | None = None
    restore_defaults: bool = False
    preferences: list[NotificationPreferenceUpdateItem] = Field(default_factory=list)


class ReminderPreferencesResponse(BaseModel):
    """Automated reminder preferences for a user/organization."""

    organization_id: uuid.UUID | None = None
    scheduled_post_enabled: bool
    scheduled_post_minutes_before: int
    pending_approval_enabled: bool
    pending_approval_hours_after: int
    campaign_deadline_enabled: bool
    campaign_deadline_hours_before: int
    updated_at: datetime | None = None


class ReminderPreferencesUpdateRequest(BaseModel):
    """Update automated reminder preferences."""

    organization_id: uuid.UUID | None = None
    restore_defaults: bool = False
    scheduled_post_enabled: bool | None = None
    scheduled_post_minutes_before: int | None = Field(default=None, ge=5, le=1440)
    pending_approval_enabled: bool | None = None
    pending_approval_hours_after: int | None = Field(default=None, ge=1, le=168)
    campaign_deadline_enabled: bool | None = None
    campaign_deadline_hours_before: int | None = Field(default=None, ge=1, le=168)
