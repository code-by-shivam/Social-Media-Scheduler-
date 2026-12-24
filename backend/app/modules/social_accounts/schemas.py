from datetime import datetime
from typing import Any
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.modules.social_accounts.models import (
    ConnectionAttemptStatus,
    SocialAccountStatus,
    SocialPlatform,
)


class PlatformStatusItem(BaseModel):
    """Availability and configuration status for a supported social platform."""

    platform: SocialPlatform
    display_name: str
    toolkit_slug: str
    account_target_label: str
    requires_custom_credentials: bool
    configured: bool
    configuration_reason: str | None = None
    description: str = ""
    connected_count: int = 0


class PlatformListResponse(BaseModel):
    """List of all five supported social platforms and their configuration state."""

    items: list[PlatformStatusItem]


class SocialAccountSummaryResponse(BaseModel):
    """KPI summary counts scoped to the caller's authorized social accounts."""

    total_accounts: int = 0
    connected_accounts: int = 0
    needs_attention: int = 0
    disconnected_accounts: int = 0
    platforms_count: int = 0


class AssignedMemberPreview(BaseModel):
    """Minimal member info for an assigned social account."""

    membership_id: uuid.UUID
    user_id: uuid.UUID
    full_name: str
    email: str
    role: str
    member_type: str | None = None
    assigned_at: datetime


class AccountActivityItem(BaseModel):
    """Sanitized audit event item for a social account."""

    id: uuid.UUID
    action: str
    outcome: str
    actor_name: str | None = None
    actor_role: str | None = None
    created_at: datetime
    metadata: dict[str, Any] = Field(default_factory=dict)


class SocialAccountResponse(BaseModel):
    """Serialized social account or publishing target."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    platform: SocialPlatform
    provider: str
    account_name: str
    username: str | None = None
    profile_image_url: str | None = None
    account_type: str
    status: SocialAccountStatus
    connected_by: uuid.UUID | None = None
    connected_by_name: str | None = None
    capabilities: dict[str, Any] = Field(default_factory=dict)
    connected_at: datetime
    last_synced_at: datetime | None = None
    disconnected_at: datetime | None = None
    assigned_member_count: int = 0
    allowed_actions: list[str] = Field(default_factory=list)


class SocialAccountDetailResponse(SocialAccountResponse):
    """Detailed social account view including capabilities, members, and activity."""

    platform_account_id: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    assigned_members: list[AssignedMemberPreview] = Field(default_factory=list)
    recent_activity: list[AccountActivityItem] = Field(default_factory=list)


class SocialAccountListResponse(BaseModel):
    """Paginated list of social accounts."""

    items: list[SocialAccountResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    summary: SocialAccountSummaryResponse


class ConnectAccountRequest(BaseModel):
    """Request payload to initiate an OAuth connection attempt."""

    platform: SocialPlatform


class ConnectAccountResponse(BaseModel):
    """Response containing the short-lived attempt ID and provider redirect URL."""

    attempt_id: uuid.UUID
    platform: SocialPlatform
    redirect_url: str
    expires_at: datetime
    status: ConnectionAttemptStatus


class ConnectionAttemptResponse(BaseModel):
    """Status of an OAuth connection or reconnection attempt."""

    id: uuid.UUID
    organization_id: uuid.UUID
    platform: SocialPlatform
    status: ConnectionAttemptStatus
    sanitized_error_code: str | None = None
    reconnect_account_id: uuid.UUID | None = None
    created_at: datetime
    expires_at: datetime
    completed_at: datetime | None = None
    connected_accounts: list[SocialAccountResponse] = Field(default_factory=list)


class EligibleMemberTarget(BaseModel):
    """Member entry shown in the Manage Account Access drawer."""

    membership_id: uuid.UUID
    user_id: uuid.UUID
    full_name: str
    email: str
    role: str
    member_type: str | None = None
    assigned: bool
    is_inherent: bool = False
    can_modify: bool = True


class AccountAssignmentsResponse(BaseModel):
    """Current assignments and eligible targets for a social account."""

    account: SocialAccountResponse
    members: list[EligibleMemberTarget]


class AccountAssignmentsUpdateRequest(BaseModel):
    """Bulk update of member assignments for a social account."""

    membership_ids: list[uuid.UUID] = Field(default_factory=list)


class MemberSocialAccountItem(BaseModel):
    """Social account entry shown in the Assign Accounts to Member drawer."""

    account: SocialAccountResponse
    assigned: bool
    is_inherent: bool = False
    can_modify: bool = True


class MemberSocialAccountsResponse(BaseModel):
    """Current social account assignments for a specific organization member."""

    membership_id: uuid.UUID
    user_id: uuid.UUID
    full_name: str
    email: str
    role: str
    member_type: str | None = None
    accounts: list[MemberSocialAccountItem]


class MemberSocialAccountsUpdateRequest(BaseModel):
    """Bulk update of social account assignments for a member."""

    social_account_ids: list[uuid.UUID] = Field(default_factory=list)
