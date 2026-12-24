from datetime import date, datetime
from enum import StrEnum
import uuid

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum as SAEnum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.modules.social_accounts.models import SocialPlatform


class MetricAggregationType(StrEnum):
    CUMULATIVE = "CUMULATIVE"
    POINT_IN_TIME = "POINT_IN_TIME"
    PERIOD = "PERIOD"


class MetricAvailabilityStatus(StrEnum):
    AVAILABLE = "AVAILABLE"
    UNAVAILABLE = "UNAVAILABLE"
    UNSUPPORTED = "UNSUPPORTED"
    PERMISSION_REQUIRED = "PERMISSION_REQUIRED"
    PROCESSING = "PROCESSING"


class AnalyticsSyncType(StrEnum):
    SCHEDULED = "SCHEDULED"
    MANUAL = "MANUAL"
    HISTORICAL_BACKFILL = "HISTORICAL_BACKFILL"


class AnalyticsSyncStatus(StrEnum):
    UP_TO_DATE = "UP_TO_DATE"
    QUEUED = "QUEUED"
    SYNCHRONIZING = "SYNCHRONIZING"
    PARTIALLY_SYNCHRONIZED = "PARTIALLY_SYNCHRONIZED"
    RATE_LIMITED = "RATE_LIMITED"
    CONNECTION_REQUIRED = "CONNECTION_REQUIRED"
    FAILED = "FAILED"


class AnalyticsScope(StrEnum):
    ACCOUNT = "ACCOUNT"
    POST = "POST"


class ReportType(StrEnum):
    ORGANIZATION_PERFORMANCE = "ORGANIZATION_PERFORMANCE"
    PLATFORM_PERFORMANCE = "PLATFORM_PERFORMANCE"
    ACCOUNT_PERFORMANCE = "ACCOUNT_PERFORMANCE"
    POST_PERFORMANCE = "POST_PERFORMANCE"
    CAMPAIGN_PERFORMANCE = "CAMPAIGN_PERFORMANCE"
    PUBLISHING_PERFORMANCE = "PUBLISHING_PERFORMANCE"


class ReportFormat(StrEnum):
    PDF = "PDF"
    CSV = "CSV"
    XLSX = "XLSX"


class ReportStatus(StrEnum):
    QUEUED = "QUEUED"
    GENERATING = "GENERATING"
    READY = "READY"
    FAILED = "FAILED"


