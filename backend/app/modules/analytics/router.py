from datetime import date, timedelta
import os
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.analytics import service as analytics_service
from app.modules.analytics.schemas import (
    AccountAnalyticsDetailResponse,
    AccountAnalyticsItem,
    AnalyticsOverviewResponse,
    CampaignAnalyticsResponse,
    CapabilityItem,
    HistoricalCoverageItem,
    ManualRefreshRequest,
    PerformanceComparisonRequest,
    PerformanceComparisonResponse,
    PlatformPerformanceItem,
    PostAnalyticsDetailResponse,
    PostAnalyticsListResponse,
    PublishingSummaryRead,
    ReportCreateRequest,
    ReportListResponse,
    ReportRead,
    SyncJobRead,
    SyncStatusResponse,
)
from app.modules.permissions.dependencies import OrgContext, require_permission, require_permissions
from app.modules.social_accounts.models import SocialPlatform

analytics_router = APIRouter(
    prefix="/organizations/{organization_id}/analytics",
    tags=["Analytics"],
)

reports_router = APIRouter(
    prefix="/organizations/{organization_id}/reports",
    tags=["Reports"],
)


def _default_dates(date_from: date | None, date_to: date | None) -> tuple[date, date]:
    end = date_to or date.today()
    start = date_from or (end - timedelta(days=29))
    return start, end


@analytics_router.get("/overview", response_model=AnalyticsOverviewResponse)
async def get_analytics_overview_endpoint(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    platforms: list[SocialPlatform] | None = Query(default=None),
    account_ids: list[uuid.UUID] | None = Query(default=None),
    campaign_id: uuid.UUID | None = Query(default=None),
    org_ctx: OrgContext = Depends(
        require_permissions("analytics.read", "analytics.organization.read", require_all=True)
    ),
    db: AsyncSession = Depends(get_db),
):
    d_from, d_to = _default_dates(date_from, date_to)
    return await analytics_service.get_analytics_overview(
        db,
        org_ctx,
        date_from=d_from,
        date_to=d_to,
        platforms=platforms,
        account_ids=account_ids,
        campaign_id=campaign_id,
    )


@analytics_router.get("/platforms", response_model=list[PlatformPerformanceItem])
async def get_platform_analytics_endpoint(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    platforms: list[SocialPlatform] | None = Query(default=None),
    account_ids: list[uuid.UUID] | None = Query(default=None),
    campaign_id: uuid.UUID | None = Query(default=None),
    org_ctx: OrgContext = Depends(
        require_permissions("analytics.read", "analytics.platform.read", require_all=True)
    ),
    db: AsyncSession = Depends(get_db),
):
    d_from, d_to = _default_dates(date_from, date_to)
    return await analytics_service.get_platform_analytics(
        db,
        org_ctx,
        date_from=d_from,
        date_to=d_to,
        platforms=platforms,
        account_ids=account_ids,
        campaign_id=campaign_id,
    )


@analytics_router.get("/accounts", response_model=list[AccountAnalyticsItem])
async def get_account_analytics_list_endpoint(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    platforms: list[SocialPlatform] | None = Query(default=None),
    org_ctx: OrgContext = Depends(
        require_permissions("analytics.read", "analytics.account.read", require_all=True)
    ),
    db: AsyncSession = Depends(get_db),
):
    d_from, d_to = _default_dates(date_from, date_to)
    return await analytics_service.get_account_analytics_list(
        db, org_ctx, d_from, d_to, platforms=platforms
    )


@analytics_router.get("/accounts/{social_account_id}", response_model=AccountAnalyticsDetailResponse)
async def get_account_analytics_detail_endpoint(
    social_account_id: uuid.UUID,
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    org_ctx: OrgContext = Depends(
        require_permissions("analytics.read", "analytics.account.read", require_all=True)
    ),
    db: AsyncSession = Depends(get_db),
):
    d_from, d_to = _default_dates(date_from, date_to)
    return await analytics_service.get_account_analytics_detail(
        db, org_ctx, social_account_id, d_from, d_to
    )


@analytics_router.get("/posts", response_model=PostAnalyticsListResponse)
async def get_post_analytics_list_endpoint(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    platforms: list[SocialPlatform] | None = Query(default=None),
    account_ids: list[uuid.UUID] | None = Query(default=None),
    campaign_id: uuid.UUID | None = Query(default=None),
    search: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    org_ctx: OrgContext = Depends(
        require_permissions("analytics.read", "analytics.post.read", require_all=True)
    ),
    db: AsyncSession = Depends(get_db),
):
    d_from, d_to = _default_dates(date_from, date_to)
    return await analytics_service.get_post_analytics_list(
        db,
        org_ctx,
        date_from=d_from,
        date_to=d_to,
        platforms=platforms,
        account_ids=account_ids,
        campaign_id=campaign_id,
        search=search,
        page=page,
        page_size=page_size,
    )


@analytics_router.get("/posts/{post_id}", response_model=PostAnalyticsDetailResponse)
async def get_post_analytics_detail_endpoint(
    post_id: uuid.UUID,
    org_ctx: OrgContext = Depends(
        require_permissions("analytics.read", "analytics.post.read", require_all=True)
    ),
    db: AsyncSession = Depends(get_db),
):
    return await analytics_service.get_post_analytics_detail(db, org_ctx, post_id)


