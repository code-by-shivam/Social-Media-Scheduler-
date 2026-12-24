from typing import Any

from app.integrations.base import PlatformAdapter, PlatformDescriptor, PlatformTarget
from app.integrations.composio.client import normalize_sdk_object
from app.integrations.platforms.linkedin import extract_scopes
from app.modules.social_accounts.models import SocialPlatform


class PinterestAdapter(PlatformAdapter):
    """Pinterest profile and board target discovery."""

    descriptor = PlatformDescriptor(
        platform=SocialPlatform.PINTEREST,
        display_name="Pinterest",
        toolkit_slug="pinterest",
        account_target_label="Pinterest Business / Creator Profile",
        requires_custom_credentials=False,
        description="Connect Pinterest accounts and boards via Composio OAuth.",
    )

    async def discover_targets(
        self,
        composio_client: Any,
        *,
        provider_user_id: str,
        connected_account_id: str,
        raw_account: dict[str, Any],
    ) -> list[PlatformTarget]:
        scopes = extract_scopes(raw_account)
        profile: dict[str, Any] = {}
        try:
            res = await composio_client.tools.proxy(
                endpoint="/v5/user_account",
                method="GET",
                connected_account_id=connected_account_id,
                user_id=provider_user_id,
            )
            dumped = normalize_sdk_object(res)
            profile = dumped.get("data") or dumped.get("response_data") or {}
        except Exception:
            profile = {}

        if not isinstance(profile, dict):
            profile = {}

        username = profile.get("username")
        pin_id = profile.get("id") or username or f"pin_{connected_account_id}"
        name = profile.get("business_name") or username or raw_account.get("alias") or "Pinterest Account"
        can_publish = "pins:write" in scopes

        return [
            PlatformTarget(
                platform_account_id=str(pin_id),
                account_name=str(name),
                username=str(username) if username else None,
                profile_image_url=profile.get("profile_image"),
                account_type=str(profile.get("account_type") or "profile").lower(),
                capabilities=self.build_capabilities(
                    scopes=scopes,
                    verified_publishing=can_publish,
                    target_eligible=True,
                    unsupported_reason=None if can_publish else "Missing pins:write scope",
                ),
                metadata={"toolkit": "pinterest"},
            )
        ]
