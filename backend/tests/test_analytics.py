from datetime import date, datetime, timedelta, timezone
import io
import os
from pathlib import Path
import uuid

from openpyxl import load_workbook
import pytest

from app.integrations.analytics.capabilities import get_static_capabilities_payload
from app.modules.analytics.calculations import (
    latest_cumulative_value,
    safe_ctr,
    safe_engagement_rate,
    safe_follower_growth,
    safe_percentage_change,
    safe_publishing_success_rate,
    sum_nullable,
    total_engagements_from_components,
)
from app.modules.analytics.models import (
    AccountMetricSnapshot,
    AnalyticsReport,
    AnalyticsScope,
    MetricAggregationType,
    PostMetricSnapshot,
    ReportFormat,
    ReportStatus,
    ReportType,
)
from app.modules.analytics.report_generator import (
    generate_report_file,
    sanitize_spreadsheet_cell,
)
from app.modules.analytics.service import _aggregate_metrics_from_rows
from app.modules.social_accounts.models import SocialPlatform


def test_calculations_handle_zero_denominators_and_missing_values():
    assert safe_engagement_rate(50, 0) is None
    assert safe_engagement_rate(50, None) is None
    assert safe_engagement_rate(None, 1000) is None
    assert safe_engagement_rate(25, 1000) == 2.5

    assert safe_ctr(10, 0) is None
    assert safe_ctr(15, 500) == 3.0

    assert safe_follower_growth(None, 100) is None
    assert safe_follower_growth(100, 125) == 25

    assert safe_percentage_change(100, 0) is None
    assert safe_percentage_change(150, 100) == 50.0
    assert safe_percentage_change(75, 100) == -25.0

    assert safe_publishing_success_rate(0, 0) is None
    assert safe_publishing_success_rate(9, 10) == 90.0

    assert sum_nullable([None, None]) is None
    assert sum_nullable([None, 10.0, 5.0]) == 15.0
    assert total_engagements_from_components(likes=None, comments=None) is None


def test_cumulative_snapshots_are_not_summed_across_dates():
    d1 = date(2026, 12, 1)
    d2 = date(2026, 12, 2)
    assert latest_cumulative_value([(d2, 250.0), (d1, 100.0)]) == 250.0
    assert latest_cumulative_value([(d1, None)]) is None

    acct_id = uuid.uuid4()
    org_id = uuid.uuid4()
    acct_rows = [
        AccountMetricSnapshot(
            organization_id=org_id,
            social_account_id=acct_id,
            platform=SocialPlatform.LINKEDIN,
            metric_key="followers",
            metric_value=100.0,
            metric_type=MetricAggregationType.POINT_IN_TIME,
            reporting_date=d1,
        ),
        AccountMetricSnapshot(
            organization_id=org_id,
            social_account_id=acct_id,
            platform=SocialPlatform.LINKEDIN,
            metric_key="followers",
            metric_value=130.0,
            metric_type=MetricAggregationType.POINT_IN_TIME,
            reporting_date=d2,
        ),
    ]
    post_rows = [
        PostMetricSnapshot(
            organization_id=org_id,
            social_account_id=acct_id,
            external_post_id="ext-1",
            platform=SocialPlatform.INSTAGRAM,
            metric_key="likes",
            metric_value=40.0,
            metric_type=MetricAggregationType.CUMULATIVE,
            reporting_date=d1,
        ),
        PostMetricSnapshot(
            organization_id=org_id,
            social_account_id=acct_id,
            external_post_id="ext-1",
            platform=SocialPlatform.INSTAGRAM,
            metric_key="likes",
            metric_value=55.0,
            metric_type=MetricAggregationType.CUMULATIVE,
            reporting_date=d2,
        ),
    ]
    summary, _trends = _aggregate_metrics_from_rows(acct_rows, post_rows, published_posts_count=1)
    # Cumulative likes must take latest (55), NOT sum (95)
    assert summary["engagements"] == 55.0
    assert summary["follower_growth"] == 30.0