@analytics_router.get("/campaigns", response_model=CampaignAnalyticsResponse)
async def get_campaign_analytics_endpoint(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    campaign_id: uuid.UUID | None = Query(default=None),
    org_ctx: OrgContext = Depends(
        require_permissions("analytics.read", "analytics.campaign.read", require_all=True)
    ),
    db: AsyncSession = Depends(get_db),
):
    d_from, d_to = _default_dates(date_from, date_to)
    return await analytics_service.get_campaign_analytics(
        db, org_ctx, date_from=d_from, date_to=d_to, campaign_id=campaign_id
    )


@analytics_router.get("/publishing", response_model=PublishingSummaryRead)
async def get_publishing_performance_endpoint(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    platforms: list[SocialPlatform] | None = Query(default=None),
    account_ids: list[uuid.UUID] | None = Query(default=None),
    campaign_id: uuid.UUID | None = Query(default=None),
    org_ctx: OrgContext = Depends(
        require_permissions("analytics.read", "analytics.publishing.read", require_all=True)
    ),
    db: AsyncSession = Depends(get_db),
):
    d_from, d_to = _default_dates(date_from, date_to)
    return await analytics_service.get_publishing_performance(
        db,
        org_ctx,
        date_from=d_from,
        date_to=d_to,
        platforms=platforms,
        account_ids=account_ids,
        campaign_id=campaign_id,
    )


@analytics_router.post("/compare", response_model=PerformanceComparisonResponse)
async def compare_performance_endpoint(
    payload: PerformanceComparisonRequest,
    org_ctx: OrgContext = Depends(
        require_permissions("analytics.read", "analytics.compare", require_all=True)
    ),
    db: AsyncSession = Depends(get_db),
):
    return await analytics_service.compare_performance(db, org_ctx, payload)


@analytics_router.get("/capabilities", response_model=list[CapabilityItem])
async def get_capabilities_endpoint(
    org_ctx: OrgContext = Depends(require_permission("analytics.read")),
    db: AsyncSession = Depends(get_db),
):
    return await analytics_service.get_capabilities(db)


@analytics_router.get("/sync-status", response_model=SyncStatusResponse)
async def get_sync_status_endpoint(
    org_ctx: OrgContext = Depends(require_permission("analytics.read")),
    db: AsyncSession = Depends(get_db),
):
    return await analytics_service.get_sync_status(db, org_ctx)


@analytics_router.post("/sync/refresh", response_model=list[SyncJobRead])
async def request_manual_refresh_endpoint(
    payload: ManualRefreshRequest,
    org_ctx: OrgContext = Depends(
        require_permissions("analytics.read", "analytics.refresh", require_all=True)
    ),
    db: AsyncSession = Depends(get_db),
):
    return await analytics_service.request_manual_refresh(db, org_ctx, payload)


@analytics_router.get("/historical-coverage", response_model=list[HistoricalCoverageItem])
async def get_historical_coverage_endpoint(
    days: int = Query(default=90, ge=1, le=366),
    org_ctx: OrgContext = Depends(require_permission("analytics.read")),
    db: AsyncSession = Depends(get_db),
):
    return await analytics_service.get_historical_coverage(db, org_ctx, days=days)


@reports_router.post("", response_model=ReportRead, status_code=status.HTTP_201_CREATED)
async def create_report_endpoint(
    payload: ReportCreateRequest,
    org_ctx: OrgContext = Depends(
        require_permissions("reports.read", "reports.create", require_all=True)
    ),
    db: AsyncSession = Depends(get_db),
):
    return await analytics_service.create_report(db, org_ctx, payload)


@reports_router.get("", response_model=ReportListResponse)
async def list_reports_endpoint(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    org_ctx: OrgContext = Depends(require_permission("reports.read")),
    db: AsyncSession = Depends(get_db),
):
    return await analytics_service.list_reports(db, org_ctx, page=page, page_size=page_size)


@reports_router.get("/{report_id}", response_model=ReportRead)
async def get_report_detail_endpoint(
    report_id: uuid.UUID,
    org_ctx: OrgContext = Depends(require_permission("reports.read")),
    db: AsyncSession = Depends(get_db),
):
    return await analytics_service.get_report_details(db, org_ctx, report_id)


@reports_router.get("/{report_id}/download")
async def download_report_endpoint(
    report_id: uuid.UUID,
    org_ctx: OrgContext = Depends(require_permission("reports.read")),
    db: AsyncSession = Depends(get_db),
):
    report = await analytics_service.get_report_for_download(db, org_ctx, report_id)
    if not report.storage_path or not os.path.exists(report.storage_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report file missing from storage.")
    ext = report.file_format.value.lower()
    media_type_map = {
        "pdf": "application/pdf",
        "csv": "text/csv",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }
    safe_name = "".join(c if c.isalnum() or c in "-_ " else "_" for c in report.name).strip() or "report"
    return FileResponse(
        path=report.storage_path,
        media_type=media_type_map.get(ext, "application/octet-stream"),
        filename=f"{safe_name}.{ext}",
    )


@reports_router.post("/{report_id}/retry", response_model=ReportRead)
async def retry_report_endpoint(
    report_id: uuid.UUID,
    org_ctx: OrgContext = Depends(
        require_permissions("reports.read", "reports.retry", require_all=True)
    ),
    db: AsyncSession = Depends(get_db),
):
    return await analytics_service.retry_report(db, org_ctx, report_id)


@reports_router.delete("/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_report_endpoint(
    report_id: uuid.UUID,
    org_ctx: OrgContext = Depends(
        require_permissions("reports.read", "reports.delete", require_all=True)
    ),
    db: AsyncSession = Depends(get_db),
):
    await analytics_service.delete_report(db, org_ctx, report_id)
