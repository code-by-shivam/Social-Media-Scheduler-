from datetime import UTC, datetime
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.infrastructure.cloudinary_service import CloudinaryMediaService
from app.modules.audit.service import OrganizationAuditEventType, log_organization_event
from app.modules.notifications.models import (
    NotificationCategory,
    NotificationSeverity,
    NotificationType,
)
from app.modules.notifications.recipients import resolve_approval_reviewers
from app.modules.notifications.triggers import notify_safely
from app.modules.auth.dependencies import get_current_user
from app.modules.organizations.dependencies import OrgContext, get_active_membership
from app.modules.organizations.models import MembershipRole
from app.modules.permissions.dependencies import require_organization_permission
from app.modules.permissions.service import get_effective_permissions
from app.modules.posts.models import ApprovalStatus, MediaAsset, Post, PostStatus
from app.modules.posts.schemas import (
    ApprovalPolicyResponse,
    ApprovalPolicyUpdateRequest,
    MediaAssetResponse,
    PostCreateRequest,
    PostRejectRequest,
    PostResponse,
    PostUpdateRequest,
)
from app.modules.posts.service import (
    build_post_response,
    create_post,
    get_or_create_approval_policy,
    update_post,
)
from app.modules.users.models import User

posts_router = APIRouter(prefix="/organizations/{organization_id}", tags=["Posts & Media"])


@posts_router.get("/media", response_model=list[MediaAssetResponse])
async def list_media_assets(
    organization_id: uuid.UUID,
    membership_ctx: OrgContext = Depends(require_organization_permission("media.view")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(
            select(MediaAsset)
            .where(MediaAsset.organization_id == organization_id)
            .order_by(MediaAsset.created_at.desc())
            .limit(100)
        )
    ).scalars().all()
    return [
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
        for m in rows
    ]


@posts_router.post("/media", response_model=MediaAssetResponse, status_code=status.HTTP_201_CREATED)
async def upload_media_asset(
    organization_id: uuid.UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    membership_ctx: OrgContext = Depends(require_organization_permission("media.upload")),
    db: AsyncSession = Depends(get_db),
):
    service = CloudinaryMediaService()
    uploaded = await service.upload_media(organization_id=organization_id, file=file)
    asset = MediaAsset(
        organization_id=organization_id,
        uploaded_by=current_user.id,
        cloudinary_public_id=uploaded.public_id,
        secure_url=uploaded.secure_url,
        resource_type=uploaded.resource_type,
        mime_type=uploaded.mime_type,
        bytes_size=uploaded.bytes_size,
        width=uploaded.width,
        height=uploaded.height,
        original_filename=uploaded.original_filename,
    )
    db.add(asset)
    await db.commit()
    await db.refresh(asset)
    return MediaAssetResponse(
        id=asset.id,
        organization_id=asset.organization_id,
        cloudinary_public_id=asset.cloudinary_public_id,
        secure_url=asset.secure_url,
        resource_type=asset.resource_type,
        mime_type=asset.mime_type,
        bytes_size=asset.bytes_size,
        width=asset.width,
        height=asset.height,
        original_filename=asset.original_filename,
        created_at=asset.created_at,
    )


@posts_router.get("/posts", response_model=list[PostResponse])
async def list_posts(
    organization_id: uuid.UUID,
    membership_ctx: OrgContext = Depends(require_organization_permission("posts.view")),
    db: AsyncSession = Depends(get_db),
):
    posts = (
        await db.execute(
            select(Post)
            .where(Post.organization_id == organization_id)
            .order_by(Post.created_at.desc())
            .limit(100)
        )
    ).scalars().all()
    return [await build_post_response(db, p) for p in posts]


@posts_router.post("/posts", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
async def create_post_endpoint(
    organization_id: uuid.UUID,
    payload: PostCreateRequest,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("posts.create")),
    db: AsyncSession = Depends(get_db),
):
    perms = await get_effective_permissions(db, ctx.membership)
    return await create_post(
        db,
        organization_id=organization_id,
        actor_user_id=current_user.id,
        membership=ctx.membership,
        effective_permissions=perms,
        payload=payload,
    )


@posts_router.get("/posts/{post_id}", response_model=PostResponse)
async def get_post_endpoint(
    organization_id: uuid.UUID,
    post_id: uuid.UUID,
    membership_ctx: OrgContext = Depends(require_organization_permission("posts.view")),
    db: AsyncSession = Depends(get_db),
):
    post = (
        await db.execute(
            select(Post).where(Post.id == post_id, Post.organization_id == organization_id)
        )
    ).scalar_one_or_none()
    if post is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found.")
    return await build_post_response(db, post)


@posts_router.put("/posts/{post_id}", response_model=PostResponse)
async def update_post_endpoint(
    organization_id: uuid.UUID,
    post_id: uuid.UUID,
    payload: PostUpdateRequest,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("posts.edit")),
    db: AsyncSession = Depends(get_db),
):
    perms = await get_effective_permissions(db, ctx.membership)
    return await update_post(
        db,
        organization_id=organization_id,
        post_id=post_id,
        actor_user_id=current_user.id,
        membership=ctx.membership,
        effective_permissions=perms,
        payload=payload,
    )


