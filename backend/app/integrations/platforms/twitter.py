from typing import Any

from app.integrations.base import PlatformAdapter, PlatformDescriptor, PlatformTarget
from app.integrations.composio.client import normalize_sdk_object
from app.integrations.platforms.linkedin import extract_scopes
from app.modules.social_accounts.models import SocialPlatform


class TwitterAdapter(PlatformAdapter):
    """X / Twitter adapter requiring custom developer OAuth credentials."""

    descriptor = PlatformDescriptor(
        platform=SocialPlatform.TWITTER,
        display_name="X / Twitter",
        toolkit_slug="twitter",
        account_target_label="X / Twitter Account",
        requires_custom_credentials=True,
        description="Requires a custom X/Twitter Developer OAuth 2.0 auth configuration in Composio.",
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
        user_data: dict[str, Any] = {}
        try:
            res = await composio_client.tools.execute(
                slug="TWITTER_USER_LOOKUP_ME",
                arguments={},
                connected_account_id=connected_account_id,
                user_id=provider_user_id,
                dangerously_skip_version_check=True,
            )
            dumped = normalize_sdk_object(res)
            payload = dumped.get("data") or dumped.get("response_data") or {}
            user_data = payload.get("data") if isinstance(payload, dict) and "data" in payload else payload
        except Exception:
            user_data = {}

        if not isinstance(user_data, dict):
            user_data = {}

        x_id = user_data.get("id") or f"x_{connected_account_id}"
        username = user_data.get("username")
        name = user_data.get("name") or username or raw_account.get("alias") or "X / Twitter Account"
        can_publish = "tweet.write" in scopes

        return [
            PlatformTarget(
                platform_account_id=str(x_id),
                account_name=str(name),
                username=str(username) if username else None,
                profile_image_url=user_data.get("profile_image_url"),
                account_type="profile",
                capabilities=self.build_capabilities(
                    scopes=scopes,
                    verified_publishing=can_publish,
                    target_eligible=True,
                    unsupported_reason=None if can_publish else "Missing tweet.write scope",
                ),
                metadata={"toolkit": "twitter"},
            )
        ]
