from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
import logging
from typing import Any
import uuid
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from sqlalchemy import Select, and_, func, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.integrations.analytics.adapters import MetricDataPoint, get_analytics_adapter
from app.integrations.analytics.capabilities import (
    METRIC_DEFINITIONS,
    get_static_capabilities_payload,
    seed_analytics_capabilities,
)
from app.modules.analytics.cache import (
    check_analytics_account_rate_limit,
    check_and_set_refresh_cooldown,
    get_cached_analytics_payload,
    invalidate_org_analytics_cache,
    set_cached_analytics_payload,
)
from app.modules.analytics.calculations import (
    latest_cumulative_value,
    safe_engagement_rate,
    safe_follower_growth,
    safe_percentage_change,
    safe_publishing_success_rate,
    sum_nullable,
    total_engagements_from_components,
)
from app.modules.analytics.models import (
    AccountMetricSnapshot,
    AnalyticsMetricCapability,
    AnalyticsReport,
    AnalyticsScope,
    AnalyticsSyncAttempt,
    AnalyticsSyncJob,
    AnalyticsSyncStatus,
    AnalyticsSyncType,
    MetricAggregationType,
    MetricAvailabilityStatus,
    PostMetricSnapshot,
    ReportFormat,
    ReportStatus,
    ReportType,
)
from app.modules.analytics.report_generator import generate_report_file
from app.modules.analytics.schemas import (
    AccountAnalyticsDetailResponse,
    AccountAnalyticsItem,
    AnalyticsOverviewResponse,
    AnalyticsTrendPoint,
    CampaignAnalyticsItem,
    CampaignAnalyticsResponse,
    CapabilityItem,
    ComparisonEntityMetrics,
    HistoricalCoverageItem,
    ManualRefreshRequest,
    MetricValueRead,
    PerformanceComparisonRequest,
    PerformanceComparisonResponse,
    PlatformPerformanceItem,
    PostAnalyticsDetailResponse,
    PostAnalyticsListResponse,
    PostAnalyticsRow,
    PublishingSummaryRead,
    ReportCreateRequest,
    ReportListResponse,
    ReportRead,
    SyncJobRead,
    SyncStatusResponse,
)
from app.modules.audit.service import OrganizationAuditEventType, log_organization_event
from app.modules.notifications.models import (
    NotificationCategory,
    NotificationSeverity,
    NotificationType,
)
from app.modules.notifications.recipients import resolve_analytics_managers
from app.modules.notifications.triggers import notify_safely
from app.modules.campaigns.models import Campaign, CampaignMember
from app.modules.organizations.models import Membership, MembershipRole, Organization
from app.modules.permissions.dependencies import OrgContext
from app.modules.permissions.service import PermissionService
from app.modules.posts.models import Post, PostStatus
from app.modules.publishing.events import emit_publishing_event
from app.modules.publishing.models import (
    PublishingAttempt,
    PublishingJob,
    PublishingJobStatus,
    PublishingTarget,
    PublishingTargetStatus,
)
from app.modules.social_accounts.models import (
    SocialAccount,
    SocialAccountAssignment,
    SocialAccountStatus,
    SocialPlatform,
)
from app.modules.users.models import User

logger = logging.getLogger(__name__)


def _org_today(org: Organization) -> date:
    tz_name = org.timezone or "UTC"
    try:
        tz = ZoneInfo(tz_name)
    except Exception:
        tz = timezone.utc
    return datetime.now(tz).date()


def validate_date_range(date_from: date, date_to: date) -> None:
    if date_from > date_to:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="date_from must be on or before date_to.",
        )
    if (date_to - date_from).days > 366:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Date range cannot exceed 366 days.",
        )


async def get_authorized_accounts(
    db: AsyncSession,
    org_ctx: OrgContext,
    *,
    platforms: list[SocialPlatform] | None = None,
    account_ids: list[uuid.UUID] | None = None,
) -> list[SocialAccount]:
    """Return social accounts in the organization that the current member is authorized to view."""
    stmt: Select[tuple[SocialAccount]] = select(SocialAccount).where(
        SocialAccount.organization_id == org_ctx.organization.id
    )
    if platforms:
        stmt = stmt.where(SocialAccount.platform.in_(platforms))
    if account_ids:
        stmt = stmt.where(SocialAccount.id.in_(account_ids))

    if org_ctx.membership.role == MembershipRole.MEMBER:
        assigned_subq = select(SocialAccountAssignment.social_account_id).where(
            SocialAccountAssignment.organization_id == org_ctx.organization.id,
            SocialAccountAssignment.membership_id == org_ctx.membership.id,
            SocialAccountAssignment.can_view.is_(True),
        )
        stmt = stmt.where(SocialAccount.id.in_(assigned_subq))

    stmt = stmt.order_by(SocialAccount.platform.asc(), SocialAccount.account_name.asc())
    return list((await db.execute(stmt)).scalars().all())


async def _ensure_requested_scope_authorized(
    db: AsyncSession,
    org_ctx: OrgContext,
    *,
    account_ids: list[uuid.UUID] | None = None,
    campaign_id: uuid.UUID | None = None,
) -> None:
    """Reject explicit account_ids or campaign_id that the member cannot access."""
    if org_ctx.membership.role != MembershipRole.MEMBER:
        return
    if account_ids:
        authorized = await get_authorized_accounts(db, org_ctx)
        auth_ids = {a.id for a in authorized}
        if not set(account_ids).issubset(auth_ids):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to access analytics for one or more requested social accounts.",
            )
    if campaign_id:
        allowed_campaign_ids = await get_authorized_campaign_ids(db, org_ctx)
        if allowed_campaign_ids is not None and campaign_id not in allowed_campaign_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to access analytics for this campaign.",
            )


async def get_authorized_campaign_ids(
    db: AsyncSession,
    org_ctx: OrgContext,
) -> list[uuid.UUID] | None:
    """For MEMBER, restrict campaigns to assigned ones; OWNER/ADMIN see all org campaigns."""
    if org_ctx.membership.role in (MembershipRole.OWNER, MembershipRole.ADMIN):
        return None
    rows = (
        await db.execute(
            select(CampaignMember.campaign_id).where(
                CampaignMember.membership_id == org_ctx.membership.id
            )
        )
    ).scalars().all()
    return list(rows)


async def _get_publishing_summary(
    db: AsyncSession,
    organization_id: uuid.UUID,
    authorized_account_ids: list[uuid.UUID],
    date_from: date,
    date_to: date,
    campaign_id: uuid.UUID | None = None,
    platforms: list[SocialPlatform] | None = None,
) -> PublishingSummaryRead:
    if not authorized_account_ids:
        return PublishingSummaryRead()

    start_dt = datetime.combine(date_from, datetime.min.time(), tzinfo=timezone.utc)
    end_dt = datetime.combine(date_to, datetime.max.time(), tzinfo=timezone.utc)

    target_stmt = (
        select(PublishingTarget)
        .join(PublishingJob, PublishingJob.id == PublishingTarget.publishing_job_id)
        .join(Post, Post.id == PublishingJob.post_id)
        .where(
            PublishingTarget.organization_id == organization_id,
            PublishingTarget.social_account_id.in_(authorized_account_ids),
            PublishingTarget.created_at >= start_dt,
            PublishingTarget.created_at <= end_dt,
        )
    )
    if campaign_id:
        target_stmt = target_stmt.where(Post.campaign_id == campaign_id)
    if platforms:
        target_stmt = target_stmt.where(PublishingTarget.platform.in_(platforms))

    targets = list((await db.execute(target_stmt)).scalars().all())
    if not targets:
        return PublishingSummaryRead()

    job_ids = {t.publishing_job_id for t in targets}
    jobs = list(
        (
            await db.execute(
                select(PublishingJob).where(PublishingJob.id.in_(job_ids))
            )
        )
        .scalars()
        .all()
    )
    partial_jobs = sum(
        1 for j in jobs if j.status == PublishingJobStatus.PARTIALLY_PUBLISHED
    )

    # Exclude pending/cancelled from terminal failure counts
    successful_targets = sum(1 for t in targets if t.status == PublishingTargetStatus.PUBLISHED)
    failed_targets = sum(
        1
        for t in targets
        if t.status in (PublishingTargetStatus.FAILED, PublishingTargetStatus.VERIFICATION_REQUIRED)
    )
    eligible_terminal = successful_targets + failed_targets
    total_retries = sum(max(0, (t.attempt_count or 0) - 1) for t in targets)

    delays: list[float] = []
    failure_counts: dict[str, int] = defaultdict(int)
    for t in targets:
        if t.published_at and t.scheduled_for:
            delays.append(max(0.0, (t.published_at - t.scheduled_for).total_seconds()))
        if t.status in (PublishingTargetStatus.FAILED, PublishingTargetStatus.VERIFICATION_REQUIRED):
            reason = t.error_category or t.sanitized_error_message or "Unknown error"
            failure_counts[str(reason)[:80]] += 1

    return PublishingSummaryRead(
        total_requests=len(jobs),
        total_targets=len(targets),
        successful_targets=successful_targets,
        failed_targets=failed_targets,
        partial_jobs=partial_jobs,
        total_retries=total_retries,
        success_rate=safe_publishing_success_rate(successful_targets, eligible_terminal),
        avg_scheduling_delay_seconds=round(sum(delays) / len(delays), 2) if delays else None,
        failure_reasons=[
            {"reason": k, "count": v}
            for k, v in sorted(failure_counts.items(), key=lambda item: -item[1])
        ],
    )


async def _load_snapshots_for_period(
    db: AsyncSession,
    organization_id: uuid.UUID,
    account_ids: list[uuid.UUID],
    date_from: date,
    date_to: date,
    campaign_id: uuid.UUID | None = None,
):
    if not account_ids:
        return [], []

    acct_stmt = select(AccountMetricSnapshot).where(
        AccountMetricSnapshot.organization_id == organization_id,
        AccountMetricSnapshot.social_account_id.in_(account_ids),
        AccountMetricSnapshot.reporting_date >= date_from,
        AccountMetricSnapshot.reporting_date <= date_to,
    )
    post_stmt = select(PostMetricSnapshot).where(
        PostMetricSnapshot.organization_id == organization_id,
        PostMetricSnapshot.social_account_id.in_(account_ids),
        PostMetricSnapshot.reporting_date >= date_from,
        PostMetricSnapshot.reporting_date <= date_to,
    )
    if campaign_id:
        post_stmt = post_stmt.where(PostMetricSnapshot.campaign_id == campaign_id)

    acct_rows = list((await db.execute(acct_stmt)).scalars().all())
    post_rows = list((await db.execute(post_stmt)).scalars().all())
    return acct_rows, post_rows