@posts_router.post("/posts/{post_id}/submit-approval", response_model=PostResponse)
async def submit_post_for_approval(
    organization_id: uuid.UUID,
    post_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("posts.submit_for_approval")),
    db: AsyncSession = Depends(get_db),
):
    post = (
        await db.execute(
            select(Post).where(Post.id == post_id, Post.organization_id == organization_id)
        )
    ).scalar_one_or_none()
    if post is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found.")
    post.status = PostStatus.PENDING_APPROVAL
    post.approval_status = ApprovalStatus.PENDING
    post.rejection_reason = None
    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=current_user.id,
        action=OrganizationAuditEventType.POST_SUBMITTED_FOR_APPROVAL,
        resource_type="post",
        resource_id=str(post.id),
    )
    reviewers = await resolve_approval_reviewers(
        db, organization_id, exclude_user_id=current_user.id
    )
    await notify_safely(
        db,
        organization_id=organization_id,
        recipient_user_ids=reviewers,
        actor_user_id=current_user.id,
        event_id=f"post:approval_requested:{post.id}:{post.updated_at.isoformat() if post.updated_at else uuid.uuid4()}",
        notification_type=NotificationType.APPROVAL_REQUESTED,
        category=NotificationCategory.APPROVAL,
        severity=NotificationSeverity.ACTION_REQUIRED,
        title="Approval requested",
        message=f"Post '{post.title or 'Untitled'}' was submitted for approval.",
        resource_type="post",
        resource_id=str(post.id),
        action_type="REVIEW_POST",
        commit_and_broadcast=True,
    )
    await db.commit()
    await db.refresh(post)
    return await build_post_response(db, post)


@posts_router.post("/posts/{post_id}/approve", response_model=PostResponse)
async def approve_post(
    organization_id: uuid.UUID,
    post_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("posts.approve")),
    db: AsyncSession = Depends(get_db),
):
    post = (
        await db.execute(
            select(Post).where(Post.id == post_id, Post.organization_id == organization_id)
        )
    ).scalar_one_or_none()
    if post is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found.")
    post.approval_status = ApprovalStatus.APPROVED
    post.approved_by = current_user.id
    post.approved_at = datetime.now(UTC)
    post.rejection_reason = None
    if post.status == PostStatus.PENDING_APPROVAL:
        post.status = PostStatus.APPROVED
    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=current_user.id,
        action=OrganizationAuditEventType.POST_APPROVED,
        resource_type="post",
        resource_id=str(post.id),
    )
    if post.created_by:
        await notify_safely(
            db,
            organization_id=organization_id,
            recipient_user_ids=[post.created_by],
            actor_user_id=current_user.id,
            event_id=f"post:approved:{post.id}:{post.approved_at.isoformat() if post.approved_at else uuid.uuid4()}",
            notification_type=NotificationType.POST_APPROVED,
            category=NotificationCategory.APPROVAL,
            severity=NotificationSeverity.SUCCESS,
            title="Post approved",
            message=f"Your post '{post.title or 'Untitled'}' has been approved.",
            resource_type="post",
            resource_id=str(post.id),
            action_type="VIEW_POST_DETAILS",
            commit_and_broadcast=True,
        )
    await db.commit()
    await db.refresh(post)
    return await build_post_response(db, post)


