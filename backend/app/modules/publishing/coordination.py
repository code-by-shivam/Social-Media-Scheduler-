import logging
import uuid

from redis.exceptions import RedisError

from app.core.config import get_settings
from app.infrastructure.redis import get_redis_client
from app.modules.social_accounts.models import SocialPlatform

logger = logging.getLogger(__name__)

_RENEW_LOCK_LUA = """
if redis.call('GET', KEYS[1]) == ARGV[1] then
    return redis.call('EXPIRE', KEYS[1], tonumber(ARGV[2]))
else
    return 0
end
"""

_RELEASE_LOCK_LUA = """
if redis.call('GET', KEYS[1]) == ARGV[1] then
    return redis.call('DEL', KEYS[1])
else
    return 0
end
"""


def build_external_target_key(platform: SocialPlatform, platform_account_id: str) -> str:
    """Build canonical external account coordination key across duplicate connection rows."""
    return f"{platform.value}:{platform_account_id.strip()}"


def account_lock_key(external_target_key: str) -> str:
    return f"pub:lock:account:{external_target_key}"


async def acquire_account_lock(
    external_target_key: str,
    owner_token: str | None = None,
    ttl_seconds: int | None = None,
) -> str | None:
    """Acquire an exclusive Redis lease for an external social account target."""
    token = owner_token or uuid.uuid4().hex
    ttl = ttl_seconds or get_settings().PUBLISHING_LOCK_TTL_SECONDS
    try:
        redis = get_redis_client()
        acquired = await redis.set(account_lock_key(external_target_key), token, nx=True, ex=ttl)
        return token if acquired else None
    except RedisError as exc:
        logger.warning("Redis lock acquisition failed for %s: %s", external_target_key, exc)
        # Returning None ensures we fail closed and rely on DB lease/retry rather than double-publishing.
        return None


async def renew_account_lock(
    external_target_key: str,
    owner_token: str,
    ttl_seconds: int | None = None,
) -> bool:
    """Renew an existing Redis account lock only if still owned by owner_token."""
    ttl = ttl_seconds or get_settings().PUBLISHING_LOCK_TTL_SECONDS
    try:
        redis = get_redis_client()
        result = await redis.eval(
            _RENEW_LOCK_LUA, 1, account_lock_key(external_target_key), owner_token, str(ttl)
        )
        return bool(result)
    except RedisError as exc:
        logger.warning("Redis lock renewal failed for %s: %s", external_target_key, exc)
        return False


async def release_account_lock(external_target_key: str, owner_token: str) -> bool:
    """Release an existing Redis account lock only if still owned by owner_token."""
    try:
        redis = get_redis_client()
        result = await redis.eval(
            _RELEASE_LOCK_LUA, 1, account_lock_key(external_target_key), owner_token
        )
        return bool(result)
    except RedisError as exc:
        logger.warning("Redis lock release failed for %s: %s", external_target_key, exc)
        return False
