from dataclasses import dataclass
from datetime import date, datetime, timezone
import logging
from typing import Any

from app.integrations.base import IntegrationError
from app.integrations.composio.client import (
    get_composio_client,
    map_composio_exception,
    normalize_sdk_object,
)
from app.modules.analytics.models import (
    AnalyticsScope,
    MetricAggregationType,
    MetricAvailabilityStatus,
)
from app.modules.social_accounts.models import SocialAccount, SocialPlatform

logger = logging.getLogger(__name__)


@dataclass
class MetricDataPoint:
    scope: AnalyticsScope
    metric_key: str
    metric_value: float | None
    metric_type: MetricAggregationType
    reporting_date: date
    availability_status: MetricAvailabilityStatus = MetricAvailabilityStatus.AVAILABLE
    availability_reason: str | None = None
    external_post_id: str | None = None
    provider_tool_slug: str | None = None


@dataclass
class AnalyticsFetchResult:
    account_metrics: list[MetricDataPoint]
    post_metrics: list[MetricDataPoint]
    tool_slug_used: str | None = None
    rate_limited: bool = False
    retry_after_seconds: int | None = None
    connection_required: bool = False
    error_message: str | None = None


async def _execute_composio_tool(
    *,
    tool_slug: str,
    connected_account_id: str,
    user_id: str,
    arguments: dict[str, Any],
) -> dict[str, Any]:
    """Execute a verified Composio analytics tool and normalize its payload."""
    client = get_composio_client()
    try:
        raw = await client.tools.execute(
            slug=tool_slug,
            arguments=arguments,
            connected_account_id=connected_account_id,
            user_id=user_id,
            dangerously_skip_version_check=True,
        )
        return normalize_sdk_object(raw)
    except Exception as exc:
        raise map_composio_exception(exc) from exc


