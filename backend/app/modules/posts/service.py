from datetime import UTC, datetime
import uuid

from fastapi import HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.service import OrganizationAuditEventType, log_organization_event
from app.modules.organizations.models import Membership, MembershipRole
from app.modules.posts.models import (
    ApprovalStatus,
    ContentRevision,
    MediaAsset,
    OrganizationApprovalPolicy,
    Post,
    PostStatus,
    PostTarget,
)
from app.modules.posts.schemas import (
    ApprovalPolicyResponse,
    ContentRevisionResponse,
    MediaAssetResponse,
    PostCreateRequest,
    PostResponse,
    PostTargetResponse,
    PostUpdateRequest,
)
from app.modules.social_accounts.models import SocialAccount


async def get_or_create_approval_policy(
    db: AsyncSession, organization_id: uuid.UUID
) -> OrganizationApprovalPolicy:
    policy = (
        await db.execute(
            select(OrganizationApprovalPolicy).where(
                OrganizationApprovalPolicy.organization_id == organization_id
            )
        )
    ).scalar_one_or_none()
    if policy is None:
        policy = OrganizationApprovalPolicy(
            organization_id=organization_id,
            require_approval_for_members=True,
            require_approval_for_admins=False,
        )
        db.add(policy)
        await db.flush()
    return policy


async def is_approval_required_for_actor(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    membership: Membership,
    effective_permissions: set[str],
) -> bool:
    """Determine if the actor requires explicit post approval under the organization policy."""
    if membership.role == MembershipRole.OWNER:
        return False
    policy = await get_or_create_approval_policy(db, organization_id)
    if membership.role == MembershipRole.ADMIN:
        return policy.require_approval_for_admins and ("posts.publish" not in effective_permissions)
    # Ordinary MEMBER: requires approval if policy requires it and member lacks direct publish
    if policy.require_approval_for_members and "posts.publish" not in effective_permissions:
        return True
    return False


async def build_post_response(db: AsyncSession, post: Post) -> PostResponse:
    targets = (
        await db.execute(select(PostTarget).where(PostTarget.post_id == post.id))
    ).scalars().all()
    acc_ids = [t.social_account_id for t in targets]
    accounts = (
        (
            await db.execute(
                select(SocialAccount).where(SocialAccount.id.in_(acc_ids))
            )
        )
        .scalars()
        .all()
        if acc_ids
        else []
    )
    acc_map = {a.id: a for a in accounts}

    rev = (
        await db.get(ContentRevision, post.current_revision_id)
        if post.current_revision_id
        else None
    )
    media_ids = [uuid.UUID(mid) for mid in (rev.media_asset_ids if rev else [])]
    media_rows = (
        (
            await db.execute(
                select(MediaAsset).where(
                    MediaAsset.id.in_(media_ids),
                    MediaAsset.organization_id == post.organization_id,
                )
            )
        )
        .scalars()
        .all()
        if media_ids
        else []
    )

    return PostResponse(
        id=post.id,
        organization_id=post.organization_id,
        created_by=post.created_by,
        title=post.title,
        base_content=post.base_content,
        link_url=post.link_url,
        campaign_id=post.campaign_id,
        status=post.status,
        approval_status=post.approval_status,
        approved_by=post.approved_by,
        approved_at=post.approved_at,
        rejection_reason=post.rejection_reason,
        current_revision_id=post.current_revision_id,
        created_at=post.created_at,
        updated_at=post.updated_at,
        targets=[
            PostTargetResponse(
                id=t.id,
                social_account_id=t.social_account_id,
                platform=acc_map[t.social_account_id].platform if t.social_account_id in acc_map else None,
                account_name=(
                    acc_map[t.social_account_id].account_name
                    if t.social_account_id in acc_map
                    else None
                ),
                custom_content=t.custom_content,
                target_metadata=t.target_metadata or {},
            )
            for t in targets
        ],
        current_revision=(
            ContentRevisionResponse(
                id=rev.id,
                revision_number=rev.revision_number,
                base_content=rev.base_content,
                link_url=rev.link_url,
                media_asset_ids=rev.media_asset_ids or [],
                platform_overrides=rev.platform_overrides or {},
                account_overrides=rev.account_overrides or {},
                created_at=rev.created_at,
            )
            if rev
            else None
        ),
        media_assets=[
            MediaAssetResponse(
                id=m.id,
                organization_id=m.organization_id,
                cloudinary_public_id=m.cloudinary_public_id,
                secure_url=m.secure_url,
                resource_type=m.resource_type,
                mime_type=m.mime_type,
                bytes_size=m.bytes_size,
                width=m.width,
                height=m.height,
                original_filename=m.original_filename,
                created_at=m.created_at,
            )
            for m in media_rows
        ],
    )


