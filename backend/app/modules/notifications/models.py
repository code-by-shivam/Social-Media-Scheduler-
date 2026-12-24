from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Any
import uuid

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.config import get_settings
from app.db.base import Base
from app.modules.publishing.models import OutboxStatus


class NotificationCategory(StrEnum):
    """Supported notification categories."""

    PUBLISHING = "PUBLISHING"
    APPROVAL = "APPROVAL"
    SOCIAL_ACCOUNTS = "SOCIAL_ACCOUNTS"
    CAMPAIGNS = "CAMPAIGNS"
    TEAM_MANAGEMENT = "TEAM_MANAGEMENT"
    ANALYTICS = "ANALYTICS"
    REPORTS = "REPORTS"
    SECURITY = "SECURITY"
    REMINDERS = "REMINDERS"


class NotificationSeverity(StrEnum):
    """Notification severity levels mapped to UI toast and badge states."""

    INFO = "INFO"
    SUCCESS = "SUCCESS"
    WARNING = "WARNING"
    ERROR = "ERROR"
    ACTION_REQUIRED = "ACTION_REQUIRED"


class NotificationType(StrEnum):
    """Canonical notification event types across all platform modules."""

    # Publishing
    POST_SCHEDULED = "POST_SCHEDULED"
    POST_PUBLISHED = "POST_PUBLISHED"
    POST_PARTIALLY_PUBLISHED = "POST_PARTIALLY_PUBLISHED"
    PUBLISHING_FAILED = "PUBLISHING_FAILED"
    PUBLISHING_RETRY_SCHEDULED = "PUBLISHING_RETRY_SCHEDULED"
    PUBLICATION_CANCELLED = "PUBLICATION_CANCELLED"
    PUBLICATION_VERIFICATION_REQUIRED = "PUBLICATION_VERIFICATION_REQUIRED"

    # Approval
    APPROVAL_REQUESTED = "APPROVAL_REQUESTED"
    POST_APPROVED = "POST_APPROVED"
    POST_REJECTED = "POST_REJECTED"

    # Social Accounts
    SOCIAL_ACCOUNT_CONNECTED = "SOCIAL_ACCOUNT_CONNECTED"
    SOCIAL_ACCOUNT_DISCONNECTED = "SOCIAL_ACCOUNT_DISCONNECTED"
    SOCIAL_ACCOUNT_AUTH_EXPIRED = "SOCIAL_ACCOUNT_AUTH_EXPIRED"
    SOCIAL_ACCOUNT_RECONNECTION_REQUIRED = "SOCIAL_ACCOUNT_RECONNECTION_REQUIRED"

    # Campaigns
    CAMPAIGN_ASSIGNED = "CAMPAIGN_ASSIGNED"
    CAMPAIGN_STARTED = "CAMPAIGN_STARTED"
    CAMPAIGN_PAUSED = "CAMPAIGN_PAUSED"
    CAMPAIGN_RESUMED = "CAMPAIGN_RESUMED"
    CAMPAIGN_COMPLETED = "CAMPAIGN_COMPLETED"
    CAMPAIGN_DEADLINE_UPCOMING = "CAMPAIGN_DEADLINE_UPCOMING"

    # Team Management
    WORKSPACE_MEMBERSHIP_CREATED = "WORKSPACE_MEMBERSHIP_CREATED"
    PERMISSION_UPDATED = "PERMISSION_UPDATED"
    SOCIAL_ACCOUNT_ASSIGNED = "SOCIAL_ACCOUNT_ASSIGNED"
    CAMPAIGN_ASSIGNMENT_CHANGED = "CAMPAIGN_ASSIGNMENT_CHANGED"
    MEMBERSHIP_DEACTIVATED = "MEMBERSHIP_DEACTIVATED"

    # Analytics & Reports
    ANALYTICS_SYNC_FAILED = "ANALYTICS_SYNC_FAILED"
    REPORT_GENERATION_COMPLETED = "REPORT_GENERATION_COMPLETED"
    REPORT_GENERATION_FAILED = "REPORT_GENERATION_FAILED"

    # Security (required, cannot be disabled)
    PASSWORD_CHANGED = "PASSWORD_CHANGED"
    SECURITY_ALERT = "SECURITY_ALERT"

    # Automated Reminders
    SCHEDULED_POST_REMINDER = "SCHEDULED_POST_REMINDER"
    PENDING_APPROVAL_REMINDER = "PENDING_APPROVAL_REMINDER"
    CAMPAIGN_DEADLINE_REMINDER = "CAMPAIGN_DEADLINE_REMINDER"


