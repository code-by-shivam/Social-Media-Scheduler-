from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from app.modules.social_accounts.models import SocialPlatform


class IntegrationError(Exception):
    """Sanitized integration error safe to surface to API callers and audit logs."""

    def __init__(
        self,
        sanitized_code: str,
        message: str,
        *,
        status_code: int = 502,
        retry_after: int | None = None,
    ) -> None:
        super().__init__(message)
        self.sanitized_code = sanitized_code
        self.message = message
        self.status_code = status_code
        self.retry_after = retry_after


@dataclass(frozen=True, slots=True)
class PlatformDescriptor:
    """Static metadata describing a supported social media platform."""

    platform: SocialPlatform
    display_name: str
    toolkit_slug: str
    account_target_label: str
    requires_custom_credentials: bool = False
    description: str = ""


@dataclass(slots=True)
class PlatformTarget:
    """Normalized publishing target or social account discovered from a provider."""

    platform_account_id: str
    account_name: str
    username: str | None = None
    profile_image_url: str | None = None
    account_type: str = "profile"
    capabilities: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)


class PlatformAdapter(ABC):
    """Abstract adapter encapsulating platform-specific metadata and target discovery."""

    descriptor: PlatformDescriptor

    @abstractmethod
    async def discover_targets(
        self,
        composio_client: Any,
        *,
        provider_user_id: str,
        connected_account_id: str,
        raw_account: dict[str, Any],
    ) -> list[PlatformTarget]:
        """Discover authorized publishing targets for a connected account."""

    def build_capabilities(
        self,
        *,
        scopes: list[str] | None = None,
        verified_publishing: bool = False,
        target_eligible: bool = True,
        unsupported_reason: str | None = None,
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Build a transparent, non-inflated capability map from verified provider data."""
        caps: dict[str, Any] = {
            "can_publish": bool(verified_publishing and target_eligible),
            "can_schedule": bool(verified_publishing and target_eligible),
            "can_read_profile": True,
            "target_eligible": target_eligible,
            "verified": verified_publishing,
            "granted_scopes": list(scopes or []),
        }
        if unsupported_reason:
            caps["unsupported_reason"] = unsupported_reason
        if extra:
            caps.update(extra)
        return caps
