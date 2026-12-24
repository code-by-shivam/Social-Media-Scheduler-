from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.analytics.models import (
    AnalyticsMetricCapability,
    AnalyticsScope,
    MetricAggregationType,
)
from app.modules.social_accounts.models import SocialPlatform


@dataclass(frozen=True)
class CapabilitySpec:
    platform: SocialPlatform
    scope: AnalyticsScope
    metric_key: str
    display_name: str
    metric_type: MetricAggregationType
    is_supported: bool
    historical_supported: bool
    max_historical_days: int | None
    provider_tool_slug: str | None
    required_permissions: tuple[str, ...]
    limitation_note: str | None = None


METRIC_DEFINITIONS: dict[str, str] = {
    "followers": "Total audience followers at snapshot collection time (point-in-time).",
    "follower_growth": "Net change in followers: Ending follower count minus Starting follower count.",
    "impressions": "Total times content was displayed within the reporting period.",
    "reach": "Unique accounts that viewed the content (platform-reported; not deduplicated across platforms).",
    "views": "Total media or video views reported by the platform.",
    "likes": "Total likes/reactions on the content.",
    "comments": "Total comments/replies on the content.",
    "shares": "Total shares/reposts/retweets on the content.",
    "saves": "Total bookmarks/saves on the content.",
    "clicks": "Total link or pin clicks recorded.",
    "total_engagements": "Sum of supported engagement actions (likes + comments + shares + saves + clicks).",
    "engagement_rate": "(Total eligible engagements / Impressions) * 100.",
    "ctr": "(Clicks / Impressions) * 100.",
}