async def create_post(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    membership: Membership,
    effective_permissions: set[str],
    payload: PostCreateRequest,
) -> PostResponse:
    requires_approval = await is_approval_required_for_actor(
        db,
        organization_id=organization_id,
        membership=membership,
        effective_permissions=effective_permissions,
    )
    post = Post(
        organization_id=organization_id,
        created_by=actor_user_id,
        campaign_id=payload.campaign_id,
        title=payload.title,
        base_content=payload.base_content,
        link_url=payload.link_url,
        status=PostStatus.DRAFT,
        approval_status=(
            ApprovalStatus.PENDING if requires_approval else ApprovalStatus.NOT_REQUIRED
        ),
    )
    db.add(post)
    await db.flush()

    rev = ContentRevision(
        organization_id=organization_id,
        post_id=post.id,
        revision_number=1,
        base_content=payload.base_content,
        link_url=payload.link_url,
        media_asset_ids=[str(m) for m in payload.media_asset_ids],
        platform_overrides=payload.platform_overrides,
        account_overrides=payload.account_overrides,
        created_by=actor_user_id,
    )
    db.add(rev)
    await db.flush()
    post.current_revision_id = rev.id

    for t in payload.targets:
        db.add(
            PostTarget(
                organization_id=organization_id,
                post_id=post.id,
                social_account_id=t.social_account_id,
                custom_content=t.custom_content,
                target_metadata=t.target_metadata,
            )
        )

    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action=OrganizationAuditEventType.POST_CREATED,
        resource_type="post",
        resource_id=str(post.id),
        metadata={"revision_number": 1, "target_count": len(payload.targets)},
    )
    await db.commit()
    await db.refresh(post)
    return await build_post_response(db, post)


async def update_post(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    post_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    membership: Membership,
    effective_permissions: set[str],
    payload: PostUpdateRequest,
) -> PostResponse:
    post = (
        await db.execute(
            select(Post).where(Post.id == post_id, Post.organization_id == organization_id)
        )
    ).scalar_one_or_none()
    if post is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found.")

    latest_rev = (
        await db.execute(
            select(ContentRevision)
            .where(ContentRevision.post_id == post.id)
            .order_by(ContentRevision.revision_number.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    next_num = (latest_rev.revision_number + 1) if latest_rev else 1

    rev = ContentRevision(
        organization_id=organization_id,
        post_id=post.id,
        revision_number=next_num,
        base_content=payload.base_content,
        link_url=payload.link_url,
        media_asset_ids=[str(m) for m in payload.media_asset_ids],
        platform_overrides=payload.platform_overrides,
        account_overrides=payload.account_overrides,
        created_by=actor_user_id,
    )
    db.add(rev)
    await db.flush()

    post.title = payload.title
    post.base_content = payload.base_content
    post.link_url = payload.link_url
    post.current_revision_id = rev.id

    # Changing content or targets invalidates prior approval where approval is required
    requires_approval = await is_approval_required_for_actor(
        db,
        organization_id=organization_id,
        membership=membership,
        effective_permissions=effective_permissions,
    )
    if requires_approval:
        post.approval_status = ApprovalStatus.PENDING
        post.approved_by = None
        post.approved_at = None

    await db.execute(delete(PostTarget).where(PostTarget.post_id == post.id))
    for t in payload.targets:
        db.add(
            PostTarget(
                organization_id=organization_id,
                post_id=post.id,
                social_account_id=t.social_account_id,
                custom_content=t.custom_content,
                target_metadata=t.target_metadata,
            )
        )

    await db.commit()
    await db.refresh(post)
    return await build_post_response(db, post)
