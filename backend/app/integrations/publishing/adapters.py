import asyncio
import logging
from typing import Any

from app.integrations.composio.client import map_composio_exception, normalize_sdk_object
from app.integrations.publishing.base import (
    PlatformPublishingAdapter,
    PublishingAdapterError,
    PublishingPayload,
    PublishingResult,
)
from app.modules.publishing.models import PublishingErrorCategory
from app.modules.social_accounts.models import SocialPlatform

logger = logging.getLogger(__name__)


def _classify_response_error(
    message: str,
    *,
    status_code: int | None = None,
    retry_after: int | None = None,
) -> PublishingAdapterError:
    lower = message.lower()
    if status_code == 429 or "rate limit" in lower or "too many requests" in lower:
        return PublishingAdapterError(
            PublishingErrorCategory.RATE_LIMITED,
            "Provider rate limit reached. Retrying after cooldown.",
            retry_after_seconds=retry_after or 60,
        )
    if "credit" in lower or "quota exceeded" in lower or "billing" in lower:
        return PublishingAdapterError(
            PublishingErrorCategory.CREDITS_EXHAUSTED,
            "Provider API credits or quota exhausted.",
        )
    if status_code in (401, 403) or "unauthorized" in lower or "expired" in lower or "revoked" in lower:
        return PublishingAdapterError(
            PublishingErrorCategory.AUTH_REVOKED,
            "Social account authorization is invalid or expired. Please reconnect.",
            requires_reconnection=True,
        )
    if "permission" in lower or "scope" in lower or "forbidden" in lower:
        return PublishingAdapterError(
            PublishingErrorCategory.PERMISSION_DENIED,
            "Connected account lacks required publishing permissions.",
            requires_reconnection=True,
        )
    if "media" in lower or "image" in lower or "video" in lower or "aspect ratio" in lower:
        return PublishingAdapterError(
            PublishingErrorCategory.UNSUPPORTED_MEDIA,
            "Attached media format or dimensions were rejected by the platform.",
        )
    if status_code == 400 or "invalid" in lower or "character" in lower or "validation" in lower:
        return PublishingAdapterError(
            PublishingErrorCategory.INVALID_CONTENT,
            "Post content was rejected by the platform validation rules.",
        )
    if "timeout" in lower or status_code == 504:
        return PublishingAdapterError(
            PublishingErrorCategory.UNCERTAIN_OUTCOME,
            "Request timed out after submission; manual verification is required.",
            requires_verification=True,
        )
    return PublishingAdapterError(
        PublishingErrorCategory.RETRYABLE,
        "Temporary provider error while publishing.",
    )


def _extract_data(res: Any) -> dict[str, Any]:
    dumped = normalize_sdk_object(res)
    if dumped.get("successful") is False:
        err_msg = str(dumped.get("error") or dumped.get("message") or "Tool execution failed")
        raise _classify_response_error(err_msg)
    data = dumped.get("data") or dumped.get("response_data") or dumped
    return data if isinstance(data, dict) else {"raw": data}


async def _execute_tool(
    composio_client: Any,
    *,
    slug: str,
    arguments: dict[str, Any],
    payload: PublishingPayload,
) -> dict[str, Any]:
    try:
        res = await composio_client.tools.execute(
            slug=slug,
            arguments=arguments,
            connected_account_id=payload.connected_account_id,
            user_id=payload.provider_user_id,
            dangerously_skip_version_check=True,
        )
        return _extract_data(res)
    except PublishingAdapterError:
        raise
    except Exception as exc:
        mapped = map_composio_exception(exc)
        if mapped.sanitized_code == "PROVIDER_TIMEOUT":
            raise PublishingAdapterError(
                PublishingErrorCategory.UNCERTAIN_OUTCOME,
                "Provider request timed out after submission; verification required.",
                requires_verification=True,
            ) from exc
        if mapped.sanitized_code == "PROVIDER_RATE_LIMITED":
            raise PublishingAdapterError(
                PublishingErrorCategory.RATE_LIMITED,
                mapped.message,
                retry_after_seconds=mapped.retry_after or 60,
            ) from exc
        if mapped.sanitized_code == "PROVIDER_AUTHORIZATION_INVALID":
            raise PublishingAdapterError(
                PublishingErrorCategory.AUTH_REVOKED,
                mapped.message,
                requires_reconnection=True,
            ) from exc
        raise _classify_response_error(str(exc), status_code=mapped.status_code) from exc


