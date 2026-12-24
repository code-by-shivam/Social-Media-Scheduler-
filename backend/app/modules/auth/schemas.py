from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.core.security import validate_password_strength
from app.modules.organizations.models import OrganizationType
from app.modules.organizations.schemas import OrganizationResponse, _validate_timezone_value
from app.modules.users.schemas import UserProfileResponse


class RegisterRequest(BaseModel):
    """Public Organization Owner account registration payload."""

    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=8, max_length=128)

    @model_validator(mode="after")
    def validate_passwords(self) -> "RegisterRequest":
        self.full_name = self.full_name.strip()
        if len(self.full_name) < 2:
            raise ValueError("Full name must be at least 2 characters long.")
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        validate_password_strength(self.password)
        return self


class GoogleCompleteRegistrationRequest(BaseModel):
    """Completion payload for a pending Google OAuth registration."""

    model_config = ConfigDict(extra="forbid")

    organization_name: str = Field(min_length=2, max_length=120)
    organization_type: OrganizationType
    industry: str | None = Field(default=None, max_length=120)
    timezone: str = Field(min_length=1, max_length=64)

    @field_validator("organization_name")
    @classmethod
    def clean_org_name(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Organization name must be at least 2 characters long.")
        return cleaned

    @field_validator("industry")
    @classmethod
    def clean_industry(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip()
        return cleaned or None

    @field_validator("timezone")
    @classmethod
    def validate_tz(cls, v: str) -> str:
        return _validate_timezone_value(v)


class GooglePendingInfoResponse(BaseModel):
    """Non-sensitive identity preview for a pending Google registration."""

    email: str
    full_name: str
    avatar_url: str | None = None


class LoginRequest(BaseModel):
    """Email and password login payload."""

    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ChangePasswordRequest(BaseModel):
    """Authenticated password change payload."""

    model_config = ConfigDict(extra="forbid")

    current_password: str | None = Field(default=None, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)
    confirm_new_password: str = Field(min_length=8, max_length=128)

    @model_validator(mode="after")
    def validate_passwords(self) -> "ChangePasswordRequest":
        if self.new_password != self.confirm_new_password:
            raise ValueError("New passwords do not match.")
        validate_password_strength(self.new_password)
        return self


class TokenResponse(BaseModel):
    """Access token and authenticated user profile response."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserProfileResponse
    organization: OrganizationResponse | None = None


class SessionResponse(BaseModel):
    """Active user session metadata."""

    id: uuid.UUID
    user_agent: str | None = None
    ip_address: str | None = None
    created_at: datetime
    last_used_at: datetime
    expires_at: datetime
    is_current: bool = False


class AuthProvidersResponse(BaseModel):
    """Available authentication provider configuration status."""

    google_enabled: bool


class GoogleLinkResponse(BaseModel):
    """Authorization URL for linking a Google account."""

    authorization_url: str


class MessageResponse(BaseModel):
    """Standard status message response."""

    detail: str