def _aggregate_metrics_from_rows(
    acct_rows: list[AccountMetricSnapshot],
    post_rows: list[PostMetricSnapshot],
    published_posts_count: int,
) -> tuple[dict[str, float | None], list[AnalyticsTrendPoint]]:
    """Aggregate metrics respecting PERIOD vs CUMULATIVE/POINT_IN_TIME semantics."""
    by_date: dict[date, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    cumulative_latest_post: dict[tuple[str, str], tuple[date, float]] = {}
    follower_points: dict[uuid.UUID, list[tuple[date, float]]] = defaultdict(list)

    for row in acct_rows:
        if row.metric_value is None:
            continue
        if row.metric_key == "followers" or row.metric_type == MetricAggregationType.POINT_IN_TIME:
            follower_points[row.social_account_id].append((row.reporting_date, row.metric_value))
            by_date[row.reporting_date]["followers"].append(row.metric_value)
        else:
            by_date[row.reporting_date][row.metric_key].append(row.metric_value)

    for row in post_rows:
        if row.metric_value is None:
            continue
        if row.metric_type == MetricAggregationType.CUMULATIVE:
            key = (f"{row.social_account_id}:{row.external_post_id}", row.metric_key)
            prev = cumulative_latest_post.get(key)
            if prev is None or row.reporting_date >= prev[0]:
                cumulative_latest_post[key] = (row.reporting_date, row.metric_value)
        else:
            by_date[row.reporting_date][row.metric_key].append(row.metric_value)

    # Fold latest cumulative post values into their latest reporting date
    for (_post_key, metric_key), (rep_date, val) in cumulative_latest_post.items():
        by_date[rep_date][metric_key].append(val)

    totals: dict[str, list[float]] = defaultdict(list)
    trends: list[AnalyticsTrendPoint] = []
    for rep_date in sorted(by_date.keys()):
        day_map = by_date[rep_date]
        impressions = sum_nullable(day_map.get("impressions", []))
        reach = sum_nullable(day_map.get("reach", []))
        likes = sum_nullable(day_map.get("likes", []))
        comments = sum_nullable(day_map.get("comments", []))
        shares = sum_nullable(day_map.get("shares", []))
        saves = sum_nullable(day_map.get("saves", []))
        clicks = sum_nullable(day_map.get("clicks", []))
        followers = sum_nullable(day_map.get("followers", []))
        engagements = total_engagements_from_components(
            likes=likes, comments=comments, shares=shares, saves=saves, clicks=clicks
        )

        for k, v in (
            ("impressions", impressions),
            ("reach", reach),
            ("likes", likes),
            ("comments", comments),
            ("shares", shares),
            ("saves", saves),
            ("clicks", clicks),
            ("engagements", engagements),
        ):
            if v is not None:
                totals[k].append(v)

        trends.append(
            AnalyticsTrendPoint(
                date=rep_date,
                impressions=impressions,
                reach=reach,
                engagements=engagements,
                likes=likes,
                comments=comments,
                shares=shares,
                saves=saves,
                clicks=clicks,
                followers=followers,
            )
        )

    total_impressions = sum_nullable(totals.get("impressions", []))
    total_reach = sum_nullable(totals.get("reach", []))
    total_engagements = sum_nullable(totals.get("engagements", []))
    total_clicks = sum_nullable(totals.get("clicks", []))
    eng_rate = safe_engagement_rate(total_engagements, total_impressions)

    growth_values: list[float] = []
    for pts in follower_points.values():
        if len(pts) >= 2:
            pts.sort(key=lambda item: item[0])
            g = safe_follower_growth(pts[0][1], pts[-1][1])
            if g is not None:
                growth_values.append(g)
    follower_growth = sum_nullable(growth_values)

    summary = {
        "impressions": total_impressions,
        "reach": total_reach,
        "engagements": total_engagements,
        "engagement_rate": eng_rate,
        "clicks": total_clicks,
        "follower_growth": follower_growth,
        "published_posts": float(published_posts_count),
    }
    return summary, trends


async def _get_post_analytics_rows(
    db: AsyncSession,
    org_ctx: OrgContext,
    authorized_account_ids: list[uuid.UUID],
    date_from: date,
    date_to: date,
    campaign_id: uuid.UUID | None = None,
    platforms: list[SocialPlatform] | None = None,
    search: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[PostAnalyticsRow], int]:
    if not authorized_account_ids:
        return [], 0

    start_dt = datetime.combine(date_from, datetime.min.time(), tzinfo=timezone.utc)
    end_dt = datetime.combine(date_to, datetime.max.time(), tzinfo=timezone.utc)

    base_stmt = (
        select(PublishingTarget, Post, SocialAccount, Campaign, User)
        .join(PublishingJob, PublishingJob.id == PublishingTarget.publishing_job_id)
        .join(Post, Post.id == PublishingJob.post_id)
        .join(SocialAccount, SocialAccount.id == PublishingTarget.social_account_id)
        .outerjoin(Campaign, Campaign.id == Post.campaign_id)
        .outerjoin(User, User.id == Post.created_by)
        .where(
            PublishingTarget.organization_id == org_ctx.organization.id,
            PublishingTarget.social_account_id.in_(authorized_account_ids),
            PublishingTarget.status == PublishingTargetStatus.PUBLISHED,
            PublishingTarget.published_at.is_not(None),
            PublishingTarget.published_at >= start_dt,
            PublishingTarget.published_at <= end_dt,
        )
    )
    if campaign_id:
        base_stmt = base_stmt.where(Post.campaign_id == campaign_id)
    if platforms:
        base_stmt = base_stmt.where(PublishingTarget.platform.in_(platforms))
    if search and search.strip():
        q = f"%{search.strip()}%"
        base_stmt = base_stmt.where(
            or_(Post.caption.ilike(q), SocialAccount.account_name.ilike(q))
        )

    total = (
        await db.execute(select(func.count()).select_from(base_stmt.subquery()))
    ).scalar_one()

    rows = (
        await db.execute(
            base_stmt.order_by(PublishingTarget.published_at.desc())
            .offset(offset)
            .limit(limit)
        )
    ).all()

    if not rows:
        return [], total

    target_ids = [t.id for t, _, _, _, _ in rows]
    ext_ids = [t.external_post_id for t, _, _, _, _ in rows if t.external_post_id]
    snap_stmt = select(PostMetricSnapshot).where(
        PostMetricSnapshot.organization_id == org_ctx.organization.id,
        or_(
            PostMetricSnapshot.publishing_target_id.in_(target_ids),
            PostMetricSnapshot.external_post_id.in_(ext_ids) if ext_ids else False,
        ),
    )
    snaps = list((await db.execute(snap_stmt)).scalars().all())
    snap_map: dict[str, dict[str, float | None]] = defaultdict(dict)
    for s in snaps:
        key = str(s.publishing_target_id or s.external_post_id)
        if s.metric_value is not None:
            snap_map[key][s.metric_key] = s.metric_value

    items: list[PostAnalyticsRow] = []
    for target, post, acct, camp, author in rows:
        m = snap_map.get(str(target.id)) or (
            snap_map.get(str(target.external_post_id)) if target.external_post_id else {}
        ) or {}
        impressions = m.get("impressions")
        reach = m.get("reach")
        likes = m.get("likes")
        comments = m.get("comments")
        shares = m.get("shares")
        saves = m.get("saves")
        clicks = m.get("clicks")
        engagements = total_engagements_from_components(
            likes=likes, comments=comments, shares=shares, saves=saves, clicks=clicks
        )
        items.append(
            PostAnalyticsRow(
                post_id=post.id,
                publishing_target_id=target.id,
                external_post_id=target.external_post_id,
                external_post_url=target.external_post_url,
                caption_preview=(post.caption or "")[:140],
                platform=target.platform,
                social_account_id=acct.id,
                account_name=acct.account_name,
                campaign_id=camp.id if camp else None,
                campaign_name=camp.name if camp else None,
                author_name=author.full_name if author else None,
                published_at=target.published_at,
                impressions=impressions,
                reach=reach,
                engagements=engagements,
                engagement_rate=safe_engagement_rate(engagements, impressions),
                likes=likes,
                comments=comments,
                shares=shares,
                saves=saves,
                clicks=clicks,
                availability_note=None if m else "Awaiting provider metric synchronization for this post.",
            )
        )
    return items, total


async def get_platform_analytics(
    db: AsyncSession,
    org_ctx: OrgContext,
    *,
    date_from: date,
    date_to: date,
    platforms: list[SocialPlatform] | None = None,
    account_ids: list[uuid.UUID] | None = None,
    campaign_id: uuid.UUID | None = None,
) -> list[PlatformPerformanceItem]:
    validate_date_range(date_from, date_to)
    await _ensure_requested_scope_authorized(
        db, org_ctx, account_ids=account_ids, campaign_id=campaign_id
    )
    accounts = await get_authorized_accounts(
        db, org_ctx, platforms=platforms, account_ids=account_ids
    )
    auth_ids = [a.id for a in accounts]
    acct_rows, post_rows = await _load_snapshots_for_period(
        db, org_ctx.organization.id, auth_ids, date_from, date_to, campaign_id=campaign_id
    )
    acct_by_plat: dict[SocialPlatform, list[SocialAccount]] = defaultdict(list)
    for a in accounts:
        acct_by_plat[a.platform].append(a)

    platform_breakdown: list[PlatformPerformanceItem] = []
    for plat, plat_accts in acct_by_plat.items():
        p_ids = {a.id for a in plat_accts}
        p_acct_rows = [r for r in acct_rows if r.social_account_id in p_ids]
        p_post_rows = [r for r in post_rows if r.social_account_id in p_ids]
        p_pub = await _get_publishing_summary(
            db, org_ctx.organization.id, list(p_ids), date_from, date_to, campaign_id=campaign_id, platforms=[plat]
        )
        p_agg, _ = _aggregate_metrics_from_rows(p_acct_rows, p_post_rows, p_pub.successful_targets)
        platform_breakdown.append(
            PlatformPerformanceItem(
                platform=plat,
                connected_accounts=len(plat_accts),
                published_posts=p_pub.successful_targets,
                impressions=p_agg.get("impressions"),
                reach=p_agg.get("reach"),
                engagements=p_agg.get("engagements"),
                engagement_rate=p_agg.get("engagement_rate"),
                clicks=p_agg.get("clicks"),
                availability_note=(
                    "Platform metrics reflect available provider snapshots; N/A indicates unsupported or unsynced metrics."
                ),
            )
        )
    return platform_breakdown


async def get_publishing_performance(
    db: AsyncSession,
    org_ctx: OrgContext,
    *,
    date_from: date,
    date_to: date,
    platforms: list[SocialPlatform] | None = None,
    account_ids: list[uuid.UUID] | None = None,
    campaign_id: uuid.UUID | None = None,
) -> PublishingSummaryRead:
    validate_date_range(date_from, date_to)
    await _ensure_requested_scope_authorized(
        db, org_ctx, account_ids=account_ids, campaign_id=campaign_id
    )
    accounts = await get_authorized_accounts(
        db, org_ctx, platforms=platforms, account_ids=account_ids
    )
    return await _get_publishing_summary(
        db,
        org_ctx.organization.id,
        [a.id for a in accounts],
        date_from,
        date_to,
        campaign_id=campaign_id,
        platforms=platforms,
    )


async def get_analytics_overview(
    db: AsyncSession,
    org_ctx: OrgContext,
    *,
    date_from: date,
    date_to: date,
    platforms: list[SocialPlatform] | None = None,
    account_ids: list[uuid.UUID] | None = None,
    campaign_id: uuid.UUID | None = None,
) -> AnalyticsOverviewResponse:
    validate_date_range(date_from, date_to)
    await _ensure_requested_scope_authorized(
        db, org_ctx, account_ids=account_ids, campaign_id=campaign_id
    )
    cache_params = {
        "user": str(org_ctx.auth.user.id),
        "role": org_ctx.membership.role.value,
        "date_from": date_from.isoformat(),
        "date_to": date_to.isoformat(),
        "platforms": [p.value for p in platforms] if platforms else [],
        "account_ids": [str(a) for a in account_ids] if account_ids else [],
        "campaign_id": str(campaign_id) if campaign_id else None,
    }
    cached = await get_cached_analytics_payload(org_ctx.organization.id, "overview", cache_params)
    if cached is not None:
        return AnalyticsOverviewResponse.model_validate(cached)

    accounts = await get_authorized_accounts(
        db, org_ctx, platforms=platforms, account_ids=account_ids
    )
    auth_ids = [a.id for a in accounts]

    period_days = (date_to - date_from).days + 1
    prev_to = date_from - timedelta(days=1)
    prev_from = prev_to - timedelta(days=period_days - 1)

    acct_rows, post_rows = await _load_snapshots_for_period(
        db, org_ctx.organization.id, auth_ids, date_from, date_to, campaign_id=campaign_id
    )
    prev_acct_rows, prev_post_rows = await _load_snapshots_for_period(
        db, org_ctx.organization.id, auth_ids, prev_from, prev_to, campaign_id=campaign_id
    )

    pub_summary = await _get_publishing_summary(
        db, org_ctx.organization.id, auth_ids, date_from, date_to, campaign_id=campaign_id, platforms=platforms
    )
    prev_pub_summary = await _get_publishing_summary(
        db, org_ctx.organization.id, auth_ids, prev_from, prev_to, campaign_id=campaign_id, platforms=platforms
    )

    cur_agg, trends = _aggregate_metrics_from_rows(
        acct_rows, post_rows, pub_summary.successful_targets
    )
    prev_agg, _ = _aggregate_metrics_from_rows(
        prev_acct_rows, prev_post_rows, prev_pub_summary.successful_targets
    )

    def _build_kpi(key: str, reason_if_missing: str) -> MetricValueRead:
        val = cur_agg.get(key)
        prev_val = prev_agg.get(key)
        avail = MetricAvailabilityStatus.AVAILABLE if val is not None else MetricAvailabilityStatus.UNAVAILABLE
        return MetricValueRead(
            value=val,
            previous_value=prev_val,
            change_percent=safe_percentage_change(val, prev_val),
            availability=avail,
            reason=None if val is not None else reason_if_missing,
            definition=METRIC_DEFINITIONS.get(key, ""),
        )

    kpis = {
        "impressions": _build_kpi("impressions", "No impression snapshots synchronized for the selected period."),
        "reach": _build_kpi("reach", "Reach is not available across all connected platforms in this range."),
        "engagements": _build_kpi("engagements", "No engagement snapshots synchronized for the selected period."),
        "engagement_rate": _build_kpi("engagement_rate", "Requires both impressions and engagements."),
        "follower_growth": _build_kpi("follower_growth", "Requires at least two follower snapshots in the reporting window."),
        "published_posts": _build_kpi("published_posts", "No published targets in this period."),
    }

    # Platform breakdown
    acct_by_plat: dict[SocialPlatform, list[SocialAccount]] = defaultdict(list)
    for a in accounts:
        acct_by_plat[a.platform].append(a)

    platform_breakdown: list[PlatformPerformanceItem] = []
    for plat, plat_accts in acct_by_plat.items():
        p_ids = {a.id for a in plat_accts}
        p_acct_rows = [r for r in acct_rows if r.social_account_id in p_ids]
        p_post_rows = [r for r in post_rows if r.social_account_id in p_ids]
        p_pub = await _get_publishing_summary(
            db, org_ctx.organization.id, list(p_ids), date_from, date_to, campaign_id=campaign_id, platforms=[plat]
        )
        p_agg, _ = _aggregate_metrics_from_rows(p_acct_rows, p_post_rows, p_pub.successful_targets)
        platform_breakdown.append(
            PlatformPerformanceItem(
                platform=plat,
                connected_accounts=len(plat_accts),
                published_posts=p_pub.successful_targets,
                impressions=p_agg.get("impressions"),
                reach=p_agg.get("reach"),
                engagements=p_agg.get("engagements"),
                engagement_rate=p_agg.get("engagement_rate"),
                clicks=p_agg.get("clicks"),
                availability_note=(
                    "Platform metrics reflect available provider snapshots; N/A indicates unsupported or unsynced metrics."
                ),
            )
        )

    top_posts, _ = await _get_post_analytics_rows(
        db,
        org_ctx,
        auth_ids,
        date_from,
        date_to,
        campaign_id=campaign_id,
        platforms=platforms,
        limit=10,
        offset=0,
    )

    last_sync = (
        await db.execute(
            select(func.max(AnalyticsSyncJob.completed_at)).where(
                AnalyticsSyncJob.organization_id == org_ctx.organization.id,
                AnalyticsSyncJob.status.in_(
                    [AnalyticsSyncStatus.UP_TO_DATE, AnalyticsSyncStatus.PARTIALLY_SYNCHRONIZED]
                ),
            )
        )
    ).scalar_one_or_none()

    coverage_notes = [
        "Reach is summed from platform-reported figures and does not represent deduplicated unique cross-platform audience.",
        "Unavailable metrics are shown as N/A rather than zero.",
    ]

    resp = AnalyticsOverviewResponse(
        date_from=date_from,
        date_to=date_to,
        timezone=org_ctx.organization.timezone or "UTC",
        last_synced_at=last_sync,
        kpis=kpis,
        trends=trends,
        platform_breakdown=platform_breakdown,
        publishing_summary=pub_summary,
        top_posts=top_posts,
        coverage_notes=coverage_notes,
    )
    await set_cached_analytics_payload(
        org_ctx.organization.id, "overview", cache_params, resp.model_dump(mode="json")
    )
    return resp


async def get_account_analytics_list(
    db: AsyncSession,
    org_ctx: OrgContext,
    date_from: date,
    date_to: date,
    platforms: list[SocialPlatform] | None = None,
) -> list[AccountAnalyticsItem]:
    validate_date_range(date_from, date_to)
    accounts = await get_authorized_accounts(db, org_ctx, platforms=platforms)
    if not accounts:
        return []

    items: list[AccountAnalyticsItem] = []
    for acct in accounts:
        acct_rows, post_rows = await _load_snapshots_for_period(
            db, org_ctx.organization.id, [acct.id], date_from, date_to
        )
        pub = await _get_publishing_summary(
            db, org_ctx.organization.id, [acct.id], date_from, date_to
        )
        agg, _ = _aggregate_metrics_from_rows(acct_rows, post_rows, pub.successful_targets)

        latest_job = (
            await db.execute(
                select(AnalyticsSyncJob)
                .where(
                    AnalyticsSyncJob.organization_id == org_ctx.organization.id,
                    AnalyticsSyncJob.social_account_id == acct.id,
                )
                .order_by(AnalyticsSyncJob.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()

        earliest = (
            await db.execute(
                select(func.min(AccountMetricSnapshot.reporting_date)).where(
                    AccountMetricSnapshot.organization_id == org_ctx.organization.id,
                    AccountMetricSnapshot.social_account_id == acct.id,
                )
            )
        ).scalar_one_or_none()

        latest_followers = latest_cumulative_value(
            [(r.reporting_date, r.metric_value) for r in acct_rows if r.metric_key == "followers"]
        )

        items.append(
            AccountAnalyticsItem(
                social_account_id=acct.id,
                account_name=acct.account_name,
                account_handle=acct.username,
                avatar_url=acct.profile_image_url,
                platform=acct.platform,
                status=acct.status.value,
                last_synced_at=latest_job.completed_at if latest_job else None,
                sync_status=latest_job.status if latest_job else AnalyticsSyncStatus.UP_TO_DATE,
                followers=latest_followers,
                follower_growth=agg.get("follower_growth"),
                impressions=agg.get("impressions"),
                reach=agg.get("reach"),
                engagements=agg.get("engagements"),
                engagement_rate=agg.get("engagement_rate"),
                published_posts=pub.successful_targets,
                earliest_available_date=earliest,
            )
        )
    return items


async def get_account_analytics_detail(
    db: AsyncSession,
    org_ctx: OrgContext,
    social_account_id: uuid.UUID,
    date_from: date,
    date_to: date,
) -> AccountAnalyticsDetailResponse:
    validate_date_range(date_from, date_to)
    accounts = await get_authorized_accounts(db, org_ctx, account_ids=[social_account_id])
    if not accounts:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Social account not found or unauthorized.")
    acct = accounts[0]
    summary_items = await get_account_analytics_list(db, org_ctx, date_from, date_to)
    item = next((x for x in summary_items if x.social_account_id == acct.id), None)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account analytics unavailable.")

    acct_rows, post_rows = await _load_snapshots_for_period(
        db, org_ctx.organization.id, [acct.id], date_from, date_to
    )
    _, trends = _aggregate_metrics_from_rows(acct_rows, post_rows, item.published_posts)
    top_posts, _ = await _get_post_analytics_rows(
        db, org_ctx, [acct.id], date_from, date_to, limit=15, offset=0
    )
    return AccountAnalyticsDetailResponse(
        account=item,
        date_from=date_from,
        date_to=date_to,
        timezone=org_ctx.organization.timezone or "UTC",
        trends=trends,
        top_posts=top_posts,
        coverage_notes=[
            "Historical coverage begins at the earliest available provider snapshot date."
        ],
    )


async def get_post_analytics_list(
    db: AsyncSession,
    org_ctx: OrgContext,
    *,
    date_from: date,
    date_to: date,
    platforms: list[SocialPlatform] | None = None,
    account_ids: list[uuid.UUID] | None = None,
    campaign_id: uuid.UUID | None = None,
    search: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> PostAnalyticsListResponse:
    validate_date_range(date_from, date_to)
    await _ensure_requested_scope_authorized(
        db, org_ctx, account_ids=account_ids, campaign_id=campaign_id
    )
    accounts = await get_authorized_accounts(db, org_ctx, platforms=platforms, account_ids=account_ids)
    auth_ids = [a.id for a in accounts]
    offset = (page - 1) * page_size
    items, total = await _get_post_analytics_rows(
        db,
        org_ctx,
        auth_ids,
        date_from,
        date_to,
        campaign_id=campaign_id,
        platforms=platforms,
        search=search,
        limit=page_size,
        offset=offset,
    )
    return PostAnalyticsListResponse(items=items, total=total, page=page, page_size=page_size)


async def get_post_analytics_detail(
    db: AsyncSession,
    org_ctx: OrgContext,
    post_id: uuid.UUID,
) -> PostAnalyticsDetailResponse:
    post = (
        await db.execute(
            select(Post).where(Post.id == post_id, Post.organization_id == org_ctx.organization.id)
        )
    ).scalar_one_or_none()
    if post is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found.")

    accounts = await get_authorized_accounts(db, org_ctx)
    auth_ids = [a.id for a in accounts]
    rows, _ = await _get_post_analytics_rows(
        db,
        org_ctx,
        auth_ids,
        date(2000, 1, 1),
        date(2100, 1, 1),
        limit=50,
        offset=0,
    )
    post_targets = [r for r in rows if r.post_id == post_id]
    if org_ctx.membership.role == MembershipRole.MEMBER:
        allowed_campaign_ids = await get_authorized_campaign_ids(db, org_ctx)
        is_author = post.created_by == org_ctx.auth.user.id
        in_allowed_campaign = (
            post.campaign_id is not None
            and allowed_campaign_ids is not None
            and post.campaign_id in allowed_campaign_ids
        )
        if not is_author and not in_allowed_campaign and not post_targets:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to view analytics for this post.",
            )
    snaps = list(
        (
            await db.execute(
                select(PostMetricSnapshot).where(
                    PostMetricSnapshot.organization_id == org_ctx.organization.id,
                    PostMetricSnapshot.post_id == post_id,
                    PostMetricSnapshot.social_account_id.in_(auth_ids) if auth_ids else False,
                )
            )
        )
        .scalars()
        .all()
    )
    _, trends = _aggregate_metrics_from_rows([], snaps, len(post_targets))
    author = (
        await db.execute(select(User).where(User.id == post.created_by))
    ).scalar_one_or_none() if post.created_by else None
    campaign = (
        await db.execute(select(Campaign).where(Campaign.id == post.campaign_id))
    ).scalar_one_or_none() if post.campaign_id else None

    return PostAnalyticsDetailResponse(
        post_id=post.id,
        caption=post.caption or "",
        author_name=author.full_name if author else None,
        campaign_id=campaign.id if campaign else None,
        campaign_name=campaign.name if campaign else None,
        targets=post_targets,
        history=trends,
    )


async def get_campaign_analytics(
    db: AsyncSession,
    org_ctx: OrgContext,
    *,
    date_from: date,
    date_to: date,
    campaign_id: uuid.UUID | None = None,
) -> CampaignAnalyticsResponse:
    validate_date_range(date_from, date_to)
    await _ensure_requested_scope_authorized(db, org_ctx, campaign_id=campaign_id)
    accounts = await get_authorized_accounts(db, org_ctx)
    auth_ids = [a.id for a in accounts]
    allowed_campaign_ids = await get_authorized_campaign_ids(db, org_ctx)

    camp_stmt = select(Campaign).where(Campaign.organization_id == org_ctx.organization.id)
    if allowed_campaign_ids is not None:
        if not allowed_campaign_ids:
            return CampaignAnalyticsResponse(campaigns=[])
        camp_stmt = camp_stmt.where(Campaign.id.in_(allowed_campaign_ids))
    campaigns = list((await db.execute(camp_stmt.order_by(Campaign.start_date.desc()))).scalars().all())

    items: list[CampaignAnalyticsItem] = []
    for c in campaigns:
        total_posts = (
            await db.execute(
                select(func.count(Post.id)).where(
                    Post.organization_id == org_ctx.organization.id,
                    Post.campaign_id == c.id,
                )
            )
        ).scalar_one()
        scheduled_posts = (
            await db.execute(
                select(func.count(Post.id)).where(
                    Post.organization_id == org_ctx.organization.id,
                    Post.campaign_id == c.id,
                    Post.status == PostStatus.SCHEDULED,
                )
            )
        ).scalar_one()
        pub_summary = await _get_publishing_summary(
            db, org_ctx.organization.id, auth_ids, date_from, date_to, campaign_id=c.id
        )
        _, post_rows = await _load_snapshots_for_period(
            db, org_ctx.organization.id, auth_ids, date_from, date_to, campaign_id=c.id
        )
        agg, _ = _aggregate_metrics_from_rows([], post_rows, pub_summary.successful_targets)
        completion = (
            round((pub_summary.successful_targets / total_posts) * 100.0, 2)
            if total_posts > 0
            else None
        )
        items.append(
            CampaignAnalyticsItem(
                campaign_id=c.id,
                name=c.name,
                objective=c.objective.value,
                status=c.status.value,
                start_date=c.start_date,
                end_date=c.end_date,
                total_posts=total_posts,
                published_posts=pub_summary.successful_targets,
                scheduled_posts=scheduled_posts,
                completion_rate=completion,
                impressions=agg.get("impressions"),
                reach=agg.get("reach"),
                engagements=agg.get("engagements"),
                engagement_rate=agg.get("engagement_rate"),
            )
        )

    selected = next((i for i in items if i.campaign_id == campaign_id), items[0] if items else None)
    trends: list[AnalyticsTrendPoint] = []
    platform_contribution: list[PlatformPerformanceItem] = []
    top_posts: list[PostAnalyticsRow] = []
    if selected:
        _, sel_rows = await _load_snapshots_for_period(
            db, org_ctx.organization.id, auth_ids, date_from, date_to, campaign_id=selected.campaign_id
        )
        _, trends = _aggregate_metrics_from_rows([], sel_rows, selected.published_posts)
        platform_contribution = await get_platform_analytics(
            db,
            org_ctx,
            date_from=date_from,
            date_to=date_to,
            campaign_id=selected.campaign_id,
        )
        top_posts, _ = await _get_post_analytics_rows(
            db, org_ctx, auth_ids, date_from, date_to, campaign_id=selected.campaign_id, limit=10
        )

    return CampaignAnalyticsResponse(
        campaigns=items,
        selected_campaign=selected,
        trends=trends,
        platform_contribution=platform_contribution,
        top_posts=top_posts,
    )


async def compare_performance(
    db: AsyncSession,
    org_ctx: OrgContext,
    payload: PerformanceComparisonRequest,
) -> PerformanceComparisonResponse:
    validate_date_range(payload.date_from, payload.date_to)
    accounts = await get_authorized_accounts(db, org_ctx)
    auth_ids = [a.id for a in accounts]

    async def _build_entity(
        entity_id: str,
        label: str,
        d_from: date,
        d_to: date,
        acct_filter: list[uuid.UUID],
        camp_filter: uuid.UUID | None = None,
        plat: SocialPlatform | None = None,
    ) -> ComparisonEntityMetrics:
        a_rows, p_rows = await _load_snapshots_for_period(
            db, org_ctx.organization.id, acct_filter, d_from, d_to, campaign_id=camp_filter
        )
        pub = await _get_publishing_summary(
            db, org_ctx.organization.id, acct_filter, d_from, d_to, campaign_id=camp_filter
        )
        agg, trends = _aggregate_metrics_from_rows(a_rows, p_rows, pub.successful_targets)
        return ComparisonEntityMetrics(
            entity_id=entity_id,
            label=label,
            platform=plat,
            impressions=agg.get("impressions"),
            reach=agg.get("reach"),
            engagements=agg.get("engagements"),
            engagement_rate=agg.get("engagement_rate"),
            clicks=agg.get("clicks"),
            published_posts=pub.successful_targets,
            trends=trends,
        )

    entity_a: ComparisonEntityMetrics | None = None
    entity_b: ComparisonEntityMetrics | None = None

    if payload.mode == "period":
        c_from = payload.compare_date_from or (
            payload.date_from - timedelta(days=(payload.date_to - payload.date_from).days + 1)
        )
        c_to = payload.compare_date_to or (payload.date_from - timedelta(days=1))
        validate_date_range(c_from, c_to)
        entity_a = await _build_entity("current", f"{payload.date_from} to {payload.date_to}", payload.date_from, payload.date_to, auth_ids)
        entity_b = await _build_entity("previous", f"{c_from} to {c_to}", c_from, c_to, auth_ids)
    elif payload.mode == "platform":
        if not payload.entity_a_id or not payload.entity_b_id:
            return PerformanceComparisonResponse(mode=payload.mode, insufficient_data_reason="Select two platforms to compare.")
        pa = SocialPlatform(payload.entity_a_id)
        pb = SocialPlatform(payload.entity_b_id)
        entity_a = await _build_entity(pa.value, pa.value, payload.date_from, payload.date_to, [a.id for a in accounts if a.platform == pa], plat=pa)
        entity_b = await _build_entity(pb.value, pb.value, payload.date_from, payload.date_to, [a.id for a in accounts if a.platform == pb], plat=pb)
    elif payload.mode == "account":
        if not payload.entity_a_id or not payload.entity_b_id:
            return PerformanceComparisonResponse(mode=payload.mode, insufficient_data_reason="Select two authorized accounts to compare.")
        id_a = uuid.UUID(payload.entity_a_id)
        id_b = uuid.UUID(payload.entity_b_id)
        acct_map = {a.id: a for a in accounts}
        if id_a not in acct_map or id_b not in acct_map:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized social account selected.")
        entity_a = await _build_entity(str(id_a), acct_map[id_a].account_name, payload.date_from, payload.date_to, [id_a], plat=acct_map[id_a].platform)
        entity_b = await _build_entity(str(id_b), acct_map[id_b].account_name, payload.date_from, payload.date_to, [id_b], plat=acct_map[id_b].platform)
    elif payload.mode == "campaign":
        if not payload.entity_a_id or not payload.entity_b_id:
            return PerformanceComparisonResponse(mode=payload.mode, insufficient_data_reason="Select two campaigns to compare.")
        ca_id = uuid.UUID(payload.entity_a_id)
        cb_id = uuid.UUID(payload.entity_b_id)
        camps = {
            c.id: c
            for c in (
                await db.execute(
                    select(Campaign).where(
                        Campaign.organization_id == org_ctx.organization.id,
                        Campaign.id.in_([ca_id, cb_id]),
                    )
                )
            )
            .scalars()
            .all()
        }
        if ca_id not in camps or cb_id not in camps:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found.")
        entity_a = await _build_entity(str(ca_id), camps[ca_id].name, payload.date_from, payload.date_to, auth_ids, camp_filter=ca_id)
        entity_b = await _build_entity(str(cb_id), camps[cb_id].name, payload.date_from, payload.date_to, auth_ids, camp_filter=cb_id)

    changes: dict[str, float | None] = {}
    insufficient = None
    if entity_a and entity_b:
        for metric in ("impressions", "reach", "engagements", "engagement_rate", "clicks"):
            changes[metric] = safe_percentage_change(
                getattr(entity_a, metric), getattr(entity_b, metric)
            )
        if (
            entity_a.impressions is None
            and entity_b.impressions is None
            and entity_a.engagements is None
            and entity_b.engagements is None
        ):
            insufficient = "Insufficient synchronized analytics data for the selected comparison."

    return PerformanceComparisonResponse(
        mode=payload.mode,
        entity_a=entity_a,
        entity_b=entity_b,
        percentage_changes=changes,
        insufficient_data_reason=insufficient,
    )


async def get_capabilities(db: AsyncSession) -> list[CapabilityItem]:
    rows = list((await db.execute(select(AnalyticsMetricCapability))).scalars().all())
    if not rows:
        return [CapabilityItem.model_validate(item) for item in get_static_capabilities_payload()]
    return [
        CapabilityItem(
            platform=r.platform,
            scope=r.scope,
            metric_key=r.metric_key,
            display_name=r.display_name,
            metric_type=r.metric_type,
            is_supported=r.is_supported,
            historical_supported=r.historical_supported,
            max_historical_days=r.max_historical_days,
            provider_tool_slug=r.provider_tool_slug,
            required_permissions=r.required_permissions or [],
            limitation_note=r.limitation_note,
        )
        for r in rows
    ]


async def get_sync_status(db: AsyncSession, org_ctx: OrgContext) -> SyncStatusResponse:
    settings = get_settings()
    today = _org_today(org_ctx.organization)
    acct_items = await get_account_analytics_list(db, org_ctx, today - timedelta(days=30), today)
    auth_ids = [a.social_account_id for a in acct_items]

    jobs_stmt = (
        select(AnalyticsSyncJob)
        .where(
            AnalyticsSyncJob.organization_id == org_ctx.organization.id,
            or_(
                AnalyticsSyncJob.social_account_id.is_(None),
                AnalyticsSyncJob.social_account_id.in_(auth_ids) if auth_ids else False,
            ),
        )
        .order_by(AnalyticsSyncJob.created_at.desc())
        .limit(20)
    )
    jobs = list((await db.execute(jobs_stmt)).scalars().all())
    acct_name_map = {a.social_account_id: a.account_name for a in acct_items}

    last_ok = next(
        (j.completed_at for j in jobs if j.status in (AnalyticsSyncStatus.UP_TO_DATE, AnalyticsSyncStatus.PARTIALLY_SYNCHRONIZED)),
        None,
    )
    overall = AnalyticsSyncStatus.UP_TO_DATE
    if any(j.status == AnalyticsSyncStatus.SYNCHRONIZING for j in jobs[:5]):
        overall = AnalyticsSyncStatus.SYNCHRONIZING
    elif any(j.status == AnalyticsSyncStatus.RATE_LIMITED for j in jobs[:5]):
        overall = AnalyticsSyncStatus.RATE_LIMITED
    elif any(j.status == AnalyticsSyncStatus.CONNECTION_REQUIRED for j in jobs[:5]):
        overall = AnalyticsSyncStatus.CONNECTION_REQUIRED
    elif any(j.status == AnalyticsSyncStatus.FAILED for j in jobs[:5]):
        overall = AnalyticsSyncStatus.FAILED

    stale_warning = None
    if last_ok and (datetime.now(timezone.utc) - last_ok).total_seconds() > settings.ANALYTICS_SYNC_INTERVAL_SECONDS * 2:
        stale_warning = "Analytics data has not synchronized recently. Trigger a manual refresh or check account connections."

    next_sched = (
        (last_ok or datetime.now(timezone.utc))
        + timedelta(seconds=settings.ANALYTICS_SYNC_INTERVAL_SECONDS)
    )

    return SyncStatusResponse(
        overall_status=overall,
        last_successful_sync_at=last_ok,
        next_scheduled_sync_at=next_sched,
        cooldown_seconds=settings.ANALYTICS_REFRESH_COOLDOWN_SECONDS,
        accounts=acct_items,
        recent_jobs=[
            SyncJobRead(
                id=j.id,
                social_account_id=j.social_account_id,
                account_name=acct_name_map.get(j.social_account_id) if j.social_account_id else "Organization",
                platform=j.platform,
                sync_type=j.sync_type,
                status=j.status,
                period_start=j.period_start,
                period_end=j.period_end,
                earliest_available_date=j.earliest_available_date,
                total_items=j.total_items,
                processed_items=j.processed_items,
                error_code=j.error_code,
                error_message=j.error_message,
                next_eligible_at=j.next_eligible_at,
                started_at=j.started_at,
                completed_at=j.completed_at,
                created_at=j.created_at,
            )
            for j in jobs
        ],
        stale_warning=stale_warning,
    )


async def request_manual_refresh(
    db: AsyncSession,
    org_ctx: OrgContext,
    payload: ManualRefreshRequest,
) -> list[SyncJobRead]:
    accounts = await get_authorized_accounts(
        db, org_ctx, account_ids=payload.social_account_ids
    )
    if not accounts:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No authorized connected social accounts found for synchronization.",
        )

    today = _org_today(org_ctx.organization)
    period_start = today - timedelta(days=payload.backfill_days if payload.include_historical_backfill else 7)
    created_jobs: list[AnalyticsSyncJob] = []

    for acct in accounts:
        if acct.status != SocialAccountStatus.CONNECTED:
            job = AnalyticsSyncJob(
                organization_id=org_ctx.organization.id,
                social_account_id=acct.id,
                platform=acct.platform,
                sync_type=AnalyticsSyncType.MANUAL,
                status=AnalyticsSyncStatus.CONNECTION_REQUIRED,
                period_start=period_start,
                period_end=today,
                error_code="CONNECTION_REQUIRED",
                error_message="Account connection is inactive or requires reconnection.",
                triggered_by=org_ctx.auth.user.id,
            )
            db.add(job)
            created_jobs.append(job)
            continue

        # Prevent overlapping sync jobs for the same account
        active_job = (
            await db.execute(
                select(AnalyticsSyncJob).where(
                    AnalyticsSyncJob.organization_id == org_ctx.organization.id,
                    AnalyticsSyncJob.social_account_id == acct.id,
                    AnalyticsSyncJob.status.in_([AnalyticsSyncStatus.QUEUED, AnalyticsSyncStatus.SYNCHRONIZING]),
                )
            )
        ).scalar_one_or_none()
        if active_job:
            created_jobs.append(active_job)
            continue

        allowed, next_eligible = await check_and_set_refresh_cooldown(org_ctx.organization.id, acct.id)
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Manual refresh cooldown active for {acct.account_name}. Next eligible at {next_eligible.isoformat() if next_eligible else 'later'}.",
            )

        job = AnalyticsSyncJob(
            organization_id=org_ctx.organization.id,
            social_account_id=acct.id,
            platform=acct.platform,
            sync_type=(
                AnalyticsSyncType.HISTORICAL_BACKFILL
                if payload.include_historical_backfill
                else AnalyticsSyncType.MANUAL
            ),
            status=AnalyticsSyncStatus.QUEUED,
            period_start=period_start,
            period_end=today,
            next_eligible_at=next_eligible,
            triggered_by=org_ctx.auth.user.id,
        )
        db.add(job)
        created_jobs.append(job)

    await db.flush()
    await log_organization_event(
        db,
        organization_id=org_ctx.organization.id,
        actor_user_id=org_ctx.auth.user.id,
        action=OrganizationAuditEventType.ANALYTICS_SYNC_REQUESTED,
        resource_type="analytics_sync",
        resource_id=str(created_jobs[0].id) if created_jobs else None,
        metadata={
            "account_count": len(created_jobs),
            "historical_backfill": payload.include_historical_backfill,
        },
    )
    await db.commit()

    # Dispatch queued jobs to dedicated analytics Celery queue
    from app.worker.tasks import sync_account_analytics_task

    for job in created_jobs:
        if job.status == AnalyticsSyncStatus.QUEUED:
            try:
                sync_account_analytics_task.apply_async(args=[str(job.id)], queue="analytics")
            except Exception as exc:
                logger.warning("Failed to dispatch analytics sync task %s: %s", job.id, exc)

    acct_name_map = {a.id: a.account_name for a in accounts}
    return [
        SyncJobRead(
            id=j.id,
            social_account_id=j.social_account_id,
            account_name=acct_name_map.get(j.social_account_id),
            platform=j.platform,
            sync_type=j.sync_type,
            status=j.status,
            period_start=j.period_start,
            period_end=j.period_end,
            earliest_available_date=j.earliest_available_date,
            total_items=j.total_items,
            processed_items=j.processed_items,
            error_code=j.error_code,
            error_message=j.error_message,
            next_eligible_at=j.next_eligible_at,
            started_at=j.started_at,
            completed_at=j.completed_at,
            created_at=j.created_at,
        )
        for j in created_jobs
    ]


async def get_historical_coverage(
    db: AsyncSession,
    org_ctx: OrgContext,
    days: int = 90,
) -> list[HistoricalCoverageItem]:
    accounts = await get_authorized_accounts(db, org_ctx)
    items: list[HistoricalCoverageItem] = []
    for acct in accounts:
        row = (
            await db.execute(
                select(
                    func.min(AccountMetricSnapshot.reporting_date),
                    func.max(AccountMetricSnapshot.reporting_date),
                    func.count(func.distinct(AccountMetricSnapshot.reporting_date)),
                ).where(
                    AccountMetricSnapshot.organization_id == org_ctx.organization.id,
                    AccountMetricSnapshot.social_account_id == acct.id,
                )
            )
        ).one()
        earliest, latest, covered = row[0], row[1], int(row[2] or 0)
        note = None
        if covered == 0:
            note = "No historical snapshots collected yet for this account."
        elif covered < days:
            note = f"Partial historical coverage ({covered} of {days} requested days); missing dates are not interpolated."
        items.append(
            HistoricalCoverageItem(
                social_account_id=acct.id,
                account_name=acct.account_name,
                platform=acct.platform,
                earliest_available_date=earliest,
                latest_available_date=latest,
                covered_days=covered,
                requested_days=days,
                partial_availability_note=note,
            )
        )
    return items


async def upsert_metric_points(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    social_account_id: uuid.UUID,
    platform: SocialPlatform,
    points: list[MetricDataPoint],
    target_lookup: dict[str, tuple[uuid.UUID | None, uuid.UUID | None, uuid.UUID | None]] | None = None,
) -> int:
    """Idempotently upsert account and post metric snapshots into PostgreSQL."""
    now = datetime.now(timezone.utc)
    count = 0
    for pt in points:
        definition = METRIC_DEFINITIONS.get(pt.metric_key, pt.metric_key)
        if pt.scope == AnalyticsScope.ACCOUNT:
            stmt = (
                pg_insert(AccountMetricSnapshot)
                .values(
                    id=uuid.uuid4(),
                    organization_id=organization_id,
                    social_account_id=social_account_id,
                    platform=platform,
                    metric_key=pt.metric_key,
                    metric_value=pt.metric_value,
                    metric_type=pt.metric_type,
                    metric_definition=definition,
                    reporting_date=pt.reporting_date,
                    collected_at=now,
                    data_source="composio",
                    availability_status=pt.availability_status,
                    availability_reason=pt.availability_reason,
                    sync_status=AnalyticsSyncStatus.UP_TO_DATE,
                )
                .on_conflict_do_update(
                    constraint="uq_account_metric_snapshot",
                    set_={
                        "metric_value": pt.metric_value,
                        "collected_at": now,
                        "availability_status": pt.availability_status,
                        "availability_reason": pt.availability_reason,
                        "sync_status": AnalyticsSyncStatus.UP_TO_DATE,
                    },
                )
            )
            await db.execute(stmt)
            count += 1
        elif pt.scope == AnalyticsScope.POST and pt.external_post_id:
            post_id, target_id, camp_id = (target_lookup or {}).get(
                pt.external_post_id, (None, None, None)
            )
            stmt = (
                pg_insert(PostMetricSnapshot)
                .values(
                    id=uuid.uuid4(),
                    organization_id=organization_id,
                    social_account_id=social_account_id,
                    post_id=post_id,
                    publishing_target_id=target_id,
                    campaign_id=camp_id,
                    external_post_id=pt.external_post_id,
                    platform=platform,
                    metric_key=pt.metric_key,
                    metric_value=pt.metric_value,
                    metric_type=pt.metric_type,
                    metric_definition=definition,
                    reporting_date=pt.reporting_date,
                    collected_at=now,
                    data_source="composio",
                    availability_status=pt.availability_status,
                    availability_reason=pt.availability_reason,
                    sync_status=AnalyticsSyncStatus.UP_TO_DATE,
                )
                .on_conflict_do_update(
                    constraint="uq_post_metric_snapshot",
                    set_={
                        "metric_value": pt.metric_value,
                        "collected_at": now,
                        "availability_status": pt.availability_status,
                        "availability_reason": pt.availability_reason,
                        "sync_status": AnalyticsSyncStatus.UP_TO_DATE,
                    },
                )
            )
            await db.execute(stmt)
            count += 1
    return count


async def execute_sync_job(db: AsyncSession, job_id: uuid.UUID) -> None:
    """Execute a single AnalyticsSyncJob in worker context."""
    job = (
        await db.execute(select(AnalyticsSyncJob).where(AnalyticsSyncJob.id == job_id))
    ).scalar_one_or_none()
    if job is None or job.social_account_id is None:
        return

    if job.sync_type == AnalyticsSyncType.MANUAL and job.triggered_by is not None:
        membership = (
            await db.execute(
                select(Membership).where(
                    Membership.organization_id == job.organization_id,
                    Membership.user_id == job.triggered_by,
                    Membership.status == MembershipStatus.ACTIVE,
                )
            )
        ).scalar_one_or_none()
        if membership is None:
            job.status = AnalyticsSyncStatus.FAILED
            job.error_code = "PERMISSION_REVOKED"
            job.error_message = "Initiating user is no longer an active member of this organization."
            job.completed_at = datetime.now(timezone.utc)
            await db.commit()
            return
        if membership.role != MembershipRole.OWNER:
            perms = await PermissionService(db).get_effective_permissions(
                membership, authoritative=True
            )
            if "analytics.refresh" not in perms:
                job.status = AnalyticsSyncStatus.FAILED
                job.error_code = "PERMISSION_REVOKED"
                job.error_message = "Initiating user no longer has analytics.refresh permission."
                job.completed_at = datetime.now(timezone.utc)
                await db.commit()
                return

    acct = (
        await db.execute(
            select(SocialAccount).where(
                SocialAccount.id == job.social_account_id,
                SocialAccount.organization_id == job.organization_id,
            )
        )
    ).scalar_one_or_none()
    if acct is None or acct.status != SocialAccountStatus.CONNECTED:
        job.status = AnalyticsSyncStatus.CONNECTION_REQUIRED
        job.error_code = "CONNECTION_REQUIRED"
        job.error_message = "Social account is disconnected or requires reconnection."
        job.completed_at = datetime.now(timezone.utc)
        await db.commit()
        return

    allowed, retry_after = await check_analytics_account_rate_limit(acct.id)
    if not allowed:
        job.status = AnalyticsSyncStatus.RATE_LIMITED
        job.error_code = "RATE_LIMITED"
        job.error_message = "Analytics rate limit reached; deferred."
        job.next_eligible_at = datetime.now(timezone.utc) + timedelta(seconds=retry_after)
        await db.commit()
        return

    job.status = AnalyticsSyncStatus.SYNCHRONIZING
    job.started_at = datetime.now(timezone.utc)
    await db.commit()

    start_date = job.period_start or (date.today() - timedelta(days=7))
    end_date = job.period_end or date.today()
    adapter = get_analytics_adapter(acct.platform)

    # Fetch published external post IDs for this account
    pub_rows = (
        await db.execute(
            select(PublishingTarget, Post.campaign_id)
            .join(PublishingJob, PublishingJob.id == PublishingTarget.publishing_job_id)
            .join(Post, Post.id == PublishingJob.post_id)
            .where(
                PublishingTarget.organization_id == job.organization_id,
                PublishingTarget.social_account_id == acct.id,
                PublishingTarget.status == PublishingTargetStatus.PUBLISHED,
                PublishingTarget.external_post_id.is_not(None),
            )
            .order_by(PublishingTarget.published_at.desc())
            .limit(50)
        )
    ).all()
    ext_ids = [t.external_post_id for t, _ in pub_rows if t.external_post_id]
    target_lookup = {
        t.external_post_id: (t.post_id if hasattr(t, "post_id") else None, t.id, camp_id)
        for t, camp_id in pub_rows
        if t.external_post_id
    }

    acct_res = await adapter.fetch_account_analytics(acct, start_date, end_date)
    post_res = (
        await adapter.fetch_post_analytics(acct, ext_ids, start_date, end_date)
        if ext_ids
        else acct_res
    )
    all_points = list(acct_res.account_metrics) + (
        list(post_res.post_metrics) if post_res is not acct_res else []
    )
    rate_limited = acct_res.rate_limited or post_res.rate_limited
    conn_req = acct_res.connection_required or post_res.connection_required
    err_msg = acct_res.error_message or post_res.error_message

    attempt = AnalyticsSyncAttempt(
        sync_job_id=job.id,
        organization_id=job.organization_id,
        social_account_id=acct.id,
        attempt_number=1,
        status=(
            AnalyticsSyncStatus.RATE_LIMITED
            if rate_limited
            else (
                AnalyticsSyncStatus.CONNECTION_REQUIRED
                if conn_req
                else (AnalyticsSyncStatus.FAILED if err_msg and not all_points else AnalyticsSyncStatus.UP_TO_DATE)
            )
        ),
        provider_tool_slug=acct_res.tool_slug_used or post_res.tool_slug_used,
        retry_after_seconds=acct_res.retry_after_seconds or post_res.retry_after_seconds,
        error_message=err_msg,
        completed_at=datetime.now(timezone.utc),
    )
    db.add(attempt)

    saved = 0
    if all_points:
        saved = await upsert_metric_points(
            db,
            organization_id=job.organization_id,
            social_account_id=acct.id,
            platform=acct.platform,
            points=all_points,
            target_lookup=target_lookup,
        )

    job.processed_items = saved
    job.total_items = len(all_points)
    job.completed_at = datetime.now(timezone.utc)
    if rate_limited:
        job.status = AnalyticsSyncStatus.RATE_LIMITED
        job.error_code = "RATE_LIMITED"
        job.error_message = err_msg
    elif conn_req:
        job.status = AnalyticsSyncStatus.CONNECTION_REQUIRED
        job.error_code = "CONNECTION_REQUIRED"
        job.error_message = err_msg
    elif err_msg and saved == 0:
        job.status = AnalyticsSyncStatus.FAILED
        job.error_code = "SYNC_ERROR"
        job.error_message = err_msg
    elif err_msg and saved > 0:
        job.status = AnalyticsSyncStatus.PARTIALLY_SYNCHRONIZED
        job.error_message = err_msg
    else:
        job.status = AnalyticsSyncStatus.UP_TO_DATE

    await db.commit()
    await invalidate_org_analytics_cache(job.organization_id)
    if job.status in (AnalyticsSyncStatus.FAILED, AnalyticsSyncStatus.CONNECTION_REQUIRED):
        managers = await resolve_analytics_managers(db, job.organization_id)
        await notify_safely(
            db,
            organization_id=job.organization_id,
            recipient_user_ids=managers,
            event_id=f"analytics:sync_failed:{job.id}",
            notification_type=NotificationType.ANALYTICS_SYNC_FAILED,
            category=NotificationCategory.ANALYTICS,
            severity=NotificationSeverity.ERROR,
            title="Analytics synchronization failed",
            message=f"Analytics sync for {acct.account_name} failed: {job.error_message or 'Sync error'}.",
            resource_type="analytics",
            resource_id=str(acct.id),
            action_type="VIEW_ANALYTICS",
            commit_and_broadcast=True,
        )
    await emit_publishing_event(
        organization_id=job.organization_id,
        event_type="analytics.synced",
        job_id=job.id,
        payload={"social_account_id": str(acct.id), "status": job.status.value},
    )


_REPORT_TYPE_REQUIRED_ANALYTICS_PERM: dict[ReportType, str] = {
    ReportType.ORGANIZATION_PERFORMANCE: "analytics.organization.read",
    ReportType.PLATFORM_PERFORMANCE: "analytics.platform.read",
    ReportType.ACCOUNT_PERFORMANCE: "analytics.account.read",
    ReportType.POST_PERFORMANCE: "analytics.post.read",
    ReportType.CAMPAIGN_PERFORMANCE: "analytics.campaign.read",
    ReportType.PUBLISHING_PERFORMANCE: "analytics.publishing.read",
}

_REPORT_FORMAT_DOWNLOAD_PERM: dict[ReportFormat, str] = {
    ReportFormat.PDF: "reports.download.pdf",
    ReportFormat.CSV: "reports.download.csv",
    ReportFormat.XLSX: "reports.download.excel",
}


async def _get_effective_perm_set(db: AsyncSession, org_ctx: OrgContext) -> set[str]:
    return await PermissionService(db).get_effective_permissions(org_ctx.membership)


async def _ensure_report_creation_authorized(
    db: AsyncSession,
    org_ctx: OrgContext,
    payload: ReportCreateRequest,
) -> set[str]:
    perms = await _get_effective_perm_set(db, org_ctx)
    if org_ctx.membership.role != MembershipRole.OWNER:
        req_analytics_perm = _REPORT_TYPE_REQUIRED_ANALYTICS_PERM[payload.report_type]
        if req_analytics_perm not in perms:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing underlying analytics permission ({req_analytics_perm}) for {payload.report_type.value}.",
            )
        if payload.report_type == ReportType.ORGANIZATION_PERFORMANCE and "reports.organization.read" not in perms:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Missing required permission: reports.organization.read",
            )
        if payload.include_comparison and "analytics.compare" not in perms:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Missing required permission: analytics.compare",
            )
    await _ensure_requested_scope_authorized(
        db,
        org_ctx,
        account_ids=payload.social_account_ids or None,
        campaign_id=payload.campaign_ids[0] if payload.campaign_ids else None,
    )
    return perms


