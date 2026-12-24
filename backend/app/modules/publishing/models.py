from datetime import date, datetime, time
from enum import StrEnum
from typing import Any
import uuid

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Time,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.modules.social_accounts.models import SocialPlatform


class PublishingTriggerType(StrEnum):
    IMMEDIATE = "IMMEDIATE"
    SCHEDULED = "SCHEDULED"
    RECURRING = "RECURRING"
    MANUAL_RETRY = "MANUAL_RETRY"


class PublishingJobStatus(StrEnum):
    SCHEDULED = "SCHEDULED"
    QUEUED = "QUEUED"
    PUBLISHING = "PUBLISHING"
    PUBLISHED = "PUBLISHED"
    PARTIALLY_PUBLISHED = "PARTIALLY_PUBLISHED"
    RETRY_SCHEDULED = "RETRY_SCHEDULED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    VERIFICATION_REQUIRED = "VERIFICATION_REQUIRED"


class PublishingTargetStatus(StrEnum):
    SCHEDULED = "SCHEDULED"
    QUEUED = "QUEUED"
    PUBLISHING = "PUBLISHING"
    PUBLISHED = "PUBLISHED"
    RETRY_SCHEDULED = "RETRY_SCHEDULED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    VERIFICATION_REQUIRED = "VERIFICATION_REQUIRED"


class PublishingErrorCategory(StrEnum):
    RETRYABLE = "RETRYABLE"
    INVALID_CONTENT = "INVALID_CONTENT"
    UNSUPPORTED_MEDIA = "UNSUPPORTED_MEDIA"
    AUTH_REVOKED = "AUTH_REVOKED"
    PERMISSION_DENIED = "PERMISSION_DENIED"
    RATE_LIMITED = "RATE_LIMITED"
    CREDITS_EXHAUSTED = "CREDITS_EXHAUSTED"
    UNCERTAIN_OUTCOME = "UNCERTAIN_OUTCOME"
    CANCELLED = "CANCELLED"


class PublishingAttemptStatus(StrEnum):
    STARTED = "STARTED"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    RATE_LIMITED = "RATE_LIMITED"
    UNCERTAIN_TIMEOUT = "UNCERTAIN_TIMEOUT"
    CANCELLED_BEFORE_SEND = "CANCELLED_BEFORE_SEND"


class PostScheduleStatus(StrEnum):
    PENDING = "PENDING"
    DISPATCHED = "DISPATCHED"
    CANCELLED = "CANCELLED"
    RESCHEDULED = "RESCHEDULED"
    MISSED_EXPIRED = "MISSED_EXPIRED"


class RecurrenceFrequency(StrEnum):
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"


class RecurrenceEndType(StrEnum):
    NEVER = "NEVER"
    END_DATE = "END_DATE"
    MAX_OCCURRENCES = "MAX_OCCURRENCES"


