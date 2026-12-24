import logging

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.db.session import verify_database_connection
from app.infrastructure.redis import verify_redis_connection

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health", summary="Health Check", tags=["Health"])
def health_check() -> dict[str, str]:
    """Confirm API service availability."""
    settings = get_settings()
    return {
        "status": "healthy",
        "service": f"{settings.APP_NAME} API",
        "version": settings.APP_VERSION,
    }


@router.get("/health/ready", summary="Infrastructure Readiness Check", tags=["Health"])
async def readiness_check() -> JSONResponse:
    """Verify PostgreSQL and Redis connectivity."""
    services: dict[str, str] = {
        "postgresql": "disconnected",
        "redis": "disconnected",
    }

    try:
        await verify_database_connection()
        services["postgresql"] = "connected"
    except Exception:
        logger.warning("Readiness check failed for PostgreSQL")

    try:
        await verify_redis_connection()
        services["redis"] = "connected"
    except Exception:
        logger.warning("Readiness check failed for Redis")

    is_ready = all(state == "connected" for state in services.values())
    status_code = status.HTTP_200_OK if is_ready else status.HTTP_503_SERVICE_UNAVAILABLE

    return JSONResponse(
        status_code=status_code,
        content={
            "status": "ready" if is_ready else "not_ready",
            "services": services,
        },
    )