def _extract_numeric(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _parse_rate_limit_from_error(exc: IntegrationError) -> tuple[bool, int | None, bool]:
    msg = str(exc).lower()
    is_rate_limit = exc.status_code == 429 or "rate limit" in msg or "too many requests" in msg
    is_auth = exc.status_code in (401, 403) or "unauthorized" in msg or "revoked" in msg or "expired" in msg
    retry_after = 900 if is_rate_limit else None
    return is_rate_limit, retry_after, is_auth


class BasePlatformAnalyticsAdapter:
    platform: SocialPlatform

    async def fetch_account_analytics(
        self,
        account: SocialAccount,
        start_date: date,
        end_date: date,
    ) -> AnalyticsFetchResult:
        return AnalyticsFetchResult(account_metrics=[], post_metrics=[])

    async def fetch_post_analytics(
        self,
        account: SocialAccount,
        external_post_ids: list[str],
        start_date: date,
        end_date: date,
    ) -> AnalyticsFetchResult:
        return AnalyticsFetchResult(account_metrics=[], post_metrics=[])


class LinkedInAnalyticsAdapter(BasePlatformAnalyticsAdapter):
    platform = SocialPlatform.LINKEDIN

    async def fetch_account_analytics(
        self,
        account: SocialAccount,
        start_date: date,
        end_date: date,
    ) -> AnalyticsFetchResult:
        if not account.connected_account_id or not account.provider_user_id:
            return AnalyticsFetchResult(
                account_metrics=[],
                post_metrics=[],
                connection_required=True,
                error_message="Missing Composio connected account credentials.",
            )
        org_urn = account.platform_account_id
        if not org_urn or "organization" not in org_urn:
            return AnalyticsFetchResult(
                account_metrics=[
                    MetricDataPoint(
                        scope=AnalyticsScope.ACCOUNT,
                        metric_key="impressions",
                        metric_value=None,
                        metric_type=MetricAggregationType.PERIOD,
                        reporting_date=end_date,
                        availability_status=MetricAvailabilityStatus.UNSUPPORTED,
                        availability_reason="LinkedIn share stats require an Organization URN; personal profiles are unsupported.",
                        provider_tool_slug="LINKEDIN_GET_SHARE_STATS",
                    )
                ],
                post_metrics=[],
                tool_slug_used="LINKEDIN_GET_SHARE_STATS",
            )
        start_ms = int(datetime.combine(start_date, datetime.min.time(), tzinfo=timezone.utc).timestamp() * 1000)
        end_ms = int(datetime.combine(end_date, datetime.max.time(), tzinfo=timezone.utc).timestamp() * 1000)
        try:
            payload = await _execute_composio_tool(
                tool_slug="LINKEDIN_GET_SHARE_STATS",
                connected_account_id=account.connected_account_id,
                user_id=account.provider_user_id,
                arguments={
                    "organizational_entity": org_urn,
                    "time_intervals": f"(timeRange:(start:{start_ms},end:{end_ms}),timeGranularityType:DAY)",
                },
            )
        except IntegrationError as exc:
            rl, retry_after, auth_req = _parse_rate_limit_from_error(exc)
            return AnalyticsFetchResult(
                account_metrics=[],
                post_metrics=[],
                tool_slug_used="LINKEDIN_GET_SHARE_STATS",
                rate_limited=rl,
                retry_after_seconds=retry_after,
                connection_required=auth_req,
                error_message=str(exc),
            )

        data = payload.get("data") or payload
        elements = data.get("elements") if isinstance(data, dict) else []
        points: list[MetricDataPoint] = []
        for elem in elements or []:
            stats = elem.get("totalShareStatistics") or elem
            tr = elem.get("timeRange") or {}
            start_ts = tr.get("start")
            rep_date = (
                datetime.fromtimestamp(start_ts / 1000, tz=timezone.utc).date()
                if isinstance(start_ts, (int, float))
                else end_date
            )
            for src_key, dst_key in (
                ("impressionCount", "impressions"),
                ("clickCount", "clicks"),
                ("likeCount", "likes"),
                ("commentCount", "comments"),
                ("shareCount", "shares"),
            ):
                val = _extract_numeric(stats.get(src_key))
                if val is not None:
                    points.append(
                        MetricDataPoint(
                            scope=AnalyticsScope.ACCOUNT,
                            metric_key=dst_key,
                            metric_value=val,
                            metric_type=MetricAggregationType.PERIOD,
                            reporting_date=rep_date,
                            provider_tool_slug="LINKEDIN_GET_SHARE_STATS",
                        )
                    )
        return AnalyticsFetchResult(
            account_metrics=points,
            post_metrics=[],
            tool_slug_used="LINKEDIN_GET_SHARE_STATS",
        )


class InstagramAnalyticsAdapter(BasePlatformAnalyticsAdapter):
    platform = SocialPlatform.INSTAGRAM

    async def fetch_post_analytics(
        self,
        account: SocialAccount,
        external_post_ids: list[str],
        start_date: date,
        end_date: date,
    ) -> AnalyticsFetchResult:
        if not account.connected_account_id or not account.provider_user_id:
            return AnalyticsFetchResult(
                account_metrics=[],
                post_metrics=[],
                connection_required=True,
                error_message="Missing Composio connected account credentials.",
            )
        post_points: list[MetricDataPoint] = []
        for media_id in external_post_ids[:50]:
            try:
                payload = await _execute_composio_tool(
                    tool_slug="INSTAGRAM_GET_IG_MEDIA_INSIGHTS",
                    connected_account_id=account.composio_connected_account_id,
                    user_id=account.composio_user_id,
                    arguments={
                        "ig_media_id": media_id,
                        "metric": ["views", "reach", "likes", "comments", "saved", "shares"],
                    },
                )
            except IntegrationError as exc:
                rl, retry_after, auth_req = _parse_rate_limit_from_error(exc)
                return AnalyticsFetchResult(
                    account_metrics=[],
                    post_metrics=post_points,
                    tool_slug_used="INSTAGRAM_GET_IG_MEDIA_INSIGHTS",
                    rate_limited=rl,
                    retry_after_seconds=retry_after,
                    connection_required=auth_req,
                    error_message=str(exc),
                )
            data = payload.get("data") or payload
            items = data.get("data") if isinstance(data, dict) else (data if isinstance(data, list) else [])
            for item in items or []:
                name = item.get("name")
                mapped = "saves" if name == "saved" else name
                values = item.get("values") or []
                raw_val = values[0].get("value") if values and isinstance(values[0], dict) else item.get("value")
                val = _extract_numeric(raw_val)
                if mapped and val is not None:
                    post_points.append(
                        MetricDataPoint(
                            scope=AnalyticsScope.POST,
                            metric_key=mapped,
                            metric_value=val,
                            metric_type=MetricAggregationType.CUMULATIVE,
                            reporting_date=end_date,
                            external_post_id=media_id,
                            provider_tool_slug="INSTAGRAM_GET_IG_MEDIA_INSIGHTS",
                        )
                    )
        return AnalyticsFetchResult(
            account_metrics=[],
            post_metrics=post_points,
            tool_slug_used="INSTAGRAM_GET_IG_MEDIA_INSIGHTS",
        )


class FacebookAnalyticsAdapter(BasePlatformAnalyticsAdapter):
    platform = SocialPlatform.FACEBOOK

    async def fetch_post_analytics(
        self,
        account: SocialAccount,
        external_post_ids: list[str],
        start_date: date,
        end_date: date,
    ) -> AnalyticsFetchResult:
        if not account.connected_account_id or not account.provider_user_id:
            return AnalyticsFetchResult(
                account_metrics=[],
                post_metrics=[],
                connection_required=True,
                error_message="Missing Composio connected account credentials.",
            )
        post_points: list[MetricDataPoint] = []
        for post_id in external_post_ids[:50]:
            try:
                payload = await _execute_composio_tool(
                    tool_slug="FACEBOOK_GET_POST_INSIGHTS",
                    connected_account_id=account.composio_connected_account_id,
                    user_id=account.composio_user_id,
                    arguments={"post_id": post_id, "period": "lifetime"},
                )
            except IntegrationError as exc:
                rl, retry_after, auth_req = _parse_rate_limit_from_error(exc)
                return AnalyticsFetchResult(
                    account_metrics=[],
                    post_metrics=post_points,
                    tool_slug_used="FACEBOOK_GET_POST_INSIGHTS",
                    rate_limited=rl,
                    retry_after_seconds=retry_after,
                    connection_required=auth_req,
                    error_message=str(exc),
                )
            data = payload.get("data") or payload
            items = data.get("data") if isinstance(data, dict) else (data if isinstance(data, list) else [])
            for item in items or []:
                name = str(item.get("name") or "")
                values = item.get("values") or []
                raw_val = values[0].get("value") if values and isinstance(values[0], dict) else None
                val = _extract_numeric(raw_val)
                if val is None:
                    continue
                if "impressions" in name or "media_view" in name:
                    metric_key = "impressions"
                elif "unique" in name or "reach" in name:
                    metric_key = "reach"
                else:
                    continue
                post_points.append(
                    MetricDataPoint(
                        scope=AnalyticsScope.POST,
                        metric_key=metric_key,
                        metric_value=val,
                        metric_type=MetricAggregationType.CUMULATIVE,
                        reporting_date=end_date,
                        external_post_id=post_id,
                        provider_tool_slug="FACEBOOK_GET_POST_INSIGHTS",
                    )
                )
        return AnalyticsFetchResult(
            account_metrics=[],
            post_metrics=post_points,
            tool_slug_used="FACEBOOK_GET_POST_INSIGHTS",
        )


class TwitterAnalyticsAdapter(BasePlatformAnalyticsAdapter):
    platform = SocialPlatform.TWITTER

    async def fetch_post_analytics(
        self,
        account: SocialAccount,
        external_post_ids: list[str],
        start_date: date,
        end_date: date,
    ) -> AnalyticsFetchResult:
        if not account.connected_account_id or not account.provider_user_id:
            return AnalyticsFetchResult(
                account_metrics=[],
                post_metrics=[],
                connection_required=True,
                error_message="Missing Composio connected account credentials.",
            )
        valid_ids = [pid for pid in external_post_ids if pid.isdigit()][:100]
        if not valid_ids:
            return AnalyticsFetchResult(account_metrics=[], post_metrics=[])
        start_iso = datetime.combine(start_date, datetime.min.time(), tzinfo=timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%S.000Z"
        )
        end_iso = datetime.combine(end_date, datetime.max.time(), tzinfo=timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%S.000Z"
        )
        try:
            payload = await _execute_composio_tool(
                tool_slug="TWITTER_GET_POST_ANALYTICS",
                connected_account_id=account.connected_account_id,
                user_id=account.provider_user_id,
                arguments={
                    "ids": valid_ids,
                    "start_time": start_iso,
                    "end_time": end_iso,
                },
            )
        except IntegrationError as exc:
            rl, retry_after, auth_req = _parse_rate_limit_from_error(exc)
            return AnalyticsFetchResult(
                account_metrics=[],
                post_metrics=[],
                tool_slug_used="TWITTER_GET_POST_ANALYTICS",
                rate_limited=rl,
                retry_after_seconds=retry_after,
                connection_required=auth_req,
                error_message=str(exc),
            )
        data = payload.get("data") or payload
        items = data.get("data") if isinstance(data, dict) else (data if isinstance(data, list) else [])
        post_points: list[MetricDataPoint] = []
        for item in items or []:
            pid = str(item.get("id") or "")
            metrics = item.get("metrics") or item
            for src_key, dst_key in (
                ("impressions", "impressions"),
                ("likes", "likes"),
                ("reposts", "shares"),
                ("retweets", "shares"),
                ("replies", "comments"),
            ):
                val = _extract_numeric(metrics.get(src_key))
                if pid and val is not None:
                    post_points.append(
                        MetricDataPoint(
                            scope=AnalyticsScope.POST,
                            metric_key=dst_key,
                            metric_value=val,
                            metric_type=MetricAggregationType.PERIOD,
                            reporting_date=end_date,
                            external_post_id=pid,
                            provider_tool_slug="TWITTER_GET_POST_ANALYTICS",
                        )
                    )
        return AnalyticsFetchResult(
            account_metrics=[],
            post_metrics=post_points,
            tool_slug_used="TWITTER_GET_POST_ANALYTICS",
        )


class PinterestAnalyticsAdapter(BasePlatformAnalyticsAdapter):
    platform = SocialPlatform.PINTEREST

    async def fetch_account_analytics(
        self,
        account: SocialAccount,
        start_date: date,
        end_date: date,
    ) -> AnalyticsFetchResult:
        if not account.connected_account_id or not account.provider_user_id:
            return AnalyticsFetchResult(
                account_metrics=[],
                post_metrics=[],
                connection_required=True,
                error_message="Missing Composio connected account credentials.",
            )
        try:
            payload = await _execute_composio_tool(
                tool_slug="PINTEREST_GET_ACCOUNT_ANALYTICS",
                connected_account_id=account.connected_account_id,
                user_id=account.provider_user_id,
                arguments={
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat(),
                    "app_type": "ALL",
                    "source": "ALL",
                },
            )
        except IntegrationError as exc:
            rl, retry_after, auth_req = _parse_rate_limit_from_error(exc)
            return AnalyticsFetchResult(
                account_metrics=[],
                post_metrics=[],
                tool_slug_used="PINTEREST_GET_ACCOUNT_ANALYTICS",
                rate_limited=rl,
                retry_after_seconds=retry_after,
                connection_required=auth_req,
                error_message=str(exc),
            )
        data = payload.get("data") or payload
        daily_metrics = (data.get("all") or {}).get("daily_metrics") if isinstance(data, dict) else []
        points: list[MetricDataPoint] = []
        for day in daily_metrics or []:
            rep_str = day.get("date")
            rep_date = date.fromisoformat(rep_str) if rep_str else end_date
            metrics = day.get("metrics") or {}
            status = str(day.get("data_status") or "READY")
            avail = (
                MetricAvailabilityStatus.PROCESSING
                if status == "PROCESSING"
                else MetricAvailabilityStatus.AVAILABLE
            )
            for src_key, dst_key in (
                ("IMPRESSION", "impressions"),
                ("PIN_CLICK", "clicks"),
                ("SAVE", "saves"),
            ):
                val = _extract_numeric(metrics.get(src_key))
                if val is not None:
                    points.append(
                        MetricDataPoint(
                            scope=AnalyticsScope.ACCOUNT,
                            metric_key=dst_key,
                            metric_value=val,
                            metric_type=MetricAggregationType.PERIOD,
                            reporting_date=rep_date,
                            availability_status=avail,
                            availability_reason="Recent daily values still processing." if avail == MetricAvailabilityStatus.PROCESSING else None,
                            provider_tool_slug="PINTEREST_GET_ACCOUNT_ANALYTICS",
                        )
                    )
        return AnalyticsFetchResult(
            account_metrics=points,
            post_metrics=[],
            tool_slug_used="PINTEREST_GET_ACCOUNT_ANALYTICS",
        )

    async def fetch_post_analytics(
        self,
        account: SocialAccount,
        external_post_ids: list[str],
        start_date: date,
        end_date: date,
    ) -> AnalyticsFetchResult:
        if not account.connected_account_id or not account.provider_user_id:
            return AnalyticsFetchResult(
                account_metrics=[],
                post_metrics=[],
                connection_required=True,
                error_message="Missing Composio connected account credentials.",
            )
        post_points: list[MetricDataPoint] = []
        for pin_id in [pid for pid in external_post_ids if pid.isdigit()][:30]:
            try:
                payload = await _execute_composio_tool(
                    tool_slug="PINTEREST_GET_PIN_ANALYTICS",
                    connected_account_id=account.composio_connected_account_id,
                    user_id=account.composio_user_id,
                    arguments={
                        "pin_id": pin_id,
                        "start_date": start_date.isoformat(),
                        "end_date": end_date.isoformat(),
                        "metric_types": ["IMPRESSION", "PIN_CLICK", "SAVE"],
                        "app_type": "ALL",
                    },
                )
            except IntegrationError as exc:
                rl, retry_after, auth_req = _parse_rate_limit_from_error(exc)
                return AnalyticsFetchResult(
                    account_metrics=[],
                    post_metrics=post_points,
                    tool_slug_used="PINTEREST_GET_PIN_ANALYTICS",
                    rate_limited=rl,
                    retry_after_seconds=retry_after,
                    connection_required=auth_req,
                    error_message=str(exc),
                )
            data = payload.get("data") or payload
            daily_metrics = (data.get("all") or {}).get("daily_metrics") if isinstance(data, dict) else []
            for day in daily_metrics or []:
                rep_str = day.get("date")
                rep_date = date.fromisoformat(rep_str) if rep_str else end_date
                metrics = day.get("metrics") or {}
                for src_key, dst_key in (
                    ("IMPRESSION", "impressions"),
                    ("PIN_CLICK", "clicks"),
                    ("SAVE", "saves"),
                ):
                    val = _extract_numeric(metrics.get(src_key))
                    if val is not None:
                        post_points.append(
                            MetricDataPoint(
                                scope=AnalyticsScope.POST,
                                metric_key=dst_key,
                                metric_value=val,
                                metric_type=MetricAggregationType.PERIOD,
                                reporting_date=rep_date,
                                external_post_id=pin_id,
                                provider_tool_slug="PINTEREST_GET_PIN_ANALYTICS",
                            )
                        )
        return AnalyticsFetchResult(
            account_metrics=[],
            post_metrics=post_points,
            tool_slug_used="PINTEREST_GET_PIN_ANALYTICS",
        )


_ADAPTERS: dict[SocialPlatform, BasePlatformAnalyticsAdapter] = {
    SocialPlatform.LINKEDIN: LinkedInAnalyticsAdapter(),
    SocialPlatform.INSTAGRAM: InstagramAnalyticsAdapter(),
    SocialPlatform.FACEBOOK: FacebookAnalyticsAdapter(),
    SocialPlatform.TWITTER: TwitterAnalyticsAdapter(),
    SocialPlatform.PINTEREST: PinterestAnalyticsAdapter(),
}


def get_analytics_adapter(platform: SocialPlatform) -> BasePlatformAnalyticsAdapter:
    return _ADAPTERS[platform]
