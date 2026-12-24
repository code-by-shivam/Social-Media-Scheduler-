import logging
from typing import Any

from composio import AsyncComposio

from app.core.config import get_settings
from app.integrations.base import IntegrationError

logger = logging.getLogger(__name__)


def get_composio_client() -> AsyncComposio:
    """Instantiate an AsyncComposio client from backend settings."""
    settings = get_settings()
    api_key = settings.COMPOSIO_API_KEY.strip()
    if not api_key:
        raise IntegrationError(
            "COMPOSIO_NOT_CONFIGURED",
            "Composio integration is not configured on the server.",
            status_code=503,
        )
    return AsyncComposio(api_key=api_key)


def map_composio_exception(exc: Exception) -> IntegrationError:
    """Convert raw Composio/HTTP exceptions into sanitized IntegrationError instances."""
    if isinstance(exc, IntegrationError):
        return exc

    status_code = getattr(exc, "status_code", None)
    if status_code is None:
        resp = getattr(exc, "response", None)
        if resp is not None:
            status_code = getattr(resp, "status_code", None)

    retry_after: int | None = None
    headers = getattr(exc, "headers", None)
    if headers is None and getattr(exc, "response", None) is not None:
        headers = getattr(exc.response, "headers", None)
    if headers and isinstance(headers, dict):
        raw_ra = headers.get("retry-after") or headers.get("Retry-After")
        if raw_ra is not None:
            try:
                retry_after = max(int(raw_ra), 1)
            except (TypeError, ValueError):
                retry_after = None

    if status_code == 429:
        return IntegrationError(
            "PROVIDER_RATE_LIMITED",
            "The integration provider is temporarily rate limited. Please retry shortly.",
            status_code=429,
            retry_after=retry_after or 60,
        )
    if status_code in (401, 403):
        return IntegrationError(
            "PROVIDER_AUTHORIZATION_INVALID",
            "Provider authorization is invalid or expired. Reconnection is required.",
            status_code=502,
        )
    if status_code == 404:
        return IntegrationError(
            "PROVIDER_CONNECTION_NOT_FOUND",
            "The provider connection or session could not be found or has expired.",
            status_code=404,
        )
    if status_code == 400:
        return IntegrationError(
            "PROVIDER_VERIFICATION_FAILED",
            "Provider callback verification failed.",
            status_code=400,
        )

    exc_name = type(exc).__name__.lower()
    if "timeout" in exc_name:
        return IntegrationError(
            "PROVIDER_TIMEOUT",
            "Timed out while communicating with the integration provider.",
            status_code=504,
        )

    logger.warning("Composio upstream error (%s): %s", type(exc).__name__, str(exc)[:200])
    return IntegrationError(
        "PROVIDER_UPSTREAM_ERROR",
        "Unable to complete operation with the integration provider.",
        status_code=502,
    )


def normalize_sdk_object(obj: Any) -> dict[str, Any]:
    """Safely convert a Composio Pydantic/SDK response model to a plain dictionary."""
    if obj is None:
        return {}
    if isinstance(obj, dict):
        return obj
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    if hasattr(obj, "dict"):
        return obj.dict()
    return {
        k: getattr(obj, k)
        for k in dir(obj)
        if not k.startswith("_") and not callable(getattr(obj, k))
    }