class RecurrenceStatus(StrEnum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    CANCELLED = "CANCELLED"
    COMPLETED = "COMPLETED"


class OccurrenceStatus(StrEnum):
    PENDING = "PENDING"
    DISPATCHED = "DISPATCHED"
    CANCELLED = "CANCELLED"
    SKIPPED_MISSED = "SKIPPED_MISSED"


class OutboxStatus(StrEnum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    DISPATCHED = "DISPATCHED"
    FAILED = "FAILED"


class PublishingJob(Base):
    """Authoritative publishing job coordinating multi-account target execution."""

    __tablename__ = "publishing_jobs"
    __table_args__ = (
        UniqueConstraint("organization_id", "idempotency_key", name="uq_publishing_jobs_org_idem"),
        Index("ix_publishing_jobs_org_status", "organization_id", "status"),
        Index("ix_publishing_jobs_org_created", "organization_id", "created_at"),
        Index("ix_publishing_jobs_scheduled_for", "status", "scheduled_for"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    post_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("posts.id", ondelete="CASCADE"), index=True, nullable=False
    )
    content_revision_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("content_revisions.id", ondelete="RESTRICT"), nullable=False
    )
    publishing_occurrence_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True, index=True
    )
    post_schedule_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True, index=True
    )
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    trigger_type: Mapped[PublishingTriggerType] = mapped_column(
        SAEnum(PublishingTriggerType, name="publishing_trigger_type_enum", create_constraint=True),
        nullable=False,
        default=PublishingTriggerType.IMMEDIATE,
    )
    status: Mapped[PublishingJobStatus] = mapped_column(
        SAEnum(PublishingJobStatus, name="publishing_job_status_enum", create_constraint=True),
        nullable=False,
        default=PublishingJobStatus.QUEUED,
    )
    total_targets: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completed_targets: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed_targets: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    snapshot_payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    scheduled_for: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    organization_timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="UTC")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    is_held_by_campaign: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    targets: Mapped[list["PublishingTarget"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )


class PublishingTarget(Base):
    """Independent per-account publishing target within a publishing job."""

    __tablename__ = "publishing_targets"
    __table_args__ = (
        UniqueConstraint(
            "publishing_job_id", "social_account_id", name="uq_publishing_targets_job_account"
        ),
        Index("ix_publishing_targets_org_status", "organization_id", "status"),
        Index(
            "ix_publishing_targets_ext_queue",
            "external_target_key",
            "status",
            "next_retry_at",
            "created_at",
        ),
        Index("ix_publishing_targets_lock_exp", "status", "lock_expires_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    publishing_job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("publishing_jobs.id", ondelete="CASCADE"), index=True, nullable=False
    )
    post_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("posts.id", ondelete="CASCADE"), index=True, nullable=False
    )
    post_target_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("post_targets.id", ondelete="SET NULL"), nullable=True
    )
    social_account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("social_accounts.id", ondelete="CASCADE"), index=True, nullable=False
    )
    platform: Mapped[SocialPlatform] = mapped_column(
        SAEnum(SocialPlatform, name="social_platform_enum", create_constraint=True),
        nullable=False,
    )
    external_target_key: Mapped[str] = mapped_column(String(256), nullable=False)
    status: Mapped[PublishingTargetStatus] = mapped_column(
        SAEnum(PublishingTargetStatus, name="publishing_target_status_enum", create_constraint=True),
        nullable=False,
        default=PublishingTargetStatus.QUEUED,
    )
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_retries: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    next_retry_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    lock_owner: Mapped[str | None] = mapped_column(String(128), nullable=True)
    lock_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    external_post_id: Mapped[str | None] = mapped_column(String(256), nullable=True)
    external_post_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    error_category: Mapped[PublishingErrorCategory | None] = mapped_column(
        SAEnum(PublishingErrorCategory, name="publishing_error_category_enum", create_constraint=True),
        nullable=True,
    )
    sanitized_error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    requires_reconnection: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    requires_verification: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    target_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    job: Mapped[PublishingJob] = relationship(back_populates="targets")
    attempts: Mapped[list["PublishingAttempt"]] = relationship(
        back_populates="target", cascade="all, delete-orphan", order_by="PublishingAttempt.attempt_number"
    )


class PublishingAttempt(Base):
    """Durable attempt log for every execution attempt on a publishing target."""

    __tablename__ = "publishing_attempts"
    __table_args__ = (
        UniqueConstraint("publishing_target_id", "attempt_number", name="uq_publishing_attempts_target_num"),
        Index("ix_publishing_attempts_org_job", "organization_id", "publishing_job_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    publishing_job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("publishing_jobs.id", ondelete="CASCADE"), index=True, nullable=False
    )
    publishing_target_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("publishing_targets.id", ondelete="CASCADE"), index=True, nullable=False
    )
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False)
    worker_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    correlation_id: Mapped[str] = mapped_column(String(128), nullable=False)
    provider_idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[PublishingAttemptStatus] = mapped_column(
        SAEnum(PublishingAttemptStatus, name="publishing_attempt_status_enum", create_constraint=True),
        nullable=False,
        default=PublishingAttemptStatus.STARTED,
    )
    external_post_id: Mapped[str | None] = mapped_column(String(256), nullable=True)
    external_post_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    error_category: Mapped[PublishingErrorCategory | None] = mapped_column(
        SAEnum(PublishingErrorCategory, name="publishing_error_category_enum", create_constraint=True),
        nullable=True,
    )
    sanitized_error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    retry_after_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    target: Mapped[PublishingTarget] = relationship(back_populates="attempts")


