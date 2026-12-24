from dataclasses import dataclass
import logging

from redis.exceptions import RedisError

from app.core.config import get_settings
from app.infrastructure.redis import get_redis_client

logger = logging.getLogger(__name__)

_RATE_LIMIT_LUA = """
local current = redis.call('INCR', KEYS[1])
if current == 1 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end
local ttl = redis.call('TTL', KEYS[1])
if ttl < 0 then
    ttl = tonumber(ARGV[1])
    redis.call('EXPIRE', KEYS[1], ttl)
end
return {current, ttl}
"""


@dataclass(frozen=True, slots=True)
class RateLimitResult:
    """Outcome of a rate-limit evaluation."""

    allowed: bool
    current_count: int
    limit: int
    retry_after: int


async def check_rate_limit(
    key: str,
    max_attempts: int,
    window_seconds: int,
) -> RateLimitResult:
    """Atomically increment and evaluate a Redis-backed rate-limit counter."""
    settings = get_settings()
    try:
        client = get_redis_client()
        result = await client.eval(_RATE_LIMIT_LUA, 1, key, str(window_seconds))
        current_count = int(result[0])
        ttl = max(int(result[1]), 1)
        allowed = current_count <= max_attempts
        return RateLimitResult(
            allowed=allowed,
            current_count=current_count,
            limit=max_attempts,
            retry_after=0 if allowed else ttl,
        )
    except RedisError as exc:
        logger.warning("Redis unavailable during rate limit check for %s: %s", key, exc)
        if settings.RATE_LIMIT_FAIL_OPEN:
            return RateLimitResult(
                allowed=True,
                current_count=0,
                limit=max_attempts,
                retry_after=0,
            )
        return RateLimitResult(
            allowed=False,
            current_count=max_attempts + 1,
            limit=max_attempts,
            retry_after=60,
        )


async def reset_rate_limit(key: str) -> None:
    """Clear a rate-limit counter in Redis."""
    try:
        client = get_redis_client()
        await client.delete(key)
    except RedisError as exc:
        logger.warning("Redis unavailable during rate limit reset for %s: %s", key, exc)
