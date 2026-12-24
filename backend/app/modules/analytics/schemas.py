from datetime import date, datetime
from typing import Any
import uuid

from pydantic import BaseModel, Field

from app.modules.analytics.models import (
    AnalyticsScope,
    AnalyticsSyncStatus,
    AnalyticsSyncType,
    MetricAggregationType,
    MetricAvailabilityStatus,
    ReportFormat,
    ReportStatus,
    ReportType,
)
from app.modules.social_accounts.models import SocialPlatform


class MetricValueRead(BaseModel):
    value: float | None = None
    previous_value: float | None = None
    change_percent: float | None = None
    availability: MetricAvailabilityStatus = MetricAvailabilityStatus.AVAILABLE
    reason: str | None = None
    definition: str = ""


class AnalyticsTrendPoint(BaseModel):
    date: date
    impressions: float | None = None
    reach: float | None = None
    engagements: float | None = None
    likes: float | None = None
    comments: float | None = None
    shares: float | None = None
    saves: float | None = None
    clicks: float | None = None
    followers: float | None = None
    published_posts: int = 0


class PlatformPerformanceItem(BaseModel):
    platform: SocialPlatform
    connected_accounts: int
    published_posts: int
    impressions: float | None = None
    reach: float | None = None
    engagements: float | None = None
    engagement_rate: float | None = None
    clicks: float | None = None
    followers: float | None = None
    availability_note: str | None = None


class PublishingSummaryRead(BaseModel):
    total_requests: int = 0
    total_targets: int = 0
    successful_targets: int = 0
    failed_targets: int = 0
    partial_jobs: int = 0
    total_retries: int = 0
    success_rate: float | None = None
    avg_scheduling_delay_seconds: float | None = None
    failure_reasons: list[dict[str, Any]] = Field(default_factory=list)


class PostAnalyticsRow(BaseModel):
    post_id: uuid.UUID
    publishing_target_id: uuid.UUID | None = None
    external_post_id: str | None = None
    external_post_url: str | None = None
    caption_preview: str
    platform: SocialPlatform
    social_account_id: uuid.UUID
    account_name: str
    campaign_id: uuid.UUID | None = None
    campaign_name: str | None = None
    author_name: str | None = None
    published_at: datetime | None = None
    impressions: float | None = None
    reach: float | None = None
    engagements: float | None = None
    engagement_rate: float | None = None
    likes: float | None = None
    comments: float | None = None
    shares: float | None = None
    saves: float | None = None
    clicks: float | None = None
    availability_note: str | None = None


class AnalyticsOverviewResponse(BaseModel):
    date_from: date
    date_to: date
    timezone: str
    last_synced_at: datetime | None = None
    kpis: dict[str, MetricValueRead]
    trends: list[AnalyticsTrendPoint]
    platform_breakdown: list[PlatformPerformanceItem]
    publishing_summary: PublishingSummaryRead
    top_posts: list[PostAnalyticsRow]
    coverage_notes: list[str] = Field(default_factory=list)


class AccountAnalyticsItem(BaseModel):
    social_account_id: uuid.UUID
    account_name: str
    account_handle: str | None = None
    avatar_url: str | None = None
    platform: SocialPlatform
    status: str
    last_synced_at: datetime | None = None
    sync_status: AnalyticsSyncStatus = AnalyticsSyncStatus.UP_TO_DATE
    followers: float | None = None
    follower_growth: float | None = None
    impressions: float | None = None
    reach: float | None = None
    engagements: float | None = None
    engagement_rate: float | None = None
    published_posts: int = 0
    earliest_available_date: date | None = None


class AccountAnalyticsDetailResponse(BaseModel):
    account: AccountAnalyticsItem
    date_from: date
    date_to: date
    timezone: str
    trends: list[AnalyticsTrendPoint]
    top_posts: list[PostAnalyticsRow]
    coverage_notes: list[str] = Field(default_factory=list)


class PostAnalyticsListResponse(BaseModel):
    items: list[PostAnalyticsRow]
    total: int
    page: int
    page_size: int


class PostAnalyticsDetailResponse(BaseModel):
    post_id: uuid.UUID
    caption: str
    author_name: str | None = None
    campaign_id: uuid.UUID | None = None
    campaign_name: str | None = None
    targets: list[PostAnalyticsRow]
    history: list[AnalyticsTrendPoint]