@posts_router.post("/posts/{post_id}/reject", response_model=PostResponse)
async def reject_post(
    organization_id: uuid.UUID,
    post_id: uuid.UUID,
    payload: PostRejectRequest,
    current_user: User = Depends(get_current_user),
    ctx: OrgContext = Depends(require_organization_permission("posts.reject")),
    db: AsyncSession = Depends(get_db),
):
    post = (
        await db.execute(
            select(Post).where(Post.id == post_id, Post.organization_id == organization_id)
        )
    ).scalar_one_or_none()
    if post is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found.")
    post.approval_status = ApprovalStatus.REJECTED
    post.status = PostStatus.REJECTED
    post.rejection_reason = payload.reason
    await log_organization_event(
        db,
        organization_id=organization_id,
        actor_user_id=current_user.id,
        action=OrganizationAuditEventType.POST_REJECTED,
        resource_type="post",
        resource_id=str(post.id),
        metadata={"reason": payload.reason},
    )
    if post.created_by:
        await notify_safely(
            db,
            organization_id=organization_id,
            recipient_user_ids=[post.created_by],
            actor_user_id=current_user.id,
            event_id=f"post:rejected:{post.id}:{uuid.uuid4()}",
            notification_type=NotificationType.POST_REJECTED,
            category=NotificationCategory.APPROVAL,
            severity=NotificationSeverity.WARNING,
            title="Post rejected",
            message=f"Your post '{post.title or 'Untitled'}' was rejected: {payload.reason}",
            resource_type="post",
            resource_id=str(post.id),
            action_type="VIEW_POST_DETAILS",
            metadata={"reason": payload.reason},
            commit_and_broadcast=True,
        )
    await db.commit()
    await db.refresh(post)
    return await build_post_response(db, post)


@posts_router.get("/approval-policy", response_model=ApprovalPolicyResponse)
async def get_approval_policy_endpoint(
    organization_id: uuid.UUID,
    ctx: OrgContext = Depends(get_active_membership),
    db: AsyncSession = Depends(get_db),
):
    policy = await get_or_create_approval_policy(db, organization_id)
    await db.commit()
    return ApprovalPolicyResponse(
        organization_id=policy.organization_id,
        require_approval_for_members=policy.require_approval_for_members,
        require_approval_for_admins=policy.require_approval_for_admins,
    )


@posts_router.put("/approval-policy", response_model=ApprovalPolicyResponse)
async def update_approval_policy_endpoint(
    organization_id: uuid.UUID,
    payload: ApprovalPolicyUpdateRequest,
    ctx: OrgContext = Depends(get_active_membership),
    db: AsyncSession = Depends(get_db),
):
    if ctx.membership.role != MembershipRole.OWNER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the organization Owner can modify the approval policy.",
        )
    policy = await get_or_create_approval_policy(db, organization_id)
    policy.require_approval_for_members = payload.require_approval_for_members
    policy.require_approval_for_admins = payload.require_approval_for_admins
    await db.commit()
    return ApprovalPolicyResponse(
        organization_id=policy.organization_id,
        require_approval_for_members=policy.require_approval_for_members,
        require_approval_for_admins=policy.require_approval_for_admins,
    )
