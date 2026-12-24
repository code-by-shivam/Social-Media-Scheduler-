from typing import Any

from app.integrations.base import PlatformAdapter, PlatformDescriptor, PlatformTarget
from app.integrations.composio.client import normalize_sdk_object
from app.modules.social_accounts.models import SocialPlatform


def extract_scopes(raw_account: dict[str, Any]) -> list[str]:
    """Extract granted OAuth scopes from a Composio connected account payload."""
    state = raw_account.get("state") or {}
    val = state.get("val") if isinstance(state, dict) else {}
    if not isinstance(val, dict):
        val = {}
    raw_scope = (
        val.get("scope")
        or val.get("scopes")
        or raw_account.get("scopes")
        or ""
    )
    if isinstance(raw_scope, list):
        return [str(s).strip() for s in raw_scope if str(s).strip()]
    if isinstance(raw_scope, str):
        return [s.strip() for s in raw_scope.replace(",", " ").split() if s.strip()]
    return []


class LinkedInAdapter(PlatformAdapter):
    """LinkedIn OAuth and profile/organization target discovery."""

    descriptor = PlatformDescriptor(
        platform=SocialPlatform.LINKEDIN,
        display_name="LinkedIn",
        toolkit_slug="linkedin",
        account_target_label="LinkedIn Profile or Company Page",
        requires_custom_credentials=False,
        description="Connect LinkedIn profiles and organization pages via Composio OAuth.",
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
        profile_data: dict[str, Any] = {}
        try:
            res = await composio_client.tools.execute(
                slug="LINKEDIN_GET_MY_INFO",
                arguments={},
                connected_account_id=connected_account_id,
                user_id=provider_user_id,
                dangerously_skip_version_check=True,
            )
            dumped = normalize_sdk_object(res)
            profile_data = dumped.get("data") or dumped.get("response_data") or {}
        except Exception:
            profile_data = {}

        if not isinstance(profile_data, dict):
            profile_data = {}

        sub = profile_data.get("sub") or profile_data.get("id") or f"li_{connected_account_id}"
        name = (
            profile_data.get("name")
            or f"{profile_data.get('given_name', '')} {profile_data.get('family_name', '')}".strip()
            or raw_account.get("alias")
            or "LinkedIn Account"
        )
        username = profile_data.get("vanityName") or profile_data.get("email")
        picture = profile_data.get("picture")
        can_publish = any(s in scopes for s in ("w_member_social", "w_organization_social"))

        return [
            PlatformTarget(
                platform_account_id=str(sub),
                account_name=str(name),
                username=str(username) if username else None,
                profile_image_url=str(picture) if picture else None,
                account_type="profile",
                capabilities=self.build_capabilities(
                    scopes=scopes,
                    verified_publishing=can_publish,
                    target_eligible=True,
                    unsupported_reason=(
                        None
                        if can_publish
                        else "Missing w_member_social or w_organization_social scope"
                    ),
                ),
                metadata={"toolkit": "linkedin"},
            )
        ]
