from typing import Any

from app.integrations.base import PlatformAdapter, PlatformDescriptor, PlatformTarget
from app.integrations.composio.client import normalize_sdk_object
from app.integrations.platforms.linkedin import extract_scopes
from app.modules.social_accounts.models import SocialPlatform


class FacebookAdapter(PlatformAdapter):
    """Facebook Pages target discovery (personal profiles are not supported)."""

    descriptor = PlatformDescriptor(
        platform=SocialPlatform.FACEBOOK,
        display_name="Facebook",
        toolkit_slug="facebook",
        account_target_label="Facebook Page",
        requires_custom_credentials=False,
        description="Connect supported Facebook Pages via Composio-managed OAuth.",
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
        pages: list[dict[str, Any]] = []
        try:
            res = await composio_client.tools.proxy(
                endpoint="/me/accounts",
                method="GET",
                connected_account_id=connected_account_id,
                user_id=provider_user_id,
                parameters=[{"name": "fields", "value": "id,name,username,picture{url},tasks"}],
            )
            dumped = normalize_sdk_object(res)
            payload = dumped.get("data") or dumped.get("response_data") or dumped
            if isinstance(payload, dict) and isinstance(payload.get("data"), list):
                pages = payload["data"]
        except Exception:
            pages = []

        if not pages:
            return [
                PlatformTarget(
                    platform_account_id=f"fb_unverified_{connected_account_id}",
                    account_name=raw_account.get("alias") or "Facebook Account (No Eligible Pages)",
                    username=None,
                    profile_image_url=None,
                    account_type="personal_profile_unsupported",
                    capabilities=self.build_capabilities(
                        scopes=scopes,
                        verified_publishing=False,
                        target_eligible=False,
                        unsupported_reason=(
                            "No eligible Facebook Pages returned. Personal profiles are not supported for publishing."
                        ),
                    ),
                    metadata={"toolkit": "facebook", "pages_discovered": 0},
                )
            ]

        targets: list[PlatformTarget] = []
        has_publish_scope = any(
            s in scopes for s in ("pages_manage_posts", "pages_read_engagement")
        )
        for page in pages:
            page_id = str(page.get("id") or "")
            if not page_id:
                continue
            pic = ((page.get("picture") or {}).get("data") or {}).get("url")
            tasks = page.get("tasks") or []
            can_create_content = "CREATE_CONTENT" in tasks or has_publish_scope
            targets.append(
                PlatformTarget(
                    platform_account_id=page_id,
                    account_name=str(page.get("name") or f"Facebook Page {page_id}"),
                    username=page.get("username"),
                    profile_image_url=pic,
                    account_type="page",
                    capabilities=self.build_capabilities(
                        scopes=scopes,
                        verified_publishing=can_create_content,
                        target_eligible=True,
                        unsupported_reason=(
                            None
                            if can_create_content
                            else "Page lacks pages_manage_posts permission"
                        ),
                    ),
                    metadata={"toolkit": "facebook", "page_id": page_id},
                )
            )
        return targets
