from datetime import date, datetime, time
from typing import Any
import uuid

from pydantic import BaseModel, Field

from app.modules.publishing.models import (
    PublishingAttemptStatus,
    PublishingErrorCategory,
    PublishingJobStatus,
    PublishingTargetStatus,
    PublishingTriggerType,
    RecurrenceEndType,
    RecurrenceFrequency,
    RecurrenceStatus,
)
from app.modules.social_accounts.models import SocialPlatform


class PublishNowRequest(BaseModel):
    post_id: uuid.UUID
    social_account_ids: list[uuid.UUID] | None = None
    idempotency_key: str = Field(min_length=4, max_length=128)


class SchedulePostRequest(BaseModel):
    post_id: uuid.UUID
    scheduled_date: date
    scheduled_time: time
    social_account_ids: list[uuid.UUID] | None = None
    idempotency_key: str = Field(min_length=4, max_length=128)


class ReschedulePostRequest(BaseModel):
    scheduled_date: date
    scheduled_time: time


class RetryTargetsRequest(BaseModel):
    target_ids: list[uuid.UUID] | None = None


class PublishingAttemptResponse(BaseModel):
    id: uuid.UUID
    attempt_number: int
    worker_id: str | None
    correlation_id: str
    status: PublishingAttemptStatus
    external_post_id: str | None
    external_post_url: str | None
    error_category: PublishingErrorCategory | None
    sanitized_error_message: str | None
    retry_after_seconds: int | None
    started_at: datetime
    completed_at: datetime | None


class PublishingTargetResponse(BaseModel):
    id: uuid.UUID
    publishing_job_id: uuid.UUID
    social_account_id: uuid.UUID
    account_name: str | None = None
    username: str | None = None
    platform: SocialPlatform
    external_target_key: str
    status: PublishingTargetStatus
    attempt_count: int
    max_retries: int
    next_retry_at: datetime | None
    external_post_id: str | None
    external_post_url: str | None
    error_category: PublishingErrorCategory | None
    sanitized_error_message: str | None
    requires_reconnection: bool
    requires_verification: bool
    started_at: datetime | None
    completed_at: datetime | None
    attempts: list[PublishingAttemptResponse] = Field(default_factory=list)


class PublishingJobResponse(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    post_id: uuid.UUID
    post_title: str | None = None
    post_content_preview: str | None = None
    content_revision_id: uuid.UUID
    idempotency_key: str
    trigger_type: PublishingTriggerType
    status: PublishingJobStatus
    total_targets: int
    completed_targets: int
    failed_targets: int
    scheduled_for: datetime | None
    organization_timezone: str
    created_by: uuid.UUID | None
    started_at: datetime | None
    completed_at: datetime | None
    cancelled_at: datetime | None
    created_at: datetime
    updated_at: datetime
    targets: list[PublishingTargetResponse] = Field(default_factory=list)


class PublishingQueueSummary(BaseModel):
    scheduled: int = 0
    queued: int = 0
    publishing: int = 0
    published: int = 0
    partially_published: int = 0
    failed: int = 0


class PublishingJobListResponse(BaseModel):
    items: list[PublishingJobResponse]
    total: int
    page: int
    page_size: int
    summary: PublishingQueueSummary


class RecurringRuleCreateRequest(BaseModel):
    post_id: uuid.UUID
    frequency: RecurrenceFrequency
    interval_value: int = Field(default=1, ge=1, le=365)
    weekdays: list[int] = Field(default_factory=list)
    monthly_day: int | None = Field(default=None, ge=1, le=31)
    start_date: date
    publication_time: time
    end_type: RecurrenceEndType = RecurrenceEndType.NEVER
    end_date: date | None = None
    max_occurrences: int | None = Field(default=None, ge=1, le=500)
    social_account_ids: list[uuid.UUID] | None = None


class RecurringRuleUpdateRequest(RecurringRuleCreateRequest):
    pass


class RecurringPreviewRequest(BaseModel):
    frequency: RecurrenceFrequency
    interval_value: int = Field(default=1, ge=1, le=365)
    weekdays: list[int] = Field(default_factory=list)
    monthly_day: int | None = Field(default=None, ge=1, le=31)
    start_date: date
    publication_time: time
    end_type: RecurrenceEndType = RecurrenceEndType.NEVER
    end_date: date | None = None
    max_occurrences: int | None = Field(default=None, ge=1, le=500)
    count: int = Field(default=5, ge=1, le=20)


class RecurringPreviewItem(BaseModel):
    occurrence_index: int
    local_date: date
    local_iso: str
    utc_at: datetime
    organization_timezone: str


class RecurringRuleResponse(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    post_id: uuid.UUID
    post_title: str | None = None
    content_revision_id: uuid.UUID
    frequency: RecurrenceFrequency
    interval_value: int
    weekdays: list[int]
    monthly_day: int | None
    start_date: date
    publication_time: time
    organization_timezone: str
    end_type: RecurrenceEndType
    end_date: date | None
    max_occurrences: int | None
    occurrences_generated: int
    status: RecurrenceStatus
    next_occurrence_at: datetime | None
    target_account_ids: list[str]
    created_at: datetime
    updated_at: datetime


class PublishingHealthResponse(BaseModel):
    status: str
    outbox_pending: int
    outbox_failed: int
    queued_targets: int
    publishing_targets: int
    retry_scheduled_targets: int
    verification_required_targets: int
