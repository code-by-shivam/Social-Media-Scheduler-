from typing import Any

from app.integrations.base import PlatformAdapter, PlatformDescriptor, PlatformTarget
from app.integrations.composio.client import normalize_sdk_object
from app.integrations.platforms.linkedin import extract_scopes
from app.modules.social_accounts.models import SocialPlatform


class InstagramAdapter(PlatformAdapter):
    """Instagram Business/Creator account discovery and capability verification."""

    descriptor = PlatformDescriptor(
        platform=SocialPlatform.INSTAGRAM,
        display_name="Instagram",
        toolkit_slug="instagram",
        account_target_label="Instagram Business / Creator Account",
        requires_custom_credentials=False,
        description="Connect eligible Instagram Business or Creator accounts via Composio OAuth.",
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
            res = await composio_client.tools.execute(
                slug="INSTAGRAM_GET_USER_INFO",
                arguments={},
                connected_account_id=connected_account_id,
                user_id=provider_user_id,
                dangerously_skip_version_check=True,
            )
            dumped = normalize_sdk_object(res)
            profile = dumped.get("data") or dumped.get("response_data") or {}
        except Exception:
            profile = {}

        if not isinstance(profile, dict):
            profile = {}

        ig_id = profile.get("id") or profile.get("user_id") or f"ig_{connected_account_id}"
        username = profile.get("username")
        name = profile.get("name") or username or raw_account.get("alias") or "Instagram Account"
        account_type = str(profile.get("account_type") or "business_account").lower()
        eligible = account_type in ("business", "business_account", "media_creator", "creator")
        has_publish_scope = any(
            s in scopes
            for s in ("instagram_content_publish", "instagram_basic", "pages_show_list")
        )
        can_publish = eligible and ("instagram_content_publish" in scopes or has_publish_scope)

        return [
            PlatformTarget(
                platform_account_id=str(ig_id),
                account_name=str(name),
                username=str(username) if username else None,
                profile_image_url=profile.get("profile_picture_url"),
                account_type=account_type,
                capabilities=self.build_capabilities(
                    scopes=scopes,
                    verified_publishing=can_publish,
                    target_eligible=eligible,
                    unsupported_reason=(
                        None
                        if eligible
                        else "Instagram account must be a Business or Creator account"
                    ),
                ),
                metadata={"toolkit": "instagram", "account_type": account_type},
            )
        ]
