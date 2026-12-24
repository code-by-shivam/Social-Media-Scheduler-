from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.modules.organizations.models import MemberClassification, MembershipRole, MembershipStatus


class PermissionResponse(BaseModel):
    """Single permission definition from the catalog."""

    id: uuid.UUID
    permission_key: str
    display_name: str
    description: str
    category: str
    applicable_roles: list[str]
    is_active: bool
    is_delegable: bool
    is_owner_only: bool
    is_future: bool


class PermissionCatalogResponse(BaseModel):
    """Full permission catalog grouped or listed with categories."""

    permissions: list[PermissionResponse]
    categories: list[str]


class PermissionTemplateResponse(BaseModel):
    """Reusable default permission template."""

    id: uuid.UUID
    name: str
    slug: str
    applicable_role: MembershipRole
    applicable_member_type: MemberClassification | None = None
    description: str
    is_system: bool
    permission_keys: list[str]


class EffectivePermissionsResponse(BaseModel):
    """Effective permissions for the current user in an organization."""

    organization_id: uuid.UUID
    membership_id: uuid.UUID
    role: MembershipRole
    member_type: MemberClassification | None = None
    is_owner: bool
    permissions: list[str]


class MemberPermissionsResponse(BaseModel):
    """Detailed permissions view for a specific organization membership."""

    organization_id: uuid.UUID
    membership_id: uuid.UUID
    user_id: uuid.UUID
    full_name: str
    email: str
    avatar_url: str | None = None
    role: MembershipRole
    member_type: MemberClassification | None = None
    status: MembershipStatus
    is_owner: bool
    permissions: list[str]
    editable: bool
    delegable_permissions: list[str]


class MemberPermissionsUpdateRequest(BaseModel):
    """Payload for replacing a member's or admin's explicit permission set."""

    model_config = ConfigDict(extra="forbid")

    permission_keys: list[str] = Field(default_factory=list)
    template_id: uuid.UUID | None = None
    reason: str | None = Field(default=None, max_length=500)
