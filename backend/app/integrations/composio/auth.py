from dataclasses import dataclass
from typing import Any
import uuid

from app.integrations.base import IntegrationError
from app.integrations.composio.client import (
    get_composio_client,
    map_composio_exception,
    normalize_sdk_object,
)


def derive_provider_user_id(organization_id: uuid.UUID, user_id: uuid.UUID) -> str:
    """Derive a deterministic, server-owned Composio user_id scoped to org + user."""
    return f"sp_{organization_id.hex[:16]}_{user_id.hex[:16]}"


@dataclass(frozen=True, slots=True)
class ConnectLinkResult:
    """Result of initiating a Composio Connect Link flow."""

    connection_reference: str
    redirect_url: str


@dataclass(frozen=True, slots=True)
class CallbackCompletionResult:
    """Result of redeeming a Composio callback session_uri."""

    connected_account_id: str
    toolkit_slug: str


class ComposioAuthClient:
    """Low-level wrapper around Composio Connected Accounts SDK operations."""

    async def create_connect_link(
        self,
        *,
        provider_user_id: str,
        auth_config_id: str,
        callback_url: str,
        alias: str | None = None,
    ) -> ConnectLinkResult:
        client = get_composio_client()
        try:
            async with client:
                req = await client.connected_accounts.link(
                    user_id=provider_user_id,
                    auth_config_id=auth_config_id,
                    callback_url=callback_url,
                    alias=alias,
                    allow_multiple=True,
                )
        except Exception as exc:
            raise map_composio_exception(exc) from exc

        redirect_url = getattr(req, "redirect_url", None) or getattr(req, "redirectUrl", None)
        connection_id = getattr(req, "id", None) or getattr(req, "connected_account_id", None)
        if not redirect_url or not connection_id:
            raise IntegrationError(
                "PROVIDER_INVALID_LINK_RESPONSE",
                "Integration provider did not return a valid authorization link.",
                status_code=502,
            )
        return ConnectLinkResult(
            connection_reference=str(connection_id),
            redirect_url=str(redirect_url),
        )

    async def complete_callback_auth(
        self,
        *,
        provider_user_id: str,
        session_uri: str,
    ) -> CallbackCompletionResult:
        client = get_composio_client()
        try:
            async with client:
                res = await client.connected_accounts.complete_auth(
                    user_id=provider_user_id,
                    session_uri=session_uri,
                )
        except Exception as exc:
            raise map_composio_exception(exc) from exc

        data = normalize_sdk_object(res)
        connected_account_id = (
            data.get("connected_account_id")
            or data.get("connectedAccountId")
            or data.get("id")
        )
        toolkit_slug = (
            data.get("toolkit_slug")
            or data.get("toolkitSlug")
            or (data.get("toolkit") or {}).get("slug")
            or ""
        )
        if not connected_account_id:
            raise IntegrationError(
                "PROVIDER_VERIFICATION_FAILED",
                "Callback identity verification did not yield a connected account.",
                status_code=400,
            )
        return CallbackCompletionResult(
            connected_account_id=str(connected_account_id),
            toolkit_slug=str(toolkit_slug),
        )

    async def get_connected_account(self, connected_account_id: str) -> dict[str, Any]:
        client = get_composio_client()
        try:
            async with client:
                account = await client.connected_accounts.get(connected_account_id)
        except Exception as exc:
            raise map_composio_exception(exc) from exc
        return normalize_sdk_object(account)

    async def delete_connected_account(
        self,
        connected_account_id: str,
        *,
        revoke_on_delete: bool = True,
    ) -> None:
        client = get_composio_client()
        try:
            async with client:
                await client.connected_accounts.delete(
                    connected_account_id,
                    revoke_on_delete=revoke_on_delete,
                )
        except Exception as exc:
            mapped = map_composio_exception(exc)
            if mapped.sanitized_code == "PROVIDER_CONNECTION_NOT_FOUND":
                return
            raise mapped from exc
