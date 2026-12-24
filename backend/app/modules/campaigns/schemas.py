from datetime import date, datetime
from typing import Any
import uuid

from pydantic import BaseModel, Field, model_validator

from app.modules.campaigns.models import CampaignObjective, CampaignStatus
from app.modules.organizations.models import MemberClassification, MembershipRole
from app.modules.posts.models import ApprovalStatus, PostStatus
from app.modules.social_accounts.models import SocialAccountStatus, SocialPlatform


class CampaignMemberItem(BaseModel):
    id: uuid.UUID
    membership_id: uuid.UUID
    user_id: uuid.UUID
    full_name: str
    email: str
    role: MembershipRole
    member_type: MemberClassification | None = None
    permissions: list[str] = Field(default_factory=list)
    assigned_at: datetime


class CampaignAccountItem(BaseModel):
    id: uuid.UUID
    social_account_id: uuid.UUID
    platform: SocialPlatform
    account_name: str
    username: str | None = None
    profile_image_url: str | None = None
    status: SocialAccountStatus


class CampaignPostStats(BaseModel):
    total_posts: int = 0
    draft_posts: int = 0
    scheduled_posts: int = 0
    published_posts: int = 0
    failed_posts: int = 0
    completion_percent: int = 0


class CampaignResponse(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    name: str
    description: str | None
    objective: CampaignObjective
    custom_objective: str | None
    cover_media_asset_id: uuid.UUID | None
    cover_image_url: str | None = None
    start_date: date | None
    end_date: date | None
    timezone: str
    status: CampaignStatus
    version: int
    created_by: uuid.UUID | None
    updated_by: uuid.UUID | None
    created_at: datetime
    updated_at: datetime
    paused_at: datetime | None
    completed_at: datetime | None
    archived_at: datetime | None
    members: list[CampaignMemberItem] = Field(default_factory=list)
    social_accounts: list[CampaignAccountItem] = Field(default_factory=list)
    stats: CampaignPostStats = Field(default_factory=CampaignPostStats)


class CampaignListSummary(BaseModel):
    total: int = 0
    active: int = 0
    planned: int = 0
    completed: int = 0


class CampaignListResponse(BaseModel):
    items: list[CampaignResponse]
    total: int
    page: int
    page_size: int
    summary: CampaignListSummary


class CampaignCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    objective: CampaignObjective = CampaignObjective.BRAND_AWARENESS
    custom_objective: str | None = Field(default=None, max_length=200)
    cover_media_asset_id: uuid.UUID | None = None
    start_date: date | None = None
    end_date: date | None = None
    save_as_draft: bool = False
    social_account_ids: list[uuid.UUID] = Field(default_factory=list)
    member_membership_ids: list[uuid.UUID] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_campaign_fields(self) -> "CampaignCreateRequest":
        if self.objective == CampaignObjective.CUSTOM and not (
            self.custom_objective and self.custom_objective.strip()
        ):
            raise ValueError("Custom objective is required when objective is CUSTOM.")
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("End date cannot be earlier than start date.")
        if not self.save_as_draft and (self.start_date is None or self.end_date is None):
            raise ValueError("Start date and end date are required to activate or plan a campaign.")
        return self


class CampaignUpdateRequest(CampaignCreateRequest):
    expected_version: int | None = None


class CampaignMemberAssignRequest(BaseModel):
    membership_ids: list[uuid.UUID] = Field(min_length=1)


class CampaignAccountsUpdateRequest(BaseModel):
    social_account_ids: list[uuid.UUID]


class CampaignPostsAssociateRequest(BaseModel):
    post_ids: list[uuid.UUID] = Field(min_length=1)


class CampaignPendingImpactResponse(BaseModel):
    campaign_id: uuid.UUID
    held_or_pending_jobs: int = 0
    in_flight_jobs: int = 0
    published_jobs: int = 0
    upcoming_held_jobs: int = 0
    missed_held_jobs: int = 0
    active_recurrences: int = 0


class CampaignResumeRequest(BaseModel):
    missed_policy: str = Field(
        default="return_to_draft", pattern="^(return_to_draft|keep_missed)$"
    )


class CampaignPostItem(BaseModel):
    id: uuid.UUID
    title: str | None
    caption_preview: str
    status: PostStatus
    approval_status: ApprovalStatus
    author_id: uuid.UUID | None
    author_name: str | None
    platforms: list[SocialPlatform] = Field(default_factory=list)
    scheduled_for: datetime | None = None
    updated_at: datetime


class CampaignPostsListResponse(BaseModel):
    items: list[CampaignPostItem]
    total: int
    page: int
    page_size: int


class CampaignActivityItem(BaseModel):
    id: uuid.UUID
    action: str
    actor_name: str | None
    resource_type: str
    resource_id: str | None
    outcome: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