PLATFORM_CAPABILITY_REGISTRY: tuple[CapabilitySpec, ...] = (
    # LinkedIn
    CapabilitySpec(
        platform=SocialPlatform.LINKEDIN,
        scope=AnalyticsScope.ACCOUNT,
        metric_key="impressions",
        display_name="Impressions",
        metric_type=MetricAggregationType.PERIOD,
        is_supported=True,
        historical_supported=True,
        max_historical_days=90,
        provider_tool_slug="LINKEDIN_GET_SHARE_STATS",
        required_permissions=("r_organization_social", "rw_organization_admin"),
        limitation_note="Available for LinkedIn Organization Pages via LINKEDIN_GET_SHARE_STATS; personal profiles are not supported.",
    ),
    CapabilitySpec(
        platform=SocialPlatform.LINKEDIN,
        scope=AnalyticsScope.ACCOUNT,
        metric_key="clicks",
        display_name="Clicks",
        metric_type=MetricAggregationType.PERIOD,
        is_supported=True,
        historical_supported=True,
        max_historical_days=90,
        provider_tool_slug="LINKEDIN_GET_SHARE_STATS",
        required_permissions=("r_organization_social",),
        limitation_note="Organization Pages only.",
    ),
    CapabilitySpec(
        platform=SocialPlatform.LINKEDIN,
        scope=AnalyticsScope.ACCOUNT,
        metric_key="likes",
        display_name="Likes",
        metric_type=MetricAggregationType.PERIOD,
        is_supported=True,
        historical_supported=True,
        max_historical_days=90,
        provider_tool_slug="LINKEDIN_GET_SHARE_STATS",
        required_permissions=("r_organization_social",),
    ),
    CapabilitySpec(
        platform=SocialPlatform.LINKEDIN,
        scope=AnalyticsScope.ACCOUNT,
        metric_key="comments",
        display_name="Comments",
        metric_type=MetricAggregationType.PERIOD,
        is_supported=True,
        historical_supported=True,
        max_historical_days=90,
        provider_tool_slug="LINKEDIN_GET_SHARE_STATS",
        required_permissions=("r_organization_social",),
    ),
    CapabilitySpec(
        platform=SocialPlatform.LINKEDIN,
        scope=AnalyticsScope.ACCOUNT,
        metric_key="shares",
        display_name="Shares",
        metric_type=MetricAggregationType.PERIOD,
        is_supported=True,
        historical_supported=True,
        max_historical_days=90,
        provider_tool_slug="LINKEDIN_GET_SHARE_STATS",
        required_permissions=("r_organization_social",),
    ),
    CapabilitySpec(
        platform=SocialPlatform.LINKEDIN,
        scope=AnalyticsScope.ACCOUNT,
        metric_key="followers",
        display_name="Followers",
        metric_type=MetricAggregationType.POINT_IN_TIME,
        is_supported=False,
        historical_supported=False,
        max_historical_days=None,
        provider_tool_slug=None,
        required_permissions=("r_organization_followers",),
        limitation_note="Follower count endpoint is not exposed by the configured Composio LinkedIn toolset.",
    ),
    # Instagram
    CapabilitySpec(
        platform=SocialPlatform.INSTAGRAM,
        scope=AnalyticsScope.POST,
        metric_key="views",
        display_name="Views",
        metric_type=MetricAggregationType.CUMULATIVE,
        is_supported=True,
        historical_supported=True,
        max_historical_days=90,
        provider_tool_slug="INSTAGRAM_GET_IG_MEDIA_INSIGHTS",
        required_permissions=("instagram_basic", "instagram_manage_insights"),
        limitation_note="Requires Instagram Business or Creator account.",
    ),
    CapabilitySpec(
        platform=SocialPlatform.INSTAGRAM,
        scope=AnalyticsScope.POST,
        metric_key="reach",
        display_name="Reach",
        metric_type=MetricAggregationType.CUMULATIVE,
        is_supported=True,
        historical_supported=True,
        max_historical_days=90,
        provider_tool_slug="INSTAGRAM_GET_IG_MEDIA_INSIGHTS",
        required_permissions=("instagram_basic", "instagram_manage_insights"),
    ),
    CapabilitySpec(
        platform=SocialPlatform.INSTAGRAM,
        scope=AnalyticsScope.POST,
        metric_key="likes",
        display_name="Likes",
        metric_type=MetricAggregationType.CUMULATIVE,
        is_supported=True,
        historical_supported=True,
        max_historical_days=90,
        provider_tool_slug="INSTAGRAM_GET_IG_MEDIA_INSIGHTS",
        required_permissions=("instagram_basic", "instagram_manage_insights"),
    ),
    CapabilitySpec(
        platform=SocialPlatform.INSTAGRAM,
        scope=AnalyticsScope.POST,
        metric_key="comments",
        display_name="Comments",
        metric_type=MetricAggregationType.CUMULATIVE,
        is_supported=True,
        historical_supported=True,
        max_historical_days=90,
        provider_tool_slug="INSTAGRAM_GET_IG_MEDIA_INSIGHTS",
        required_permissions=("instagram_basic", "instagram_manage_insights"),
    ),
    CapabilitySpec(
        platform=SocialPlatform.INSTAGRAM,
        scope=AnalyticsScope.POST,
        metric_key="shares",
        display_name="Shares",
        metric_type=MetricAggregationType.CUMULATIVE,
        is_supported=True,
        historical_supported=True,
        max_historical_days=90,
        provider_tool_slug="INSTAGRAM_GET_IG_MEDIA_INSIGHTS",
        required_permissions=("instagram_basic", "instagram_manage_insights"),
    ),
    CapabilitySpec(
        platform=SocialPlatform.INSTAGRAM,
        scope=AnalyticsScope.POST,
        metric_key="saves",
        display_name="Saves",
        metric_type=MetricAggregationType.CUMULATIVE,
        is_supported=True,
        historical_supported=True,
        max_historical_days=90,
        provider_tool_slug="INSTAGRAM_GET_IG_MEDIA_INSIGHTS",
        required_permissions=("instagram_basic", "instagram_manage_insights"),
    ),
    # Facebook Pages
    CapabilitySpec(
        platform=SocialPlatform.FACEBOOK,
        scope=AnalyticsScope.POST,
        metric_key="impressions",
        display_name="Impressions / Media Views",
        metric_type=MetricAggregationType.CUMULATIVE,
        is_supported=True,
        historical_supported=True,
        max_historical_days=90,
        provider_tool_slug="FACEBOOK_GET_POST_INSIGHTS",
        required_permissions=("pages_read_engagement", "read_insights"),
        limitation_note="Uses lifetime period post insights via FACEBOOK_GET_POST_INSIGHTS.",
    ),
    CapabilitySpec(
        platform=SocialPlatform.FACEBOOK,
        scope=AnalyticsScope.POST,
        metric_key="reach",
        display_name="Unique Viewers / Reach",
        metric_type=MetricAggregationType.CUMULATIVE,
        is_supported=True,
        historical_supported=True,
        max_historical_days=90,
        provider_tool_slug="FACEBOOK_GET_POST_INSIGHTS",
        required_permissions=("pages_read_engagement", "read_insights"),
    ),
    CapabilitySpec(
        platform=SocialPlatform.FACEBOOK,
        scope=AnalyticsScope.POST,
        metric_key="likes",
        display_name="Reactions",
        metric_type=MetricAggregationType.CUMULATIVE,
        is_supported=True,
        historical_supported=True,
        max_historical_days=90,
        provider_tool_slug="FACEBOOK_GET_POST_REACTIONS",
        required_permissions=("pages_read_engagement",),
    ),
    # X / Twitter
    CapabilitySpec(
        platform=SocialPlatform.TWITTER,
        scope=AnalyticsScope.POST,
        metric_key="impressions",
        display_name="Impressions",
        metric_type=MetricAggregationType.PERIOD,
        is_supported=True,
        historical_supported=True,
        max_historical_days=30,
        provider_tool_slug="TWITTER_GET_POST_ANALYTICS",
        required_permissions=("tweet.read", "users.read"),
        limitation_note="Requires X API tier supporting TWITTER_GET_POST_ANALYTICS.",
    ),
    CapabilitySpec(
        platform=SocialPlatform.TWITTER,
        scope=AnalyticsScope.POST,
        metric_key="likes",
        display_name="Likes",
        metric_type=MetricAggregationType.PERIOD,
        is_supported=True,
        historical_supported=True,
        max_historical_days=30,
        provider_tool_slug="TWITTER_GET_POST_ANALYTICS",
        required_permissions=("tweet.read",),
    ),
    CapabilitySpec(
        platform=SocialPlatform.TWITTER,
        scope=AnalyticsScope.POST,
        metric_key="shares",
        display_name="Reposts",
        metric_type=MetricAggregationType.PERIOD,
        is_supported=True,
        historical_supported=True,
        max_historical_days=30,
        provider_tool_slug="TWITTER_GET_POST_ANALYTICS",
        required_permissions=("tweet.read",),
    ),
    CapabilitySpec(
        platform=SocialPlatform.TWITTER,
        scope=AnalyticsScope.POST,
        metric_key="comments",
        display_name="Replies",
        metric_type=MetricAggregationType.PERIOD,
        is_supported=True,
        historical_supported=True,
        max_historical_days=30,
        provider_tool_slug="TWITTER_GET_POST_ANALYTICS",
        required_permissions=("tweet.read",),
    ),
    # Pinterest
    CapabilitySpec(
        platform=SocialPlatform.PINTEREST,
        scope=AnalyticsScope.ACCOUNT,
        metric_key="impressions",
        display_name="Impressions",
        metric_type=MetricAggregationType.PERIOD,
        is_supported=True,
        historical_supported=True,
        max_historical_days=90,
        provider_tool_slug="PINTEREST_GET_ACCOUNT_ANALYTICS",
        required_permissions=("user_accounts:read", "pins:read"),
        limitation_note="Recent daily values may remain in PROCESSING status.",
    ),
    CapabilitySpec(
        platform=SocialPlatform.PINTEREST,
        scope=AnalyticsScope.ACCOUNT,
        metric_key="clicks",
        display_name="Pin Clicks",
        metric_type=MetricAggregationType.PERIOD,
        is_supported=True,
        historical_supported=True,
        max_historical_days=90,
        provider_tool_slug="PINTEREST_GET_ACCOUNT_ANALYTICS",
        required_permissions=("user_accounts:read",),
    ),
    CapabilitySpec(
        platform=SocialPlatform.PINTEREST,
        scope=AnalyticsScope.ACCOUNT,
        metric_key="saves",
        display_name="Saves",
        metric_type=MetricAggregationType.PERIOD,
        is_supported=True,
        historical_supported=True,
        max_historical_days=90,
        provider_tool_slug="PINTEREST_GET_ACCOUNT_ANALYTICS",
        required_permissions=("user_accounts:read",),
    ),
    CapabilitySpec(
        platform=SocialPlatform.PINTEREST,
        scope=AnalyticsScope.POST,
        metric_key="impressions",
        display_name="Pin Impressions",
        metric_type=MetricAggregationType.PERIOD,
        is_supported=True,
        historical_supported=True,
        max_historical_days=90,
        provider_tool_slug="PINTEREST_GET_PIN_ANALYTICS",
        required_permissions=("pins:read",),
    ),
    CapabilitySpec(
        platform=SocialPlatform.PINTEREST,
        scope=AnalyticsScope.POST,
        metric_key="clicks",
        display_name="Pin Clicks",
        metric_type=MetricAggregationType.PERIOD,
        is_supported=True,
        historical_supported=True,
        max_historical_days=90,
        provider_tool_slug="PINTEREST_GET_PIN_ANALYTICS",
        required_permissions=("pins:read",),
    ),
    CapabilitySpec(
        platform=SocialPlatform.PINTEREST,
        scope=AnalyticsScope.POST,
        metric_key="saves",
        display_name="Pin Saves",
        metric_type=MetricAggregationType.PERIOD,
        is_supported=True,
        historical_supported=True,
        max_historical_days=90,
        provider_tool_slug="PINTEREST_GET_PIN_ANALYTICS",
        required_permissions=("pins:read",),
    ),
)


