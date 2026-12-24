from datetime import datetime
from typing import Any
import uuid

from pydantic import BaseModel, Field

from app.modules.posts.models import ApprovalStatus, MediaResourceType, PostStatus
from app.modules.social_accounts.models import SocialPlatform


class MediaAssetResponse(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    cloudinary_public_id: str
    secure_url: str
    resource_type: MediaResourceType
    mime_type: str
    bytes_size: int
    width: int | None
    height: int | None
    original_filename: str
    created_at: datetime


class PostTargetInput(BaseModel):
    social_account_id: uuid.UUID
    custom_content: str | None = None
    target_metadata: dict[str, Any] = Field(default_factory=dict)


class PostTargetResponse(BaseModel):
    id: uuid.UUID
    social_account_id: uuid.UUID
    platform: SocialPlatform | None = None
    account_name: str | None = None
    custom_content: str | None
    target_metadata: dict[str, Any]


class ContentRevisionResponse(BaseModel):
    id: uuid.UUID
    revision_number: int
    base_content: str
    link_url: str | None
    media_asset_ids: list[str]
    platform_overrides: dict[str, Any]
    account_overrides: dict[str, Any]
    created_at: datetime


class PostCreateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=200)
    base_content: str = Field(default="", max_length=65000)
    link_url: str | None = Field(default=None, max_length=2048)
    campaign_id: uuid.UUID | None = None
    media_asset_ids: list[uuid.UUID] = Field(default_factory=list)
    platform_overrides: dict[str, Any] = Field(default_factory=dict)
    account_overrides: dict[str, Any] = Field(default_factory=dict)
    targets: list[PostTargetInput] = Field(default_factory=list)


class PostUpdateRequest(PostCreateRequest):
    pass


class PostRejectRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=1000)


class ApprovalPolicyUpdateRequest(BaseModel):
    require_approval_for_members: bool
    require_approval_for_admins: bool


class ApprovalPolicyResponse(BaseModel):
    organization_id: uuid.UUID
    require_approval_for_members: bool
    require_approval_for_admins: bool


class PostResponse(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    created_by: uuid.UUID | None
    title: str | None
    base_content: str
    link_url: str | None
    campaign_id: uuid.UUID | None = None
    status: PostStatus
    approval_status: ApprovalStatus
    approved_by: uuid.UUID | None
    approved_at: datetime | None
    rejection_reason: str | None
    current_revision_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime
    targets: list[PostTargetResponse] = Field(default_factory=list)
    current_revision: ContentRevisionResponse | None = None
    media_assets: list[MediaAssetResponse] = Field(default_factory=list)
