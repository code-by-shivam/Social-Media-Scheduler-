from dataclasses import dataclass
import logging

from redis.exceptions import RedisError

from app.core.config import get_settings
from app.infrastructure.rate_limiter import check_rate_limit
from app.infrastructure.redis import get_redis_client
from app.modules.social_accounts.models import SocialPlatform

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class PublishingRateLimitDecision:
    """Result of evaluating all applicable publishing rate-limit scopes."""

    allowed: bool
    scope: str | None = None
    retry_after_seconds: int = 0
    reason: str | None = None


async def set_provider_cooldown(
    *,
    external_target_key: str,
    platform: SocialPlatform,
    retry_after_seconds: int,
) -> None:
    """Record a provider-requested Retry-After cooldown in Redis without sleeping."""
    ttl = max(int(retry_after_seconds), 1)
    try:
        redis = get_redis_client()
        await redis.setex(f"pub:cooldown:account:{external_target_key}", ttl, str(ttl))
    except RedisError as exc:
        logger.warning("Failed to persist provider cooldown for %s: %s", external_target_key, exc)


async def check_publishing_rate_limits(
    *,
    external_target_key: str,
    platform: SocialPlatform,
    provider_app_key: str = "default",
) -> PublishingRateLimitDecision:
    """Evaluate provider cooldowns and distributed Redis rate limits across all 4 scopes."""
    settings = get_settings()

    # 1. Check active provider Retry-After cooldown
    try:
        redis = get_redis_client()
        cooldown_ttl = await redis.ttl(f"pub:cooldown:account:{external_target_key}")
        if cooldown_ttl and cooldown_ttl > 0:
            return PublishingRateLimitDecision(
                allowed=False,
                scope="provider_cooldown",
                retry_after_seconds=int(cooldown_ttl),
                reason=f"Provider cooldown active for account; retry in {cooldown_ttl}s.",
            )
    except RedisError as exc:
        logger.warning("Redis unavailable checking cooldown for %s: %s", external_target_key, exc)

    # 2. Check configured hierarchical rate limits
    scopes = (
        (
            "social_account",
            f"pub:rl:account:{external_target_key}",
            settings.PUBLISHING_ACCOUNT_RATE_LIMIT,
            settings.PUBLISHING_ACCOUNT_RATE_WINDOW_SECONDS,
        ),
        (
            "platform",
            f"pub:rl:platform:{platform.value}",
            settings.PUBLISHING_PLATFORM_RATE_LIMIT,
            settings.PUBLISHING_PLATFORM_RATE_WINDOW_SECONDS,
        ),
        (
            "provider_app",
            f"pub:rl:app:{provider_app_key}",
            settings.PUBLISHING_PROVIDER_APP_RATE_LIMIT,
            settings.PUBLISHING_PROVIDER_APP_RATE_WINDOW_SECONDS,
        ),
        (
            "composio",
            "pub:rl:composio:global",
            settings.PUBLISHING_COMPOSIO_RATE_LIMIT,
            settings.PUBLISHING_COMPOSIO_RATE_WINDOW_SECONDS,
        ),
    )

    for scope_name, key, max_attempts, window_seconds in scopes:
        res = await check_rate_limit(key, max_attempts, window_seconds)
        if not res.allowed:
            return PublishingRateLimitDecision(
                allowed=False,
                scope=scope_name,
                retry_after_seconds=max(res.retry_after, 1),
                reason=f"Rate limit reached at {scope_name} scope; deferred for {res.retry_after}s.",
            )

    return PublishingRateLimitDecision(allowed=True)