async def create_report(
    db: AsyncSession,
    org_ctx: OrgContext,
    payload: ReportCreateRequest,
) -> ReportRead:
    validate_date_range(payload.date_from, payload.date_to)
    perms = await _ensure_report_creation_authorized(db, org_ctx, payload)
    settings = get_settings()

    is_owner = org_ctx.membership.role == MembershipRole.OWNER
    can_org = is_owner or "analytics.organization.read" in perms
    can_platform = is_owner or "analytics.platform.read" in perms
    can_account = is_owner or "analytics.account.read" in perms
    can_post = is_owner or "analytics.post.read" in perms
    can_campaign = is_owner or "analytics.campaign.read" in perms
    can_publishing = is_owner or "analytics.publishing.read" in perms

    platforms_filter = payload.platforms or None
    accounts_filter = payload.social_account_ids or None
    campaign_filter = payload.campaign_ids[0] if payload.campaign_ids else None

    kpis: dict[str, Any] = {}
    platform_breakdown: list[dict[str, Any]] = []
    publishing_summary: dict[str, Any] = {}
    top_posts: list[dict[str, Any]] = []
    accounts_list: list[dict[str, Any]] = []
    campaigns_list: list[dict[str, Any]] = []
    coverage_notes: list[str] = []

    if can_org:
        overview = await get_analytics_overview(
            db,
            org_ctx,
            date_from=payload.date_from,
            date_to=payload.date_to,
            platforms=platforms_filter,
            account_ids=accounts_filter,
            campaign_id=campaign_filter,
        )
        kpis = {k: v.model_dump(mode="json") for k, v in overview.kpis.items()}
        platform_breakdown = [p.model_dump(mode="json") for p in overview.platform_breakdown]
        publishing_summary = overview.publishing_summary.model_dump(mode="json")
        top_posts = [p.model_dump(mode="json") for p in overview.top_posts]
        coverage_notes = overview.coverage_notes
    else:
        if can_platform:
            plats = await get_platform_analytics(
                db,
                org_ctx,
                date_from=payload.date_from,
                date_to=payload.date_to,
                platforms=platforms_filter,
                account_ids=accounts_filter,
                campaign_id=campaign_filter,
            )
            platform_breakdown = [p.model_dump(mode="json") for p in plats]
        if can_publishing:
            pub = await get_publishing_performance(
                db,
                org_ctx,
                date_from=payload.date_from,
                date_to=payload.date_to,
                platforms=platforms_filter,
                account_ids=accounts_filter,
                campaign_id=campaign_filter,
            )
            publishing_summary = pub.model_dump(mode="json")
        if can_post:
            posts_resp = await get_post_analytics_list(
                db,
                org_ctx,
                date_from=payload.date_from,
                date_to=payload.date_to,
                platforms=platforms_filter,
                account_ids=accounts_filter,
                campaign_id=campaign_filter,
                page=1,
                page_size=10,
            )
            top_posts = [p.model_dump(mode="json") for p in posts_resp.items]

    if can_account:
        accounts = await get_account_analytics_list(
            db, org_ctx, payload.date_from, payload.date_to, platforms=platforms_filter
        )
        if accounts_filter:
            allowed_set = set(accounts_filter)
            accounts = [a for a in accounts if a.social_account_id in allowed_set]
        accounts_list = [a.model_dump(mode="json") for a in accounts]

    if can_campaign:
        campaigns_resp = await get_campaign_analytics(
            db,
            org_ctx,
            date_from=payload.date_from,
            date_to=payload.date_to,
            campaign_id=campaign_filter,
        )
        campaigns_list = [c.model_dump(mode="json") for c in campaigns_resp.campaigns]

    snapshot = {
        "report_name": payload.name,
        "organization_name": org_ctx.organization.name,
        "date_from": payload.date_from.isoformat(),
        "date_to": payload.date_to.isoformat(),
        "timezone": org_ctx.organization.timezone or "UTC",
        "kpis": kpis,
        "platform_breakdown": platform_breakdown,
        "publishing_summary": publishing_summary,
        "top_posts": top_posts,
        "accounts": accounts_list,
        "campaigns": campaigns_list,
        "coverage_notes": coverage_notes,
    }

    report = AnalyticsReport(
        organization_id=org_ctx.organization.id,
        name=payload.name,
        report_type=payload.report_type,
        file_format=payload.file_format,
        status=ReportStatus.QUEUED,
        date_from=payload.date_from,
        date_to=payload.date_to,
        timezone=org_ctx.organization.timezone or "UTC",
        filters_json={
            "platforms": [p.value for p in payload.platforms],
            "social_account_ids": [str(a) for a in payload.social_account_ids],
            "campaign_ids": [str(c) for c in payload.campaign_ids],
        },
        selected_metrics=payload.selected_metrics,
        include_comparison=payload.include_comparison,
        snapshot_data_json=snapshot,
        generated_by=org_ctx.auth.user.id,
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REPORTS_RETENTION_DAYS),
    )
    db.add(report)
    await db.flush()
    await log_organization_event(
        db,
        organization_id=org_ctx.organization.id,
        actor_user_id=org_ctx.auth.user.id,
        action=OrganizationAuditEventType.REPORT_GENERATED,
        resource_type="analytics_report",
        resource_id=str(report.id),
        metadata={"report_type": payload.report_type.value, "file_format": payload.file_format.value},
    )
    await db.commit()

    from app.worker.tasks import generate_analytics_report_task

    try:
        generate_analytics_report_task.apply_async(args=[str(report.id)], queue="reports")
    except Exception as exc:
        logger.warning("Celery report dispatch fallback for %s: %s", report.id, exc)
        await execute_report_generation(db, report.id)

    await db.refresh(report)
    return _to_report_read(report, None)