class PostSchedule(Base):
    """Scheduled publication record stored in UTC with IANA organization timezone."""

    __tablename__ = "post_schedules"
    __table_args__ = (
        Index("ix_post_schedules_due", "status", "scheduled_for"),
        Index("ix_post_schedules_org_post", "organization_id", "post_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    post_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("posts.id", ondelete="CASCADE"), index=True, nullable=False
    )
    content_revision_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("content_revisions.id", ondelete="RESTRICT"), nullable=False
    )
    publishing_job_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("publishing_jobs.id", ondelete="SET NULL"), unique=True, nullable=True
    )
    scheduled_for: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    organization_timezone: Mapped[str] = mapped_column(String(64), nullable=False)
    local_scheduled_at: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[PostScheduleStatus] = mapped_column(
        SAEnum(PostScheduleStatus, name="post_schedule_status_enum", create_constraint=True),
        nullable=False,
        default=PostScheduleStatus.PENDING,
    )
    is_held_by_campaign: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    updated_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class RecurringPostRule(Base):
    """Recurring post schedule rule evaluated in the organization's IANA timezone."""

    __tablename__ = "recurring_post_rules"
    __table_args__ = (
        Index("ix_recurring_rules_org_status", "organization_id", "status"),
        Index("ix_recurring_rules_next", "status", "next_occurrence_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    post_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("posts.id", ondelete="CASCADE"), index=True, nullable=False
    )
    content_revision_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("content_revisions.id", ondelete="RESTRICT"), nullable=False
    )
    frequency: Mapped[RecurrenceFrequency] = mapped_column(
        SAEnum(RecurrenceFrequency, name="recurrence_frequency_enum", create_constraint=True),
        nullable=False,
    )
    interval_value: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    weekdays: Mapped[list[int]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    monthly_day: Mapped[int | None] = mapped_column(Integer, nullable=True)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    publication_time: Mapped[time] = mapped_column(Time, nullable=False)
    organization_timezone: Mapped[str] = mapped_column(String(64), nullable=False)
    end_type: Mapped[RecurrenceEndType] = mapped_column(
        SAEnum(RecurrenceEndType, name="recurrence_end_type_enum", create_constraint=True),
        nullable=False,
        default=RecurrenceEndType.NEVER,
    )
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    max_occurrences: Mapped[int | None] = mapped_column(Integer, nullable=True)
    occurrences_generated: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[RecurrenceStatus] = mapped_column(
        SAEnum(RecurrenceStatus, name="recurrence_status_enum", create_constraint=True),
        nullable=False,
        default=RecurrenceStatus.ACTIVE,
    )
    next_occurrence_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_generated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    target_account_ids: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    updated_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class PublishingOccurrence(Base):
    """Unique generated occurrence for a recurring post rule."""

    __tablename__ = "publishing_occurrences"
    __table_args__ = (
        UniqueConstraint("recurring_rule_id", "occurrence_index", name="uq_occurrences_rule_index"),
        UniqueConstraint("occurrence_key", name="uq_occurrences_key"),
        Index("ix_publishing_occurrences_due", "status", "scheduled_for"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    recurring_rule_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("recurring_post_rules.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    post_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("posts.id", ondelete="CASCADE"), nullable=False
    )
    content_revision_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("content_revisions.id", ondelete="RESTRICT"), nullable=False
    )
    occurrence_index: Mapped[int] = mapped_column(Integer, nullable=False)
    occurrence_key: Mapped[str] = mapped_column(String(128), nullable=False)
    scheduled_for: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    organization_timezone: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[OccurrenceStatus] = mapped_column(
        SAEnum(OccurrenceStatus, name="occurrence_status_enum", create_constraint=True),
        nullable=False,
        default=OccurrenceStatus.PENDING,
    )
    publishing_job_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("publishing_jobs.id", ondelete="SET NULL"), unique=True, nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class PublishingOutbox(Base):
    """Transactional outbox table guaranteeing durable task dispatch after DB commit."""

    __tablename__ = "publishing_outbox"
    __table_args__ = (
        Index("ix_publishing_outbox_pending", "status", "available_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    aggregate_type: Mapped[str] = mapped_column(String(64), nullable=False)
    aggregate_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    status: Mapped[OutboxStatus] = mapped_column(
        SAEnum(OutboxStatus, name="outbox_status_enum", create_constraint=True),
        nullable=False,
        default=OutboxStatus.PENDING,
    )
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    available_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    dispatched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