class LinkedInPublishingAdapter(PlatformPublishingAdapter):
    platform = SocialPlatform.LINKEDIN
    max_text_length = 3000
    supports_text_only = True
    supports_images = True
    supports_videos = False

    async def publish(
        self, composio_client: Any, payload: PublishingPayload
    ) -> PublishingResult:
        author = payload.platform_account_id
        if not author.startswith("urn:li:"):
            prefix = "urn:li:organization:" if payload.account_type == "organization" else "urn:li:person:"
            author = f"{prefix}{author}"

        commentary = payload.text
        if payload.link_url and payload.link_url not in commentary:
            commentary = f"{commentary}\n\n{payload.link_url}".strip()

        args: dict[str, Any] = {
            "author": author,
            "commentary": commentary,
            "visibility": "PUBLIC",
            "lifecycleState": "PUBLISHED",
        }
        if payload.media:
            image_urls = [m.url for m in payload.media if m.resource_type == "IMAGE"]
            if image_urls:
                args["images"] = image_urls

        data = await _execute_tool(
            composio_client,
            slug="LINKEDIN_CREATE_LINKED_IN_POST",
            arguments=args,
            payload=payload,
        )
        post_id = str(data.get("id") or data.get("post_id") or "") or None
        post_url = (
            f"https://www.linkedin.com/feed/update/{post_id}/"
            if post_id and post_id.startswith("urn:li:")
            else data.get("url")
        )
        return PublishingResult(
            external_post_id=post_id,
            external_post_url=post_url,
            provider_response_summary={"id": post_id},
        )


class InstagramPublishingAdapter(PlatformPublishingAdapter):
    platform = SocialPlatform.INSTAGRAM
    max_text_length = 2200
    supports_text_only = False
    supports_images = True
    supports_videos = True

    async def publish(
        self, composio_client: Any, payload: PublishingPayload
    ) -> PublishingResult:
        if not payload.media:
            raise PublishingAdapterError(
                PublishingErrorCategory.UNSUPPORTED_MEDIA,
                "Instagram requires an image or video attachment.",
            )

        media = payload.media[0]
        container_args: dict[str, Any] = {
            "ig_user_id": payload.platform_account_id,
            "caption": payload.text,
            "content_type": "video" if media.resource_type == "VIDEO" else "photo",
        }
        if media.resource_type == "VIDEO":
            container_args["video_url"] = media.url
        else:
            container_args["image_url"] = media.url
        if media.alt_text:
            container_args["alt_text"] = media.alt_text

        container_data = await _execute_tool(
            composio_client,
            slug="INSTAGRAM_CREATE_MEDIA_CONTAINER",
            arguments=container_args,
            payload=payload,
        )
        creation_id = container_data.get("id") or container_data.get("creation_id")
        if not creation_id:
            raise PublishingAdapterError(
                PublishingErrorCategory.RETRYABLE,
                "Instagram did not return a media container identifier.",
            )

        # Poll container processing status (especially important for videos/reels)
        for _ in range(10):
            status_data = await _execute_tool(
                composio_client,
                slug="INSTAGRAM_GET_POST_STATUS",
                arguments={"creation_id": str(creation_id), "fields": "status_code,status"},
                payload=payload,
            )
            status_code = str(status_data.get("status_code") or "FINISHED").upper()
            if status_code == "FINISHED":
                break
            if status_code in ("ERROR", "EXPIRED"):
                raise PublishingAdapterError(
                    PublishingErrorCategory.UNSUPPORTED_MEDIA,
                    "Instagram media container processing failed.",
                )
            await asyncio.sleep(2)

        publish_data = await _execute_tool(
            composio_client,
            slug="INSTAGRAM_CREATE_POST",
            arguments={
                "ig_user_id": payload.platform_account_id,
                "creation_id": str(creation_id),
            },
            payload=payload,
        )
        post_id = str(publish_data.get("id") or "") or None
        return PublishingResult(
            external_post_id=post_id,
            external_post_url=publish_data.get("permalink"),
            provider_response_summary={"id": post_id, "creation_id": str(creation_id)},
        )


class FacebookPublishingAdapter(PlatformPublishingAdapter):
    platform = SocialPlatform.FACEBOOK
    max_text_length = 63206
    supports_text_only = True
    supports_images = True
    supports_videos = True

    async def publish(
        self, composio_client: Any, payload: PublishingPayload
    ) -> PublishingResult:
        if payload.media and payload.media[0].resource_type == "IMAGE":
            data = await _execute_tool(
                composio_client,
                slug="FACEBOOK_CREATE_PHOTO_POST",
                arguments={
                    "page_id": payload.platform_account_id,
                    "url": payload.media[0].url,
                    "message": payload.text,
                    "published": True,
                },
                payload=payload,
            )
        else:
            args: dict[str, Any] = {
                "page_id": payload.platform_account_id,
                "message": payload.text,
                "published": True,
            }
            if payload.link_url:
                args["link"] = payload.link_url
            data = await _execute_tool(
                composio_client,
                slug="FACEBOOK_CREATE_POST",
                arguments=args,
                payload=payload,
            )

        post_id = str(data.get("id") or data.get("post_id") or "") or None
        post_url = f"https://www.facebook.com/{post_id}" if post_id else None
        return PublishingResult(
            external_post_id=post_id,
            external_post_url=post_url,
            provider_response_summary={"id": post_id},
        )


