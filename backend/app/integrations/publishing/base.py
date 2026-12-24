from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from app.modules.publishing.models import PublishingErrorCategory
from app.modules.social_accounts.models import SocialPlatform


@dataclass(frozen=True, slots=True)
class MediaItem:
    """Resolved Cloudinary media item passed to publishing adapters."""

    id: str
    url: str
    resource_type: str  # IMAGE or VIDEO
    mime_type: str
    alt_text: str | None = None


@dataclass(frozen=True, slots=True)
class PublishingPayload:
    """Immutable, resolved publishing payload for a single social account target."""

    platform: SocialPlatform
    connected_account_id: str
    provider_user_id: str
    platform_account_id: str
    account_type: str
    text: str
    link_url: str | None = None
    media: tuple[MediaItem, ...] = ()
    target_metadata: dict[str, Any] = field(default_factory=dict)
    idempotency_key: str = ""


@dataclass(frozen=True, slots=True)
class PublishingResult:
    """Outcome of a single external platform publication."""

    external_post_id: str | None
    external_post_url: str | None
    provider_response_summary: dict[str, Any] = field(default_factory=dict)


class PublishingAdapterError(Exception):
    """Classified publishing error produced by a platform adapter."""

    def __init__(
        self,
        category: PublishingErrorCategory,
        message: str,
        *,
        retry_after_seconds: int | None = None,
        requires_reconnection: bool = False,
        requires_verification: bool = False,
    ) -> None:
        super().__init__(message)
        self.category = category
        self.message = message
        self.retry_after_seconds = retry_after_seconds
        self.requires_reconnection = requires_reconnection
        self.requires_verification = requires_verification


class PlatformPublishingAdapter(ABC):
    """Abstract interface for platform-specific social media publishing via Composio."""

    platform: SocialPlatform
    max_text_length: int
    supports_text_only: bool = True
    supports_images: bool = True
    supports_videos: bool = False

    def validate_payload(self, payload: PublishingPayload) -> list[str]:
        """Validate effective content and media for this platform. Returns error messages."""
        errors: list[str] = []
        text_len = len((payload.text or "").strip())
        if text_len > self.max_text_length:
            errors.append(
                f"Content length ({text_len}) exceeds {self.platform.value} limit ({self.max_text_length})."
            )
        if not self.supports_text_only and not payload.media:
            errors.append(f"{self.platform.value} requires at least one image or video attachment.")
        if text_len == 0 and not payload.media and not payload.link_url:
            errors.append("Post content cannot be empty.")
        return errors

    @abstractmethod
    async def publish(
        self,
        composio_client: Any,
        payload: PublishingPayload,
    ) -> PublishingResult:
        """Execute publication on the target platform and return external identifiers."""