class CampaignAnalyticsItem(BaseModel):
    campaign_id: uuid.UUID
    name: str
    objective: str
    status: str
    start_date: date
    end_date: date
    total_posts: int
    published_posts: int
    scheduled_posts: int = 0
    completion_rate: float | None = None
    impressions: float | None = None
    reach: float | None = None
    engagements: float | None = None
    engagement_rate: float | None = None


class CampaignAnalyticsResponse(BaseModel):
    campaigns: list[CampaignAnalyticsItem]
    selected_campaign: CampaignAnalyticsItem | None = None
    trends: list[AnalyticsTrendPoint] = Field(default_factory=list)
    platform_contribution: list[PlatformPerformanceItem] = Field(default_factory=list)
    top_posts: list[PostAnalyticsRow] = Field(default_factory=list)


class ComparisonEntityMetrics(BaseModel):
    entity_id: str
    label: str
    platform: SocialPlatform | None = None
    impressions: float | None = None
    reach: float | None = None
    engagements: float | None = None
    engagement_rate: float | None = None
    clicks: float | None = None
    published_posts: int = 0
    trends: list[AnalyticsTrendPoint] = Field(default_factory=list)


class PerformanceComparisonRequest(BaseModel):
    mode: str = Field(..., pattern="^(platform|account|campaign|period)$")
    entity_a_id: str | None = None
    entity_b_id: str | None = None
    date_from: date
    date_to: date
    compare_date_from: date | None = None
    compare_date_to: date | None = None


class PerformanceComparisonResponse(BaseModel):
    mode: str
    entity_a: ComparisonEntityMetrics | None = None
    entity_b: ComparisonEntityMetrics | None = None
    percentage_changes: dict[str, float | None] = Field(default_factory=dict)
    insufficient_data_reason: str | None = None


class CapabilityItem(BaseModel):
    platform: SocialPlatform
    scope: AnalyticsScope
    metric_key: str
    display_name: str
    metric_type: MetricAggregationType
    is_supported: bool
    historical_supported: bool
    max_historical_days: int | None = None
    provider_tool_slug: str | None = None
    required_permissions: list[str] = Field(default_factory=list)
    limitation_note: str | None = None


class SyncJobRead(BaseModel):
    id: uuid.UUID
    social_account_id: uuid.UUID | None = None
    account_name: str | None = None
    platform: SocialPlatform | None = None
    sync_type: AnalyticsSyncType
    status: AnalyticsSyncStatus
    period_start: date | None = None
    period_end: date | None = None
    earliest_available_date: date | None = None
    total_items: int = 0
    processed_items: int = 0
    error_code: str | None = None
    error_message: str | None = None
    next_eligible_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime


class SyncStatusResponse(BaseModel):
    overall_status: AnalyticsSyncStatus
    last_successful_sync_at: datetime | None = None
    next_scheduled_sync_at: datetime | None = None
    cooldown_seconds: int
    accounts: list[AccountAnalyticsItem]
    recent_jobs: list[SyncJobRead]
    stale_warning: str | None = None


class ManualRefreshRequest(BaseModel):
    social_account_ids: list[uuid.UUID] | None = None
    include_historical_backfill: bool = False
    backfill_days: int = Field(default=30, ge=1, le=90)


class HistoricalCoverageItem(BaseModel):
    social_account_id: uuid.UUID
    account_name: str
    platform: SocialPlatform
    earliest_available_date: date | None = None
    latest_available_date: date | None = None
    covered_days: int = 0
    requested_days: int = 0
    partial_availability_note: str | None = None


class ReportCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    report_type: ReportType
    file_format: ReportFormat
    date_from: date
    date_to: date
    platforms: list[SocialPlatform] = Field(default_factory=list)
    social_account_ids: list[uuid.UUID] = Field(default_factory=list)
    campaign_ids: list[uuid.UUID] = Field(default_factory=list)
    selected_metrics: list[str] = Field(default_factory=list)
    include_comparison: bool = False


class ReportRead(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    name: str
    report_type: ReportType
    file_format: ReportFormat
    status: ReportStatus
    date_from: date
    date_to: date
    timezone: str
    filters_json: dict[str, Any] = Field(default_factory=dict)
    selected_metrics: list[str] = Field(default_factory=list)
    include_comparison: bool = False
    file_size_bytes: int | None = None
    error_message: str | None = None
    generated_by: uuid.UUID | None = None
    generated_by_name: str | None = None
    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None
    expires_at: datetime | None = None


class ReportListResponse(BaseModel):
    items: list[ReportRead]
    total: int
    page: int
    page_size: int
