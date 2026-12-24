from dataclasses import dataclass
from pathlib import Path
import uuid

from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings

ALLOWED_EXTENSIONS = frozenset({".png", ".jpg", ".jpeg", ".webp"})
ALLOWED_MIME_TYPES = frozenset({"image/png", "image/jpeg", "image/webp"})


@dataclass(frozen=True, slots=True)
class ValidatedImage:
    """Validated image payload ready for storage."""

    content: bytes
    extension: str
    content_type: str


def detect_image_format(data: bytes) -> tuple[str, str] | None:
    """Inspect magic bytes/headers to verify PNG, JPEG, or WebP content."""
    if len(data) >= 24 and data.startswith(b"\x89PNG\r\n\x1a\n") and data[12:16] == b"IHDR":
        return ".png", "image/png"
    if len(data) >= 4 and data.startswith(b"\xff\xd8\xff"):
        return ".jpg", "image/jpeg"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp", "image/webp"
    return None


async def validate_logo_upload(file: UploadFile) -> ValidatedImage:
    """Validate uploaded logo size, extension/content-type, and actual image bytes."""
    settings = get_settings()
    max_bytes = settings.MAX_LOGO_SIZE_BYTES

    if file.filename:
        ext = Path(file.filename).suffix.lower()
        if ext and ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported logo format. Allowed formats: PNG, JPG, JPEG, WebP.",
            )

    if file.content_type and file.content_type.lower() not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported logo content type. Allowed formats: PNG, JPG, JPEG, WebP.",
        )

    data = await file.read(max_bytes + 1)
    if not data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded logo file is empty.",
        )
    if len(data) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Logo file size must not exceed 2 MB.",
        )

    detected = detect_image_format(data)
    if detected is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image file content. Allowed formats: PNG, JPG, JPEG, WebP.",
        )

    ext, content_type = detected
    return ValidatedImage(content=data, extension=ext, content_type=content_type)


class LocalMediaStorageService:
    """Reusable local filesystem storage service for tenant-scoped media."""

    def __init__(self, media_root: str | Path | None = None) -> None:
        root = media_root or get_settings().MEDIA_ROOT
        self.root = Path(root).resolve()

    def _safe_resolve(self, relative_path: str) -> Path:
        candidate = (self.root / relative_path).resolve()
        if not candidate.is_relative_to(self.root):
            raise ValueError("Invalid media storage path.")
        return candidate

    def save_organization_logo(self, organization_id: uuid.UUID, image: ValidatedImage) -> str:
        """Save an organization logo with a unique safe filename and return its relative path."""
        rel_dir = Path("organizations") / str(organization_id)
        target_dir = (self.root / rel_dir).resolve()
        if not target_dir.is_relative_to(self.root):
            raise ValueError("Invalid organization storage directory.")
        target_dir.mkdir(parents=True, exist_ok=True)

        filename = f"{uuid.uuid4().hex}{image.extension}"
        target_file = target_dir / filename
        target_file.write_bytes(image.content)
        return (rel_dir / filename).as_posix()

    def delete_file(self, relative_path: str | None) -> None:
        """Delete a stored media file if it exists inside media root."""
        if not relative_path:
            return
        try:
            target = self._safe_resolve(relative_path)
        except ValueError:
            return
        if target.is_file():
            target.unlink(missing_ok=True)

    def get_file_path(self, relative_path: str | None) -> Path | None:
        """Resolve a stored relative path to an existing file on disk."""
        if not relative_path:
            return None
        try:
            target = self._safe_resolve(relative_path)
        except ValueError:
            return None
        return target if target.is_file() else None