async def seed_analytics_capabilities(db: AsyncSession) -> list[AnalyticsMetricCapability]:
    """Idempotently seed platform analytics capabilities into PostgreSQL."""
    existing = {
        (c.platform, c.scope, c.metric_key): c
        for c in (await db.execute(select(AnalyticsMetricCapability))).scalars().all()
    }
    rows: list[AnalyticsMetricCapability] = []
    for spec in PLATFORM_CAPABILITY_REGISTRY:
        key = (spec.platform, spec.scope, spec.metric_key)
        row = existing.get(key)
        if row is None:
            row = AnalyticsMetricCapability(
                platform=spec.platform,
                scope=spec.scope,
                metric_key=spec.metric_key,
                display_name=spec.display_name,
                metric_type=spec.metric_type,
                is_supported=spec.is_supported,
                historical_supported=spec.historical_supported,
                max_historical_days=spec.max_historical_days,
                provider_tool_slug=spec.provider_tool_slug,
                required_permissions=list(spec.required_permissions),
                limitation_note=spec.limitation_note,
            )
            db.add(row)
        else:
            row.display_name = spec.display_name
            row.metric_type = spec.metric_type
            row.is_supported = spec.is_supported
            row.historical_supported = spec.historical_supported
            row.max_historical_days = spec.max_historical_days
            row.provider_tool_slug = spec.provider_tool_slug
            row.required_permissions = list(spec.required_permissions)
            row.limitation_note = spec.limitation_note
        rows.append(row)
    await db.flush()
    return rows


def get_static_capabilities_payload() -> list[dict[str, Any]]:
    """Return capability specs serialized for API responses or seeding fallback."""
    return [
        {
            "platform": spec.platform.value,
            "scope": spec.scope.value,
            "metric_key": spec.metric_key,
            "display_name": spec.display_name,
            "metric_type": spec.metric_type.value,
            "is_supported": spec.is_supported,
            "historical_supported": spec.historical_supported,
            "max_historical_days": spec.max_historical_days,
            "provider_tool_slug": spec.provider_tool_slug,
            "required_permissions": list(spec.required_permissions),
            "limitation_note": spec.limitation_note,
        }
        for spec in PLATFORM_CAPABILITY_REGISTRY
    ]