class AccountMetricSnapshot(Base):
    """Account-level metric snapshot stored per reporting date and aggregation type."""

    __tablename__ = "account_metric_snapshots"
    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "social_account_id",
            "metric_key",
            "reporting_date",
            "metric_type",
            name="uq_account_metric_snapshot",
        ),
        Index("ix_acct_metric_org_date", "organization_id", "reporting_date"),
        Index("ix_acct_metric_account_date", "social_account_id", "reporting_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    social_account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("social_accounts.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    platform: Mapped[SocialPlatform] = mapped_column(
        SAEnum(SocialPlatform, name="social_platform_enum", create_type=False),
        nullable=False,
    )
    metric_key: Mapped[str] = mapped_column(String(64), nullable=False)
    metric_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    metric_type: Mapped[MetricAggregationType] = mapped_column(
        SAEnum(MetricAggregationType, name="metric_aggregation_type_enum"),
        nullable=False,
        default=MetricAggregationType.PERIOD,
    )
    metric_definition: Mapped[str] = mapped_column(Text, nullable=False, default="")
    reporting_date: Mapped[date] = mapped_column(Date, nullable=False)
    period_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    period_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    collected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    data_source: Mapped[str] = mapped_column(String(32), nullable=False, default="composio")
    availability_status: Mapped[MetricAvailabilityStatus] = mapped_column(
        SAEnum(MetricAvailabilityStatus, name="metric_availability_status_enum"),
        nullable=False,
        default=MetricAvailabilityStatus.AVAILABLE,
    )
    availability_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    sync_status: Mapped[AnalyticsSyncStatus] = mapped_column(
        SAEnum(AnalyticsSyncStatus, name="analytics_sync_status_enum"),
        nullable=False,
        default=AnalyticsSyncStatus.UP_TO_DATE,
    )


class PostMetricSnapshot(Base):
    """Post/target-level metric snapshot preserving historical campaign attribution."""

    __tablename__ = "post_metric_snapshots"
    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "social_account_id",
            "external_post_id",
            "metric_key",
            "reporting_date",
            "metric_type",
            name="uq_post_metric_snapshot",
        ),
        Index("ix_post_metric_org_date", "organization_id", "reporting_date"),
        Index("ix_post_metric_post_date", "post_id", "reporting_date"),
        Index("ix_post_metric_campaign_date", "campaign_id", "reporting_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    social_account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("social_accounts.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    post_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("posts.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    publishing_target_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("publishing_targets.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    campaign_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("campaigns.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    external_post_id: Mapped[str] = mapped_column(String(255), nullable=False)
    platform: Mapped[SocialPlatform] = mapped_column(
        SAEnum(SocialPlatform, name="social_platform_enum", create_type=False),
        nullable=False,
    )
    metric_key: Mapped[str] = mapped_column(String(64), nullable=False)
    metric_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    metric_type: Mapped[MetricAggregationType] = mapped_column(
        SAEnum(MetricAggregationType, name="metric_aggregation_type_enum", create_type=False),
        nullable=False,
        default=MetricAggregationType.CUMULATIVE,
    )
    metric_definition: Mapped[str] = mapped_column(Text, nullable=False, default="")
    reporting_date: Mapped[date] = mapped_column(Date, nullable=False)
    period_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    period_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    collected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    data_source: Mapped[str] = mapped_column(String(32), nullable=False, default="composio")
    availability_status: Mapped[MetricAvailabilityStatus] = mapped_column(
        SAEnum(MetricAvailabilityStatus, name="metric_availability_status_enum", create_type=False),
        nullable=False,
        default=MetricAvailabilityStatus.AVAILABLE,
    )
    availability_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    sync_status: Mapped[AnalyticsSyncStatus] = mapped_column(
        SAEnum(AnalyticsSyncStatus, name="analytics_sync_status_enum", create_type=False),
        nullable=False,
        default=AnalyticsSyncStatus.UP_TO_DATE,
    )


class AnalyticsSyncJob(Base):
    """Tracks scheduled, manual, and historical backfill analytics synchronization jobs."""

    __tablename__ = "analytics_sync_jobs"
    __table_args__ = (
        Index("ix_analytics_sync_org_status", "organization_id", "status"),
        Index("ix_analytics_sync_acct_status", "social_account_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    social_account_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("social_accounts.id", ondelete="CASCADE"),
        index=True,
        nullable=True,
    )
    platform: Mapped[SocialPlatform | None] = mapped_column(
        SAEnum(SocialPlatform, name="social_platform_enum", create_type=False),
        nullable=True,
    )
    sync_type: Mapped[AnalyticsSyncType] = mapped_column(
        SAEnum(AnalyticsSyncType, name="analytics_sync_type_enum"),
        nullable=False,
        default=AnalyticsSyncType.SCHEDULED,
    )
    status: Mapped[AnalyticsSyncStatus] = mapped_column(
        SAEnum(AnalyticsSyncStatus, name="analytics_sync_status_enum", create_type=False),
        nullable=False,
        default=AnalyticsSyncStatus.QUEUED,
    )
    period_start: Mapped[date | None] = mapped_column(Date, nullable=True)
    period_end: Mapped[date | None] = mapped_column(Date, nullable=True)
    earliest_available_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    total_items: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    processed_items: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    next_eligible_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    triggered_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    attempts: Mapped[list["AnalyticsSyncAttempt"]] = relationship(
        back_populates="sync_job", cascade="all, delete-orphan"
    )


class AnalyticsSyncAttempt(Base):
    """Per-attempt execution log for analytics synchronization jobs."""

    __tablename__ = "analytics_sync_attempts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sync_job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("analytics_sync_jobs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    social_account_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("social_accounts.id", ondelete="CASCADE"),
        nullable=True,
    )
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[AnalyticsSyncStatus] = mapped_column(
        SAEnum(AnalyticsSyncStatus, name="analytics_sync_status_enum", create_type=False),
        nullable=False,
    )
    provider_tool_slug: Mapped[str | None] = mapped_column(String(128), nullable=True)
    rate_limit_remaining: Mapped[int | None] = mapped_column(Integer, nullable=True)
    retry_after_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_category: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    sync_job: Mapped[AnalyticsSyncJob] = relationship(back_populates="attempts")


class AnalyticsMetricCapability(Base):
    """Registry of supported metrics, historical availability, and limitations per platform."""

    __tablename__ = "analytics_metric_capabilities"
    __table_args__ = (
        UniqueConstraint("platform", "scope", "metric_key", name="uq_analytics_capability"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    platform: Mapped[SocialPlatform] = mapped_column(
        SAEnum(SocialPlatform, name="social_platform_enum", create_type=False),
        nullable=False,
    )
    scope: Mapped[AnalyticsScope] = mapped_column(
        SAEnum(AnalyticsScope, name="analytics_scope_enum"),
        nullable=False,
    )
    metric_key: Mapped[str] = mapped_column(String(64), nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    metric_type: Mapped[MetricAggregationType] = mapped_column(
        SAEnum(MetricAggregationType, name="metric_aggregation_type_enum", create_type=False),
        nullable=False,
    )
    is_supported: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    historical_supported: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    max_historical_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    provider_tool_slug: Mapped[str | None] = mapped_column(String(128), nullable=True)
    required_permissions: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    limitation_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )


class AnalyticsReport(Base):
    """Generated PDF, CSV, and Excel analytics reports stored in private storage."""

    __tablename__ = "analytics_reports"
    __table_args__ = (
        Index("ix_analytics_reports_org_created", "organization_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    report_type: Mapped[ReportType] = mapped_column(
        SAEnum(ReportType, name="analytics_report_type_enum"),
        nullable=False,
    )
    file_format: Mapped[ReportFormat] = mapped_column(
        SAEnum(ReportFormat, name="analytics_report_format_enum"),
        nullable=False,
    )
    status: Mapped[ReportStatus] = mapped_column(
        SAEnum(ReportStatus, name="analytics_report_status_enum"),
        nullable=False,
        default=ReportStatus.QUEUED,
    )
    date_from: Mapped[date] = mapped_column(Date, nullable=False)
    date_to: Mapped[date] = mapped_column(Date, nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="UTC")
    filters_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    selected_metrics: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    include_comparison: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    snapshot_data_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    storage_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    file_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    generated_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