def _to_report_read(r: AnalyticsReport, generated_by_name: str | None) -> ReportRead:
    return ReportRead(
        id=r.id,
        organization_id=r.organization_id,
        name=r.name,
        report_type=r.report_type,
        file_format=r.file_format,
        status=r.status,
        date_from=r.date_from,
        date_to=r.date_to,
        timezone=r.timezone,
        filters_json=r.filters_json or {},
        selected_metrics=r.selected_metrics or [],
        include_comparison=r.include_comparison,
        file_size_bytes=r.file_size_bytes,
        error_message=r.error_message,
        generated_by=r.generated_by,
        generated_by_name=generated_by_name,
        created_at=r.created_at,
        started_at=r.started_at,
        completed_at=r.completed_at,
        expires_at=r.expires_at,
    )


async def execute_report_generation(db: AsyncSession, report_id: uuid.UUID) -> None:
    report = (
        await db.execute(select(AnalyticsReport).where(AnalyticsReport.id == report_id))
    ).scalar_one_or_none()
    if report is None:
        return

    if report.generated_by is not None:
        membership = (
            await db.execute(
                select(Membership).where(
                    Membership.organization_id == report.organization_id,
                    Membership.user_id == report.generated_by,
                    Membership.status == MembershipStatus.ACTIVE,
                )
            )
        ).scalar_one_or_none()
        if membership is None:
            report.status = ReportStatus.FAILED
            report.error_message = "Initiating user is no longer an active member of this organization."
            report.completed_at = datetime.now(timezone.utc)
            await db.commit()
            return
        if membership.role != MembershipRole.OWNER:
            perms = await PermissionService(db).get_effective_permissions(
                membership, authoritative=True
            )
            if "reports.read" not in perms or "reports.create" not in perms:
                report.status = ReportStatus.FAILED
                report.error_message = "Initiating user no longer has permission to generate reports."
                report.completed_at = datetime.now(timezone.utc)
                await db.commit()
                return

    report.status = ReportStatus.GENERATING
    report.started_at = datetime.now(timezone.utc)
    await db.commit()

    try:
        storage_path, size_bytes = generate_report_file(
            report, report.snapshot_data_json or {}
        )
        report.storage_path = storage_path
        report.file_size_bytes = size_bytes
        report.status = ReportStatus.READY
        report.completed_at = datetime.now(timezone.utc)
    except Exception as exc:
        report.status = ReportStatus.FAILED
        report.error_message = str(exc)[:500]
        report.completed_at = datetime.now(timezone.utc)
    await db.commit()
    if report.generated_by:
        is_ready = report.status == ReportStatus.READY
        await notify_safely(
            db,
            organization_id=report.organization_id,
            recipient_user_ids=[report.generated_by],
            event_id=f"report:status:{report.id}:{report.status.value}",
            notification_type=(
                NotificationType.REPORT_GENERATION_COMPLETED
                if is_ready
                else NotificationType.REPORT_GENERATION_FAILED
            ),
            category=NotificationCategory.REPORTS,
            severity=NotificationSeverity.SUCCESS if is_ready else NotificationSeverity.ERROR,
            title="Report ready" if is_ready else "Report generation failed",
            message=(
                f"Your report '{report.name}' is ready for download."
                if is_ready
                else f"Report '{report.name}' failed to generate: {report.error_message or 'Unknown error'}."
            ),
            resource_type="report",
            resource_id=str(report.id),
            action_type="DOWNLOAD_REPORT" if is_ready else "VIEW_ANALYTICS",
            commit_and_broadcast=True,
        )


