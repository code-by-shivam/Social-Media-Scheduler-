from datetime import date, datetime, time
import uuid

from pydantic import BaseModel, Field

from app.modules.posts.models import ApprovalStatus, PostStatus
from app.modules.publishing.models import (
    PublishingJobStatus,
    PublishingTargetStatus,
    PublishingTriggerType,
    RecurrenceFrequency,
    RecurrenceStatus,
)
from app.modules.social_accounts.models import SocialPlatform


class CalendarTargetItem(BaseModel):
    target_id: uuid.UUID | None = None
    social_account_id: uuid.UUID
    account_name: str
    username: str | None = None
    platform: SocialPlatform
    status: PublishingTargetStatus | str
    external_post_url: str | None = None
    sanitized_error_message: str | None = None
    completed_at: datetime | None = None


class CalendarEventItem(BaseModel):
    event_id: str
    job_id: uuid.UUID | None = None
    post_id: uuid.UUID
    recurring_rule_id: uuid.UUID | None = None
    is_preview: bool = False
    is_recurring: bool = False
    recurrence_frequency: RecurrenceFrequency | None = None
    recurrence_status: RecurrenceStatus | None = None
    title: str
    caption_preview: str
    full_caption: str
    link_url: str | None = None
    media_thumbnails: list[str] = Field(default_factory=list)
    scheduled_for: datetime
    published_at: datetime | None = None
    organization_timezone: str
    local_date: str
    local_time: str
    status: str
    approval_status: ApprovalStatus
    trigger_type: PublishingTriggerType | None = None
    author_id: uuid.UUID | None = None
    author_name: str | None = None
    platforms: list[SocialPlatform] = Field(default_factory=list)
    target_count: int = 0
    targets: list[CalendarTargetItem] = Field(default_factory=list)
    can_reschedule: bool = False
    can_cancel: bool = False


class CalendarEventsResponse(BaseModel):
    start: datetime
    end: datetime
    organization_timezone: str
    events: list[CalendarEventItem]
    total_events: int


class CalendarSummaryResponse(BaseModel):
    start: datetime
    end: datetime
    organization_timezone: str
    total: int = 0
    scheduled: int = 0
    published: int = 0
    pending_approval: int = 0
    failed: int = 0
    drafts: int = 0
    recurring: int = 0


class UnscheduledDraftItem(BaseModel):
    post_id: uuid.UUID
    title: str | None = None
    caption_preview: str
    media_thumbnails: list[str] = Field(default_factory=list)
    platforms: list[SocialPlatform] = Field(default_factory=list)
    target_account_ids: list[uuid.UUID] = Field(default_factory=list)
    author_id: uuid.UUID | None = None
    author_name: str | None = None
    status: PostStatus
    approval_status: ApprovalStatus
    updated_at: datetime


class UnscheduledDraftsResponse(BaseModel):
    items: list[UnscheduledDraftItem]
    total: int
    page: int
    page_size: int


class ConflictCheckRequest(BaseModel):
    social_account_ids: list[uuid.UUID] = Field(min_length=1)
    scheduled_date: date
    scheduled_time: time
    exclude_job_id: uuid.UUID | None = None
    window_minutes: int = Field(default=15, ge=0, le=120)


class ConflictItem(BaseModel):
    conflicting_job_id: uuid.UUID
    post_id: uuid.UUID
    post_title: str
    social_account_id: uuid.UUID
    account_name: str
    platform: SocialPlatform
    scheduled_for: datetime
    status: PublishingJobStatus


class ConflictCheckResponse(BaseModel):
    has_conflicts: bool
    requested_utc: datetime
    local_iso: str
    organization_timezone: str
    affected_accounts: list[str] = Field(default_factory=list)
    overlapping_count: int = 0
    conflicts: list[ConflictItem] = Field(default_factory=list)
    queue_notice: str = (
        "Overlapping publications targeting the same social account will be processed "
        "sequentially by the account-wise publishing queue."
    )


class ConflictAckRequest(BaseModel):
    job_id: uuid.UUID | None = None
    post_id: uuid.UUID | None = None
    requested_utc: datetime
    overlapping_count: int = 0
