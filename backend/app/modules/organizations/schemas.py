from datetime import datetime
import uuid
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.core.security import validate_password_strength
from app.modules.organizations.models import (
    MemberClassification,
    MembershipRole,
    MembershipStatus,
    OrganizationStatus,
    OrganizationType,
)


def _validate_timezone_value(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Timezone is required.")
    try:
        ZoneInfo(cleaned)
    except ZoneInfoNotFoundError as exc:
        raise ValueError(f"Invalid timezone: {cleaned}") from exc
    return cleaned


class OrganizationCreateRequest(BaseModel):
    """Payload for creating a new organization/workspace."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=120)
    organization_type: OrganizationType
    industry: str | None = Field(default=None, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    website_url: str | None = Field(default=None, max_length=512)
    timezone: str = Field(min_length=1, max_length=64)

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Organization name must be at least 2 characters long.")
        return cleaned

    @field_validator("industry", "description", "website_url")
    @classmethod
    def clean_optional_text(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip()
        return cleaned or None

    @field_validator("timezone")
    @classmethod
    def validate_tz(cls, v: str) -> str:
        return _validate_timezone_value(v)


class OrganizationUpdateRequest(BaseModel):
    """Payload for updating organization settings (Owner only)."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=2, max_length=120)
    organization_type: OrganizationType | None = None
    industry: str | None = Field(default=None, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    logo_url: str | None = Field(default=None, max_length=512)
    website_url: str | None = Field(default=None, max_length=512)
    timezone: str | None = Field(default=None, min_length=1, max_length=64)
    status: OrganizationStatus | None = None

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Organization name must be at least 2 characters long.")
        return cleaned

    @field_validator("industry", "description", "logo_url", "website_url")
    @classmethod
    def clean_optional_text(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip()
        return cleaned or None

    @field_validator("timezone")
    @classmethod
    def validate_tz(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return _validate_timezone_value(v)


class OrganizationResponse(BaseModel):
    """Organization details with the caller's membership context."""

    id: uuid.UUID
    name: str
    slug: str
    organization_type: OrganizationType
    industry: str | None = None
    description: str | None = None
    logo_url: str | None = None
    website_url: str | None = None
    timezone: str
    status: OrganizationStatus
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime
    current_role: MembershipRole | None = None
    current_member_type: MemberClassification | None = None


class MembershipResponse(BaseModel):
    """Organization membership summary."""

    id: uuid.UUID
    organization_id: uuid.UUID
    user_id: uuid.UUID
    full_name: str
    email: str
    avatar_url: str | None = None
    role: MembershipRole
    member_type: MemberClassification | None = None
    status: MembershipStatus
    invited_by: uuid.UUID | None = None
    joined_at: datetime
    created_at: datetime
    updated_at: datetime
    permission_count: int = 0


class MembershipSummaryStats(BaseModel):
    """Real backend summary counts for the Team Members page."""

    total_members: int
    administrators: int
    active_members: int
    suspended_members: int


class PaginatedMembersResponse(BaseModel):
    """Paginated organization members response with summary statistics."""

    items: list[MembershipResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    summary: MembershipSummaryStats


class MembershipUpdateRequest(BaseModel):
    """Payload for updating a member's classification."""

    model_config = ConfigDict(extra="forbid")

    member_type: MemberClassification | None = None


class MembershipStatusUpdateRequest(BaseModel):
    """Payload for suspending or reactivating a membership."""

    model_config = ConfigDict(extra="forbid")

    status: MembershipStatus

    @field_validator("status")
    @classmethod
    def validate_allowed_status(cls, v: MembershipStatus) -> MembershipStatus:
        if v not in (MembershipStatus.ACTIVE, MembershipStatus.SUSPENDED):
            raise ValueError("Status must be ACTIVE or SUSPENDED.")
        return v


class MemberProvisionRequest(BaseModel):
    """Payload for directly provisioning a new or existing user into an organization."""

    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str | None = Field(default=None, min_length=8, max_length=128)
    confirm_password: str | None = Field(default=None, min_length=8, max_length=128)
    role: MembershipRole
    member_type: MemberClassification | None = None
    template_id: uuid.UUID | None = None
    permission_keys: list[str] | None = None

    @field_validator("role")
    @classmethod
    def validate_provisionable_role(cls, v: MembershipRole) -> MembershipRole:
        if v not in (MembershipRole.ADMIN, MembershipRole.MEMBER):
            raise ValueError("Provisioned role must be ADMIN or MEMBER.")
        return v

    @model_validator(mode="after")
    def validate_fields(self) -> "MemberProvisionRequest":
        self.full_name = self.full_name.strip()
        if len(self.full_name) < 2:
            raise ValueError("Full name must be at least 2 characters long.")
        if self.password is not None or self.confirm_password is not None:
            if self.password != self.confirm_password:
                raise ValueError("Passwords do not match.")
            if self.password is not None:
                validate_password_strength(self.password)
        return self