async def _ensure_report_access(
    db: AsyncSession,
    org_ctx: OrgContext,
    report: AnalyticsReport,
    *,
    require_owner_for_member: bool = True,
) -> set[str]:
    perms = await _get_effective_perm_set(db, org_ctx)
    if org_ctx.membership.role == MembershipRole.OWNER:
        return perms

    if org_ctx.membership.role == MembershipRole.MEMBER and require_owner_for_member:
        if report.generated_by != org_ctx.auth.user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only access reports you generated.",
            )

    if report.report_type == ReportType.ORGANIZATION_PERFORMANCE and "reports.organization.read" not in perms:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Missing required permission: reports.organization.read",
        )

    req_analytics_perm = _REPORT_TYPE_REQUIRED_ANALYTICS_PERM.get(report.report_type)
    if req_analytics_perm and req_analytics_perm not in perms:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Missing underlying analytics permission: {req_analytics_perm}",
        )

    filters = report.filters_json or {}
    filtered_accounts = filters.get("social_account_ids") or []
    if filtered_accounts and org_ctx.membership.role == MembershipRole.MEMBER:
        auth_ids = {str(a.id) for a in await get_authorized_accounts(db, org_ctx)}
        if not set(filtered_accounts).issubset(auth_ids):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You no longer have access to all social accounts included in this report.",
            )

    filtered_campaigns = filters.get("campaign_ids") or []
    if filtered_campaigns and org_ctx.membership.role == MembershipRole.MEMBER:
        allowed_campaign_ids = await get_authorized_campaign_ids(db, org_ctx)
        if allowed_campaign_ids is not None:
            allowed_str = {str(cid) for cid in allowed_campaign_ids}
            if not set(filtered_campaigns).issubset(allowed_str):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You no longer have access to all campaigns included in this report.",
                )

    return perms


