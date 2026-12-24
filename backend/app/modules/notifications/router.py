from datetime import datetime
from typing import Literal
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.notifications.models import NotificationCategory
from app.modules.notifications.schemas import (
    BulkReadStatusRequest,
    BulkReadStatusResponse,
    MarkAllReadResponse,
    NotificationListResponse,
    NotificationPreferencesResponse,
    NotificationPreferencesUpdateRequest,
    NotificationResponse,
    ReminderPreferencesResponse,
    ReminderPreferencesUpdateRequest,
    UnreadCountResponse,
)
from app.modules.notifications.service import (
    bulk_update_read_state,
    get_notification_by_id,
    get_notification_preferences,
    get_reminder_preferences,
    get_unread_count,
    list_notifications,
    mark_all_as_read,
    mark_notification_read_state,
    update_notification_preferences,
    update_reminder_preferences,
)
from app.modules.organizations.models import Membership, MembershipStatus
from app.modules.users.models import User

notifications_router = APIRouter(prefix="/notifications", tags=["Notifications"])


async def _verify_optional_membership(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    organization_id: uuid.UUID | None,
) -> Membership | None:
    if organization_id is None:
        return None
    membership = (
        await db.execute(
            select(Membership).where(
                Membership.organization_id == organization_id,
                Membership.user_id == user_id,
                Membership.status == MembershipStatus.ACTIVE,
            )
        )
    ).scalar_one_or_none()
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have active membership in this organization.",
        )
    return membership


@notifications_router.get("", response_model=NotificationListResponse)
async def list_notifications_endpoint(
    organization_id: uuid.UUID | None = Query(default=None),
    status_filter: Literal["all", "unread", "read"] = Query(default="all", alias="status"),
    category: NotificationCategory | None = Query(default=None),
    search: str | None = Query(default=None, max_length=120),
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _verify_optional_membership(
        db, user_id=current_user.id, organization_id=organization_id
    )
    items, total, unread_count = await list_notifications(
        db,
        user_id=current_user.id,
        organization_id=organization_id,
        status_filter=status_filter,
        category=category,
        search=search,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
        offset=offset,
    )
    return NotificationListResponse(
        items=[NotificationResponse.model_validate(item) for item in items],
        total=total,
        unread_count=unread_count,
        limit=limit,
        offset=offset,
        has_more=(offset + len(items)) < total,
    )


@notifications_router.get("/unread-count", response_model=UnreadCountResponse)
async def get_unread_count_endpoint(
    organization_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _verify_optional_membership(
        db, user_id=current_user.id, organization_id=organization_id
    )
    count = await get_unread_count(
        db,
        user_id=current_user.id,
        organization_id=organization_id,
        use_cache=True,
    )
    return UnreadCountResponse(organization_id=organization_id, unread_count=count)


@notifications_router.post("/mark-all-read", response_model=MarkAllReadResponse)
async def mark_all_read_endpoint(
    organization_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _verify_optional_membership(
        db, user_id=current_user.id, organization_id=organization_id
    )
    updated_count, unread_count = await mark_all_as_read(
        db,
        user_id=current_user.id,
        organization_id=organization_id,
    )
    return MarkAllReadResponse(updated_count=updated_count, unread_count=unread_count)


@notifications_router.post("/bulk-read", response_model=BulkReadStatusResponse)
async def bulk_read_endpoint(
    payload: BulkReadStatusRequest,
    organization_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _verify_optional_membership(
        db, user_id=current_user.id, organization_id=organization_id
    )
    updated_count, unread_count = await bulk_update_read_state(
        db,
        user_id=current_user.id,
        organization_id=organization_id,
        notification_ids=payload.notification_ids,
        is_read=payload.is_read,
    )
    return BulkReadStatusResponse(updated_count=updated_count, unread_count=unread_count)


@notifications_router.get("/preferences", response_model=NotificationPreferencesResponse)
async def get_preferences_endpoint(
    organization_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _verify_optional_membership(
        db, user_id=current_user.id, organization_id=organization_id
    )
    return await get_notification_preferences(
        db,
        user_id=current_user.id,
        organization_id=organization_id,
    )


@notifications_router.put("/preferences", response_model=NotificationPreferencesResponse)
async def update_preferences_endpoint(
    payload: NotificationPreferencesUpdateRequest,
    organization_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    effective_org_id = organization_id or payload.organization_id
    membership = await _verify_optional_membership(
        db, user_id=current_user.id, organization_id=effective_org_id
    )
    return await update_notification_preferences(
        db,
        user_id=current_user.id,
        organization_id=effective_org_id,
        payload=payload,
        membership=membership,
    )


@notifications_router.get("/reminders/preferences", response_model=ReminderPreferencesResponse)
async def get_reminder_preferences_endpoint(
    organization_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _verify_optional_membership(
        db, user_id=current_user.id, organization_id=organization_id
    )
    return await get_reminder_preferences(
        db,
        user_id=current_user.id,
        organization_id=organization_id,
    )


@notifications_router.put("/reminders/preferences", response_model=ReminderPreferencesResponse)
async def update_reminder_preferences_endpoint(
    payload: ReminderPreferencesUpdateRequest,
    organization_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    effective_org_id = organization_id or payload.organization_id
    membership = await _verify_optional_membership(
        db, user_id=current_user.id, organization_id=effective_org_id
    )
    return await update_reminder_preferences(
        db,
        user_id=current_user.id,
        organization_id=effective_org_id,
        payload=payload,
        membership=membership,
    )


@notifications_router.get("/{notification_id}", response_model=NotificationResponse)
async def get_notification_detail_endpoint(
    notification_id: uuid.UUID,
    organization_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _verify_optional_membership(
        db, user_id=current_user.id, organization_id=organization_id
    )
    notif = await get_notification_by_id(
        db,
        user_id=current_user.id,
        organization_id=organization_id,
        notification_id=notification_id,
    )
    return NotificationResponse.model_validate(notif)


@notifications_router.post("/{notification_id}/read", response_model=NotificationResponse)
async def mark_notification_read_endpoint(
    notification_id: uuid.UUID,
    organization_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _verify_optional_membership(
        db, user_id=current_user.id, organization_id=organization_id
    )
    notif, _ = await mark_notification_read_state(
        db,
        user_id=current_user.id,
        organization_id=organization_id,
        notification_id=notification_id,
        is_read=True,
    )
    return NotificationResponse.model_validate(notif)


@notifications_router.post("/{notification_id}/unread", response_model=NotificationResponse)
async def mark_notification_unread_endpoint(
    notification_id: uuid.UUID,
    organization_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _verify_optional_membership(
        db, user_id=current_user.id, organization_id=organization_id
    )
    notif, _ = await mark_notification_read_state(
        db,
        user_id=current_user.id,
        organization_id=organization_id,
        notification_id=notification_id,
        is_read=False,
    )
    return NotificationResponse.model_validate(notif)
