from dataclasses import dataclass
import logging
from typing import Any
import uuid

import cloudinary
import cloudinary.uploader
from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings

logger = logging.getLogger(__name__)

ALLOWED_MEDIA_MIME_TYPES = frozenset(
    {
        "image/png",
        "image/jpeg",
        "image/webp",
        "image/gif",
        "video/mp4",
        "video/quicktime",
    }
)
MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_VIDEO_BYTES = 100 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class CloudinaryUploadResult:
    """Normalized Cloudinary upload result."""

    public_id: str
    secure_url: str
    resource_type: str
    mime_type: str
    bytes_size: int
    width: int | None
    height: int | None
    original_filename: str


class CloudinaryMediaService:
    """Organization-scoped Cloudinary media upload and verification service."""

    def __init__(self) -> None:
        settings = get_settings()
        if settings.cloudinary_enabled:
            cloudinary.config(
                cloud_name=settings.CLOUDINARY_CLOUD_NAME,
                api_key=settings.CLOUDINARY_API_KEY,
                api_secret=settings.CLOUDINARY_API_SECRET,
                secure=True,
            )

    def ensure_configured(self) -> None:
        settings = get_settings()
        if not settings.cloudinary_enabled:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Cloudinary media storage is not configured on the server.",
            )

    async def upload_media(
        self,
        *,
        organization_id: uuid.UUID,
        file: UploadFile,
    ) -> CloudinaryUploadResult:
        """Validate and upload an image or video asset to Cloudinary."""
        self.ensure_configured()
        content_type = (file.content_type or "").lower()
        if content_type not in ALLOWED_MEDIA_MIME_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported media type. Allowed: PNG, JPEG, WebP, GIF, MP4, MOV.",
            )

        is_video = content_type.startswith("video/")
        max_bytes = MAX_VIDEO_BYTES if is_video else MAX_IMAGE_BYTES
        data = await file.read(max_bytes + 1)
        if not data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded media file is empty.",
            )
        if len(data) > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail=f"Media file exceeds maximum size of {max_bytes // (1024 * 1024)} MB.",
            )

        settings = get_settings()
        folder = f"{settings.CLOUDINARY_FOLDER}/orgs/{organization_id}"
        resource_type = "video" if is_video else "image"
        result: dict[str, Any] = cloudinary.uploader.upload(
            data,
            folder=folder,
            resource_type=resource_type,
            use_filename=False,
            unique_filename=True,
        )

        return CloudinaryUploadResult(
            public_id=str(result["public_id"]),
            secure_url=str(result["secure_url"]),
            resource_type="VIDEO" if is_video else "IMAGE",
            mime_type=content_type,
            bytes_size=int(result.get("bytes") or len(data)),
            width=result.get("width"),
            height=result.get("height"),
            original_filename=file.filename or f"media-{uuid.uuid4().hex}",
        )