async def list_reports(
    db: AsyncSession,
    org_ctx: OrgContext,
    page: int = 1,
    page_size: int = 20,
) -> ReportListResponse:
    perms = await _get_effective_perm_set(db, org_ctx)
    stmt = (
        select(AnalyticsReport, User.full_name)
        .outerjoin(User, User.id == AnalyticsReport.generated_by)
        .where(AnalyticsReport.organization_id == org_ctx.organization.id)
    )
    if org_ctx.membership.role == MembershipRole.MEMBER:
        stmt = stmt.where(AnalyticsReport.generated_by == org_ctx.auth.user.id)
    elif org_ctx.membership.role == MembershipRole.ADMIN and "reports.organization.read" not in perms:
        stmt = stmt.where(AnalyticsReport.report_type != ReportType.ORGANIZATION_PERFORMANCE)

    total = (
        await db.execute(select(func.count()).select_from(stmt.subquery()))
    ).scalar_one()
    rows = (
        await db.execute(
            stmt.order_by(AnalyticsReport.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    return ReportListResponse(
        items=[_to_report_read(r, name) for r, name in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


async def get_report_details(
    db: AsyncSession,
    org_ctx: OrgContext,
    report_id: uuid.UUID,
) -> ReportRead:
    row = (
        await db.execute(
            select(AnalyticsReport, User.full_name)
            .outerjoin(User, User.id == AnalyticsReport.generated_by)
            .where(
                AnalyticsReport.id == report_id,
                AnalyticsReport.organization_id == org_ctx.organization.id,
            )
        )
    ).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    report, name = row
    await _ensure_report_access(db, org_ctx, report, require_owner_for_member=True)
    return _to_report_read(report, name)


async def get_report_for_download(
    db: AsyncSession,
    org_ctx: OrgContext,
    report_id: uuid.UUID,
) -> AnalyticsReport:
    report = (
        await db.execute(
            select(AnalyticsReport).where(
                AnalyticsReport.id == report_id,
                AnalyticsReport.organization_id == org_ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    if report.status != ReportStatus.READY or not report.storage_path:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Report is not ready for download.")

    perms = await _ensure_report_access(db, org_ctx, report, require_owner_for_member=True)
    if org_ctx.membership.role != MembershipRole.OWNER:
        dl_perm = _REPORT_FORMAT_DOWNLOAD_PERM[report.file_format]
        if dl_perm not in perms:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required permission: {dl_perm}",
            )

    await log_organization_event(
        db,
        organization_id=org_ctx.organization.id,
        actor_user_id=org_ctx.auth.user.id,
        action=OrganizationAuditEventType.REPORT_DOWNLOADED,
        resource_type="analytics_report",
        resource_id=str(report.id),
    )
    await db.commit()
    return report


async def retry_report(
    db: AsyncSession,
    org_ctx: OrgContext,
    report_id: uuid.UUID,
) -> ReportRead:
    report = (
        await db.execute(
            select(AnalyticsReport).where(
                AnalyticsReport.id == report_id,
                AnalyticsReport.organization_id == org_ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    await _ensure_report_access(db, org_ctx, report, require_owner_for_member=True)
    if report.status != ReportStatus.FAILED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only failed reports can be retried.",
        )

    report.status = ReportStatus.QUEUED
    report.error_message = None
    report.started_at = None
    report.completed_at = None
    await db.commit()

    from app.worker.tasks import generate_analytics_report_task

    try:
        generate_analytics_report_task.apply_async(args=[str(report.id)], queue="reports")
    except Exception as exc:
        logger.warning("Celery report retry dispatch fallback for %s: %s", report.id, exc)
        await execute_report_generation(db, report.id)

    await db.refresh(report)
    return _to_report_read(report, None)


async def delete_report(
    db: AsyncSession,
    org_ctx: OrgContext,
    report_id: uuid.UUID,
) -> None:
    report = (
        await db.execute(
            select(AnalyticsReport).where(
                AnalyticsReport.id == report_id,
                AnalyticsReport.organization_id == org_ctx.organization.id,
            )
        )
    ).scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    if org_ctx.membership.role == MembershipRole.MEMBER and report.generated_by != org_ctx.auth.user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Members can only delete their own reports.",
        )
    path = report.storage_path
    await db.delete(report)
    await log_organization_event(
        db,
        organization_id=org_ctx.organization.id,
        actor_user_id=org_ctx.auth.user.id,
        action=OrganizationAuditEventType.REPORT_DELETED,
        resource_type="analytics_report",
        resource_id=str(report_id),
    )
    await db.commit()
    if path:
        from app.modules.analytics.report_generator import cleanup_expired_reports

        cleanup_expired_reports([path])