def test_spreadsheet_formula_injection_prevention():
    assert sanitize_spreadsheet_cell("=CMD('calc')") == "'=CMD('calc')"
    assert sanitize_spreadsheet_cell("+SUM(A1:A2)") == "'+SUM(A1:A2)"
    assert sanitize_spreadsheet_cell("-1+1") == "'-1+1"
    assert sanitize_spreadsheet_cell("@evil") == "'@evil"
    assert sanitize_spreadsheet_cell("\t123") == "'\t123"
    assert sanitize_spreadsheet_cell("Normal Caption") == "Normal Caption"
    assert sanitize_spreadsheet_cell(None) == "N/A"
    assert sanitize_spreadsheet_cell(42) == 42


def test_capability_registry_covers_all_five_platforms_without_invented_tools():
    caps = get_static_capabilities_payload()
    platforms = {c["platform"] for c in caps}
    assert platforms == {"LINKEDIN", "INSTAGRAM", "FACEBOOK", "TWITTER", "PINTEREST"}
    tool_slugs = {c["provider_tool_slug"] for c in caps if c["provider_tool_slug"]}
    assert "LINKEDIN_GET_SHARE_STATS" in tool_slugs
    assert "INSTAGRAM_GET_IG_MEDIA_INSIGHTS" in tool_slugs
    assert "FACEBOOK_GET_POST_INSIGHTS" in tool_slugs
    assert "TWITTER_GET_POST_ANALYTICS" in tool_slugs
    assert "PINTEREST_GET_ACCOUNT_ANALYTICS" in tool_slugs


def test_pdf_csv_and_xlsx_report_generation_with_sanitization(tmp_path, monkeypatch):
    monkeypatch.setenv("REPORTS_ROOT", str(tmp_path))
    from app.core.config import get_settings

    get_settings.cache_clear()

    org_id = uuid.uuid4()
    snapshot = {
        "report_name": "=MaliciousTitle",
        "organization_name": "Acme Corp",
        "date_from": "2026-12-01",
        "date_to": "2026-12-22",
        "timezone": "UTC",
        "kpis": {
            "impressions": {"value": 1200, "previous_value": 1000, "change_percent": 20.0, "availability": "AVAILABLE"},
            "reach": {"value": None, "previous_value": None, "change_percent": None, "availability": "UNAVAILABLE", "reason": "N/A"},
        },
        "platform_breakdown": [
            {"platform": "LINKEDIN", "connected_accounts": 1, "published_posts": 3, "impressions": 1200, "reach": None, "engagements": 60, "engagement_rate": 5.0, "clicks": 10}
        ],
        "publishing_summary": {"total_requests": 3, "total_targets": 3, "successful_targets": 3, "failed_targets": 0, "partial_jobs": 0, "total_retries": 0, "success_rate": 100.0, "avg_scheduling_delay_seconds": 1.2},
        "top_posts": [
            {"post_id": str(uuid.uuid4()), "caption_preview": "+FORMULA()", "platform": "LINKEDIN", "account_name": "Acme LI", "published_at": "2026-12-10", "impressions": 500, "reach": None, "engagements": 30, "engagement_rate": 6.0}
        ],
        "accounts": [],
        "campaigns": [],
        "coverage_notes": ["Reach is not deduplicated across platforms."],
    }

    for fmt in (ReportFormat.CSV, ReportFormat.XLSX, ReportFormat.PDF):
        rep = AnalyticsReport(
            id=uuid.uuid4(),
            organization_id=org_id,
            name="Q4 Report",
            report_type=ReportType.ORGANIZATION_PERFORMANCE,
            file_format=fmt,
            status=ReportStatus.GENERATING,
            date_from=date(2026, 12, 1),
            date_to=date(2026, 12, 22),
            timezone="UTC",
        )
        path_str, size = generate_report_file(rep, snapshot)
        assert size > 0
        assert Path(path_str).exists()
        if fmt == ReportFormat.CSV:
            content = Path(path_str).read_text(encoding="utf-8-sig")
            assert "'=MaliciousTitle" in content
            assert "'+FORMULA()" in content
        elif fmt == ReportFormat.XLSX:
            wb = load_workbook(path_str)
            assert "Overview" in wb.sheetnames
            assert "Metric Definitions" in wb.sheetnames
            assert wb["Post Analytics"].cell(row=2, column=2).value == "'+FORMULA()"
        elif fmt == ReportFormat.PDF:
            assert Path(path_str).read_bytes().startswith(b"%PDF")

    get_settings.cache_clear()
