from dataclasses import dataclass
from typing import Any

from app.core.config import get_settings
from app.integrations.base import IntegrationError, PlatformDescriptor, PlatformTarget
from app.integrations.composio.auth import (
    CallbackCompletionResult,
    ComposioAuthClient,
    ConnectLinkResult,
)
from app.integrations.composio.client import get_composio_client, map_composio_exception
from app.integrations.platforms import PLATFORM_ADAPTERS, get_platform_adapter
from app.modules.social_accounts.models import SocialPlatform


@dataclass(frozen=True, slots=True)
class PlatformAvailability:
    """Public platform availability without exposing secret configuration IDs."""

    descriptor: PlatformDescriptor
    configured: bool
    configuration_reason: str | None


class ComposioIntegrationService:
    """Provider-independent integration facade backed by Composio."""

    def __init__(self, auth_client: ComposioAuthClient | None = None) -> None:
        self.auth_client = auth_client or ComposioAuthClient()

    def get_auth_config_id(self, platform: SocialPlatform) -> str:
        """Return configured Composio auth_config_id for a platform or empty string."""
        settings = get_settings()
        mapping = {
            SocialPlatform.LINKEDIN: settings.COMPOSIO_LINKEDIN_AUTH_CONFIG_ID,
            SocialPlatform.INSTAGRAM: settings.COMPOSIO_INSTAGRAM_AUTH_CONFIG_ID,
            SocialPlatform.FACEBOOK: settings.COMPOSIO_FACEBOOK_AUTH_CONFIG_ID,
            SocialPlatform.TWITTER: settings.COMPOSIO_TWITTER_AUTH_CONFIG_ID,
            SocialPlatform.PINTEREST: settings.COMPOSIO_PINTEREST_AUTH_CONFIG_ID,
        }
        return mapping[platform].strip()

    def list_platform_availability(self) -> list[PlatformAvailability]:
        """Return configuration availability for all 5 supported platforms."""
        settings = get_settings()
        has_api_key = bool(settings.COMPOSIO_API_KEY.strip())
        results: list[PlatformAvailability] = []
        for platform, adapter in PLATFORM_ADAPTERS.items():
            auth_config_id = self.get_auth_config_id(platform)
            configured = has_api_key and bool(auth_config_id)
            reason: str | None = None
            if not has_api_key:
                reason = "Composio API key is not configured on the backend."
            elif not auth_config_id:
                if adapter.descriptor.requires_custom_credentials:
                    reason = (
                        f"{adapter.descriptor.display_name} requires a custom Developer OAuth "
                        "auth configuration in Composio."
                    )
                else:
                    reason = (
                        f"{adapter.descriptor.display_name} auth configuration ID is not configured."
                    )
            results.append(
                PlatformAvailability(
                    descriptor=adapter.descriptor,
                    configured=configured,
                    configuration_reason=reason,
                )
            )
        return results

    def require_platform_configured(self, platform: SocialPlatform) -> str:
        """Ensure backend API key and platform auth_config_id are configured."""
        settings = get_settings()
        if not settings.COMPOSIO_API_KEY.strip():
            raise IntegrationError(
                "COMPOSIO_NOT_CONFIGURED",
                "Composio integration is not configured on the server.",
                status_code=503,
            )
        auth_config_id = self.get_auth_config_id(platform)
        if not auth_config_id:
            adapter = get_platform_adapter(platform)
            raise IntegrationError(
                "PLATFORM_CONFIGURATION_REQUIRED",
                f"{adapter.descriptor.display_name} requires auth configuration before connecting.",
                status_code=422,
            )
        return auth_config_id

    async def initiate_connection(
        self,
        *,
        platform: SocialPlatform,
        provider_user_id: str,
        callback_url: str,
        alias: str | None = None,
    ) -> ConnectLinkResult:
        """Create a Composio Connect Link for the given platform and provider_user_id."""
        auth_config_id = self.require_platform_configured(platform)
        return await self.auth_client.create_connect_link(
            provider_user_id=provider_user_id,
            auth_config_id=auth_config_id,
            callback_url=callback_url,
            alias=alias,
        )

    async def complete_callback(
        self,
        *,
        provider_user_id: str,
        session_uri: str,
    ) -> CallbackCompletionResult:
        """Redeem a single-use Composio session_uri after verifying user identity."""
        return await self.auth_client.complete_callback_auth(
            provider_user_id=provider_user_id,
            session_uri=session_uri,
        )

    async def fetch_connected_account(self, connected_account_id: str) -> dict[str, Any]:
        """Fetch raw connected account details from Composio."""
        return await self.auth_client.get_connected_account(connected_account_id)

    async def discover_targets(
        self,
        *,
        platform: SocialPlatform,
        provider_user_id: str,
        connected_account_id: str,
        raw_account: dict[str, Any],
    ) -> list[PlatformTarget]:
        """Discover normalized publishing targets for a connected account."""
        adapter = get_platform_adapter(platform)
        client = get_composio_client()
        try:
            async with client:
                return await adapter.discover_targets(
                    client,
                    provider_user_id=provider_user_id,
                    connected_account_id=connected_account_id,
                    raw_account=raw_account,
                )
        except IntegrationError:
            raise
        except Exception as exc:
            raise map_composio_exception(exc) from exc

    async def revoke_connected_account(
        self,
        connected_account_id: str,
        *,
        revoke_on_delete: bool = True,
    ) -> None:
        """Delete and optionally revoke a connected account on Composio."""
        await self.auth_client.delete_connected_account(
            connected_account_id,
            revoke_on_delete=revoke_on_delete,
        )