class TwitterPublishingAdapter(PlatformPublishingAdapter):
    platform = SocialPlatform.TWITTER
    max_text_length = 280
    supports_text_only = True
    supports_images = True
    supports_videos = False

    async def publish(
        self, composio_client: Any, payload: PublishingPayload
    ) -> PublishingResult:
        text = payload.text
        if payload.link_url and payload.link_url not in text:
            text = f"{text} {payload.link_url}".strip()

        args: dict[str, Any] = {"text": text}
        # Note: X/Twitter media_media_ids requires prior media upload IDs if provided in metadata
        media_ids = payload.target_metadata.get("twitter_media_ids")
        if isinstance(media_ids, list) and media_ids:
            args["media_media_ids"] = [str(mid) for mid in media_ids[:4]]

        data = await _execute_tool(
            composio_client,
            slug="TWITTER_CREATION_OF_A_POST",
            arguments=args,
            payload=payload,
        )
        inner = data.get("data") if isinstance(data.get("data"), dict) else data
        tweet_id = str(inner.get("id") or "") or None
        post_url = f"https://x.com/i/web/status/{tweet_id}" if tweet_id else None
        return PublishingResult(
            external_post_id=tweet_id,
            external_post_url=post_url,
            provider_response_summary={"id": tweet_id},
        )


class PinterestPublishingAdapter(PlatformPublishingAdapter):
    platform = SocialPlatform.PINTEREST
    max_text_length = 800
    supports_text_only = False
    supports_images = True
    supports_videos = False

    async def publish(
        self, composio_client: Any, payload: PublishingPayload
    ) -> PublishingResult:
        if not payload.media:
            raise PublishingAdapterError(
                PublishingErrorCategory.UNSUPPORTED_MEDIA,
                "Pinterest requires an image attachment to create a Pin.",
            )

        board_id = payload.target_metadata.get("board_id")
        if not board_id:
            boards_data = await _execute_tool(
                composio_client,
                slug="PINTEREST_LIST_BOARDS",
                arguments={"page_size": 10},
                payload=payload,
            )
            items = boards_data.get("items") or []
            if isinstance(items, list) and items:
                board_id = items[0].get("id")
        if not board_id:
            raise PublishingAdapterError(
                PublishingErrorCategory.INVALID_CONTENT,
                "No Pinterest board is configured or available for this account.",
            )

        media = payload.media[0]
        args: dict[str, Any] = {
            "board_id": str(board_id),
            "description": payload.text[:800],
            "media_source": {"source_type": "image_url", "url": media.url},
        }
        if payload.target_metadata.get("title"):
            args["title"] = str(payload.target_metadata["title"])[:100]
        if payload.link_url:
            args["link"] = payload.link_url[:2048]
        if media.alt_text:
            args["alt_text"] = media.alt_text[:500]

        data = await _execute_tool(
            composio_client,
            slug="PINTEREST_CREATE_PIN",
            arguments=args,
            payload=payload,
        )
        pin_id = str(data.get("id") or "") or None
        post_url = f"https://www.pinterest.com/pin/{pin_id}/" if pin_id else None
        return PublishingResult(
            external_post_id=pin_id,
            external_post_url=post_url,
            provider_response_summary={"id": pin_id},
        )


PUBLISHING_ADAPTERS: dict[SocialPlatform, PlatformPublishingAdapter] = {
    SocialPlatform.LINKEDIN: LinkedInPublishingAdapter(),
    SocialPlatform.INSTAGRAM: InstagramPublishingAdapter(),
    SocialPlatform.FACEBOOK: FacebookPublishingAdapter(),
    SocialPlatform.TWITTER: TwitterPublishingAdapter(),
    SocialPlatform.PINTEREST: PinterestPublishingAdapter(),
}


def get_publishing_adapter(platform: SocialPlatform) -> PlatformPublishingAdapter:
    """Return the publishing adapter for a supported social platform."""
    adapter = PUBLISHING_ADAPTERS.get(platform)
    if adapter is None:
        raise PublishingAdapterError(
            PublishingErrorCategory.INVALID_CONTENT,
            f"Unsupported publishing platform: {platform}",
        )
    return adapter
