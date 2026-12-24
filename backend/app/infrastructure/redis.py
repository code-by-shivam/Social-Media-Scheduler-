import asyncio

from redis.asyncio import ConnectionPool, Redis

from app.core.config import get_settings

_redis_client: Redis | None = None
_redis_loop: asyncio.AbstractEventLoop | None = None


def create_redis_client(url: str) -> Redis:
    """Create an async Redis client with connection pooling and timeouts."""
    settings = get_settings()
    pool = ConnectionPool.from_url(
        url,
        max_connections=settings.REDIS_MAX_CONNECTIONS,
        socket_timeout=settings.REDIS_SOCKET_TIMEOUT,
        socket_connect_timeout=settings.REDIS_CONNECT_TIMEOUT,
        decode_responses=True,
    )
    return Redis(connection_pool=pool)


def get_redis_client() -> Redis:
    """Return the shared async Redis client, initializing it for the active event loop."""
    global _redis_client, _redis_loop
    try:
        current_loop: asyncio.AbstractEventLoop | None = asyncio.get_running_loop()
    except RuntimeError:
        current_loop = None

    if _redis_client is not None and (
        (_redis_loop is not None and _redis_loop.is_closed())
        or (current_loop is not None and _redis_loop is not None and _redis_loop is not current_loop)
    ):
        _redis_client = None
        _redis_loop = None

    if _redis_client is None:
        settings = get_settings()
        _redis_client = create_redis_client(settings.REDIS_URL)
        _redis_loop = current_loop
    return _redis_client


async def verify_redis_connection() -> None:
    """Verify Redis connectivity using PING."""
    client = get_redis_client()
    await client.ping()


async def close_redis_client() -> None:
    """Close the shared Redis client and release its connection pool."""
    global _redis_client, _redis_loop
    if _redis_client is not None:
        try:
            await _redis_client.aclose()
        except RuntimeError:
            pass
        finally:
            _redis_client = None
            _redis_loop = None
