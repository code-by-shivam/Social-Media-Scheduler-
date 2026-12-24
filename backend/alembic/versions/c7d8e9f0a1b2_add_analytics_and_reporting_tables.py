"""add_analytics_and_reporting_tables

Revision ID: c7d8e9f0a1b2
Revises: 028fd8547604
Create Date: 2026-12-22 17:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "c7d8e9f0a1b2"
down_revision: Union[str, Sequence[str], None] = "028fd8547604"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema with analytics and reporting tables."""
    social_platform_enum = postgresql.ENUM(
        "LINKEDIN",
        "INSTAGRAM",
        "FACEBOOK",
        "TWITTER",
        "PINTEREST",
        name="social_platform_enum",
        create_type=False,
    )
    metric_agg_enum = postgresql.ENUM(
        "CUMULATIVE",
        "POINT_IN_TIME",
        "PERIOD",
        name="metric_aggregation_type_enum",
        create_type=False,
    )
    metric_avail_enum = postgresql.ENUM(
        "AVAILABLE",
        "UNAVAILABLE",
        "UNSUPPORTED",
        "PERMISSION_REQUIRED",
        "PROCESSING",
        name="metric_availability_status_enum",
        create_type=False,
    )
    sync_type_enum = postgresql.ENUM(
        "SCHEDULED",
        "MANUAL",
        "HISTORICAL_BACKFILL",
        name="analytics_sync_type_enum",
        create_type=False,
    )
    sync_status_enum = postgresql.ENUM(
        "UP_TO_DATE",
        "QUEUED",
        "SYNCHRONIZING",
        "PARTIALLY_SYNCHRONIZED",
        "RATE_LIMITED",
        "CONNECTION_REQUIRED",
        "FAILED",
        name="analytics_sync_status_enum",
        create_type=False,
    )
    scope_enum = postgresql.ENUM(
        "ACCOUNT",
        "POST",
        name="analytics_scope_enum",
        create_type=False,
    )
    report_type_enum = postgresql.ENUM(
        "ORGANIZATION_PERFORMANCE",
        "PLATFORM_PERFORMANCE",
        "ACCOUNT_PERFORMANCE",
        "POST_PERFORMANCE",
        "CAMPAIGN_PERFORMANCE",
        "PUBLISHING_PERFORMANCE",
        name="analytics_report_type_enum",
        create_type=False,
    )
    report_format_enum = postgresql.ENUM(
        "PDF",
        "CSV",
        "XLSX",
        name="analytics_report_format_enum",
        create_type=False,
    )
    report_status_enum = postgresql.ENUM(
        "QUEUED",
        "GENERATING",
        "READY",
        "FAILED",
        name="analytics_report_status_enum",
        create_type=False,
    )

    bind = op.get_bind()
    for enum_obj in (
        metric_agg_enum,
        metric_avail_enum,
        sync_type_enum,
        sync_status_enum,
        scope_enum,
        report_type_enum,
        report_format_enum,
        report_status_enum,
    ):
        enum_obj.create(bind, checkfirst=True)

    op.create_table(
        "account_metric_snapshots",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("social_account_id", sa.UUID(), nullable=False),
        sa.Column("platform", social_platform_enum, nullable=False),
        sa.Column("metric_key", sa.String(length=64), nullable=False),
        sa.Column("metric_value", sa.Float(), nullable=True),
        sa.Column("metric_type", metric_agg_enum, nullable=False),
        sa.Column("metric_definition", sa.Text(), nullable=False),
        sa.Column("reporting_date", sa.Date(), nullable=False),
        sa.Column("period_start", sa.DateTime(timezone=True), nullable=True),
        sa.Column("period_end", sa.DateTime(timezone=True), nullable=True),
        sa.Column("collected_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("data_source", sa.String(length=32), nullable=False),
        sa.Column("availability_status", metric_avail_enum, nullable=False),
        sa.Column("availability_reason", sa.String(length=255), nullable=True),
        sa.Column("sync_status", sync_status_enum, nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["social_account_id"], ["social_accounts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_account_metric_snapshots")),
        sa.UniqueConstraint(
            "organization_id",
            "social_account_id",
            "metric_key",
            "reporting_date",
            "metric_type",
            name="uq_account_metric_snapshot",
        ),
    )
    op.create_index("ix_account_metric_snapshots_organization_id", "account_metric_snapshots", ["organization_id"])
    op.create_index("ix_account_metric_snapshots_social_account_id", "account_metric_snapshots", ["social_account_id"])
    op.create_index("ix_acct_metric_org_date", "account_metric_snapshots", ["organization_id", "reporting_date"])
    op.create_index("ix_acct_metric_account_date", "account_metric_snapshots", ["social_account_id", "reporting_date"])

    op.create_table(
        "post_metric_snapshots",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("social_account_id", sa.UUID(), nullable=False),
        sa.Column("post_id", sa.UUID(), nullable=True),
        sa.Column("publishing_target_id", sa.UUID(), nullable=True),
        sa.Column("campaign_id", sa.UUID(), nullable=True),
        sa.Column("external_post_id", sa.String(length=255), nullable=False),
        sa.Column("platform", social_platform_enum, nullable=False),
        sa.Column("metric_key", sa.String(length=64), nullable=False),
        sa.Column("metric_value", sa.Float(), nullable=True),
        sa.Column("metric_type", metric_agg_enum, nullable=False),
        sa.Column("metric_definition", sa.Text(), nullable=False),
        sa.Column("reporting_date", sa.Date(), nullable=False),
        sa.Column("period_start", sa.DateTime(timezone=True), nullable=True),
        sa.Column("period_end", sa.DateTime(timezone=True), nullable=True),
        sa.Column("collected_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("data_source", sa.String(length=32), nullable=False),
        sa.Column("availability_status", metric_avail_enum, nullable=False),
        sa.Column("availability_reason", sa.String(length=255), nullable=True),
        sa.Column("sync_status", sync_status_enum, nullable=False),
        sa.ForeignKeyConstraint(["campaign_id"], ["campaigns.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["post_id"], ["posts.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["publishing_target_id"], ["publishing_targets.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["social_account_id"], ["social_accounts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_post_metric_snapshots")),
        sa.UniqueConstraint(
            "organization_id",
            "social_account_id",
            "external_post_id",
            "metric_key",
            "reporting_date",
            "metric_type",
            name="uq_post_metric_snapshot",
        ),
    )
    op.create_index("ix_post_metric_snapshots_organization_id", "post_metric_snapshots", ["organization_id"])
    op.create_index("ix_post_metric_snapshots_social_account_id", "post_metric_snapshots", ["social_account_id"])
    op.create_index("ix_post_metric_snapshots_post_id", "post_metric_snapshots", ["post_id"])
    op.create_index("ix_post_metric_snapshots_publishing_target_id", "post_metric_snapshots", ["publishing_target_id"])
    op.create_index("ix_post_metric_snapshots_campaign_id", "post_metric_snapshots", ["campaign_id"])
    op.create_index("ix_post_metric_org_date", "post_metric_snapshots", ["organization_id", "reporting_date"])
    op.create_index("ix_post_metric_post_date", "post_metric_snapshots", ["post_id", "reporting_date"])
    op.create_index("ix_post_metric_campaign_date", "post_metric_snapshots", ["campaign_id", "reporting_date"])

    op.create_table(
        "analytics_sync_jobs",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("social_account_id", sa.UUID(), nullable=True),
        sa.Column("platform", social_platform_enum, nullable=True),
        sa.Column("sync_type", sync_type_enum, nullable=False),
        sa.Column("status", sync_status_enum, nullable=False),
        sa.Column("period_start", sa.Date(), nullable=True),
        sa.Column("period_end", sa.Date(), nullable=True),
        sa.Column("earliest_available_date", sa.Date(), nullable=True),
        sa.Column("total_items", sa.Integer(), nullable=False),
        sa.Column("processed_items", sa.Integer(), nullable=False),
        sa.Column("error_code", sa.String(length=64), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("next_eligible_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("triggered_by", sa.UUID(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["social_account_id"], ["social_accounts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["triggered_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_analytics_sync_jobs")),
    )
    op.create_index("ix_analytics_sync_jobs_organization_id", "analytics_sync_jobs", ["organization_id"])
    op.create_index("ix_analytics_sync_jobs_social_account_id", "analytics_sync_jobs", ["social_account_id"])
    op.create_index("ix_analytics_sync_org_status", "analytics_sync_jobs", ["organization_id", "status"])
    op.create_index("ix_analytics_sync_acct_status", "analytics_sync_jobs", ["social_account_id", "status"])

    op.create_table(
        "analytics_sync_attempts",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("sync_job_id", sa.UUID(), nullable=False),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("social_account_id", sa.UUID(), nullable=True),
        sa.Column("attempt_number", sa.Integer(), nullable=False),
        sa.Column("status", sync_status_enum, nullable=False),
        sa.Column("provider_tool_slug", sa.String(length=128), nullable=True),
        sa.Column("rate_limit_remaining", sa.Integer(), nullable=True),
        sa.Column("retry_after_seconds", sa.Integer(), nullable=True),
        sa.Column("error_category", sa.String(length=64), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["social_account_id"], ["social_accounts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["sync_job_id"], ["analytics_sync_jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_analytics_sync_attempts")),
    )
    op.create_index("ix_analytics_sync_attempts_sync_job_id", "analytics_sync_attempts", ["sync_job_id"])
    op.create_index("ix_analytics_sync_attempts_organization_id", "analytics_sync_attempts", ["organization_id"])

    op.create_table(
        "analytics_metric_capabilities",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("platform", social_platform_enum, nullable=False),
        sa.Column("scope", scope_enum, nullable=False),
        sa.Column("metric_key", sa.String(length=64), nullable=False),
        sa.Column("display_name", sa.String(length=120), nullable=False),
        sa.Column("metric_type", metric_agg_enum, nullable=False),
        sa.Column("is_supported", sa.Boolean(), nullable=False),
        sa.Column("historical_supported", sa.Boolean(), nullable=False),
        sa.Column("max_historical_days", sa.Integer(), nullable=True),
        sa.Column("provider_tool_slug", sa.String(length=128), nullable=True),
        sa.Column("required_permissions", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("limitation_note", sa.Text(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_analytics_metric_capabilities")),
        sa.UniqueConstraint("platform", "scope", "metric_key", name="uq_analytics_capability"),
    )

    op.create_table(
        "analytics_reports",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("report_type", report_type_enum, nullable=False),
        sa.Column("file_format", report_format_enum, nullable=False),
        sa.Column("status", report_status_enum, nullable=False),
        sa.Column("date_from", sa.Date(), nullable=False),
        sa.Column("date_to", sa.Date(), nullable=False),
        sa.Column("timezone", sa.String(length=64), nullable=False),
        sa.Column("filters_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("selected_metrics", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("include_comparison", sa.Boolean(), nullable=False),
        sa.Column("snapshot_data_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("storage_path", sa.String(length=500), nullable=True),
        sa.Column("file_size_bytes", sa.Integer(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("generated_by", sa.UUID(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["generated_by"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_analytics_reports")),
    )
    op.create_index("ix_analytics_reports_organization_id", "analytics_reports", ["organization_id"])
    op.create_index("ix_analytics_reports_org_created", "analytics_reports", ["organization_id", "created_at"])


def downgrade() -> None:
    """Downgrade schema by dropping analytics and reporting tables."""
    op.drop_table("analytics_reports")
    op.drop_table("analytics_metric_capabilities")
    op.drop_table("analytics_sync_attempts")
    op.drop_table("analytics_sync_jobs")
    op.drop_table("post_metric_snapshots")
    op.drop_table("account_metric_snapshots")
