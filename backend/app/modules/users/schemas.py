from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict


class UserProfileResponse(BaseModel):
    """Publicly safe authenticated user profile."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    full_name: str
    email: str
    avatar_url: str | None = None
    is_active: bool
    has_password: bool = False
    google_linked: bool = False
    last_login_at: datetime | None = None
    created_at: datetime