def default_notification_expiry() -> datetime:
    """Compute default expiration timestamp based on configured retention days."""
    days = max(1, get_settings().NOTIFICATION_RETENTION_DAYS)
    return datetime.now(UTC) + timedelta(days=days)


class Notification(Base):
    """Authoritative persisted in-app notification record."""

    __tablename__ = "notifications"
    __table_args__ = (
        UniqueConstraint(
            "event_id",
            "recipient_user_id",
            "notification_type",
            name="uq_notifications_event_recipient_type",
        ),
        Index(
            "ix_notifications_recipient_org_created",
            "recipient_user_id",
            "organization_id",
            "created_at",
        ),
        Index(
            "ix_notifications_recipient_org_unread",
            "recipient_user_id",
            "organization_id",
            "is_read",
        ),
        Index("ix_notifications_expires_at", "expires_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=True,
    )
    recipient_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    event_id: Mapped[str] = mapped_column(String(128), nullable=False)
    notification_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    category: Mapped[NotificationCategory] = mapped_column(
        SAEnum(NotificationCategory, name="notification_category_enum", create_constraint=True),
        nullable=False,
        index=True,
    )
    severity: Mapped[NotificationSeverity] = mapped_column(
        SAEnum(NotificationSeverity, name="notification_severity_enum", create_constraint=True),
        nullable=False,
        default=NotificationSeverity.INFO,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    resource_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    resource_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    action_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    event_metadata: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    is_read: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=default_notification_expiry,
        nullable=False,
    )


class NotificationPreference(Base):
    """Per-user, per-organization category notification and sound preference."""

    __tablename__ = "notification_preferences"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "organization_id",
            "category",
            name="uq_notification_prefs_user_org_category",
        ),
        Index("ix_notification_prefs_user_org", "user_id", "organization_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=True,
    )
    category: Mapped[NotificationCategory] = mapped_column(
        SAEnum(NotificationCategory, name="notification_category_enum", create_constraint=True),
        nullable=False,
    )
    is_enabled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )
    sound_enabled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class NotificationReminderPreference(Base):
    """Per-user, per-organization automated reminder settings."""

    __tablename__ = "notification_reminder_preferences"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "organization_id",
            name="uq_notification_reminder_prefs_user_org",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=True,
    )
    scheduled_post_enabled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )
    scheduled_post_minutes_before: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=30,
        server_default=text("30"),
    )
    pending_approval_enabled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )
    pending_approval_hours_after: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=24,
        server_default=text("24"),
    )
    campaign_deadline_enabled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )
    campaign_deadline_hours_before: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=24,
        server_default=text("24"),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class NotificationOutbox(Base):
    """Transactional outbox for reliable notification generation and Redis Pub/Sub dispatch."""

    __tablename__ = "notification_outbox"
    __table_args__ = (
        Index("ix_notification_outbox_pending", "status", "available_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=True,
    )
    event_id: Mapped[str] = mapped_column(String(128), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    status: Mapped[OutboxStatus] = mapped_column(
        SAEnum(OutboxStatus, name="outbox_status_enum", create_constraint=True),
        nullable=False,
        default=OutboxStatus.PENDING,
    )
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    available_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    dispatched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class NotificationReminderDispatch(Base):
    """Durable deduplication log for automated reminders."""

    __tablename__ = "notification_reminder_dispatches"
    __table_args__ = (
        UniqueConstraint(
            "reminder_type",
            "resource_type",
            "resource_id",
            "schedule_version",
            "recipient_user_id",
            name="uq_reminder_dispatch_dedup",
        ),
        Index(
            "ix_reminder_dispatch_resource",
            "resource_type",
            "resource_id",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    reminder_type: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    schedule_version: Mapped[str] = mapped_column(String(128), nullable=False)
    recipient_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    sent_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
