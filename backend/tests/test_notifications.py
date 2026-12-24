from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
import uuid

from fastapi.testclient import TestClient
import pytest

from app.core.security import create_access_token
from app.db.session import get_db
from app.main import app
from app.modules.auth.dependencies import get_current_user
from app.modules.notifications.models import (
    Notification,
    NotificationCategory,
    NotificationPreference,
    NotificationReminderPreference,
    NotificationSeverity,
    NotificationType,
    default_notification_expiry,
)
from app.modules.notifications.schemas import (
    NotificationPreferencesUpdateRequest,
    NotificationPreferenceUpdateItem,
    ReminderPreferencesUpdateRequest,
)
from app.modules.notifications.service import (
    REQUIRED_CATEGORIES,
    _is_category_enabled_for_user,
    cleanup_expired_notifications,
    create_notifications,
    update_notification_preferences,
    update_reminder_preferences,
)
from app.modules.notifications.triggers import notify_safely


def _make_user(user_id=None, is_active=True):
    return SimpleNamespace(
        id=user_id or uuid.uuid4(),
        email="tester@example.com",
        full_name="Test User",
        is_active=is_active,
    )


def _make_notification(user_id, org_id=None, is_read=False, category=NotificationCategory.PUBLISHING):
    now = datetime.now(UTC)
    return Notification(
        id=uuid.uuid4(),
        organization_id=org_id,
        recipient_user_id=user_id,
        actor_user_id=None,
        event_id=f"evt-{uuid.uuid4().hex[:8]}",
        notification_type=NotificationType.POST_PUBLISHED,
        category=category,
        severity=NotificationSeverity.SUCCESS,
        title="Post published",
        message="Your post was published successfully.",
        resource_type="publishing_job",
        resource_id=str(uuid.uuid4()),
        action_type="VIEW_PUBLISHING_PROGRESS",
        event_metadata={},
        is_read=is_read,
        read_at=now if is_read else None,
        created_at=now,
        expires_at=now + timedelta(days=90),
    )


def test_default_notification_expiry_is_90_days():
    now = datetime.now(UTC)
    expiry = default_notification_expiry()
    delta_days = (expiry - now).total_seconds() / 86400
    assert 89.9 <= delta_days <= 90.1


def test_security_category_is_required():
    assert NotificationCategory.SECURITY in REQUIRED_CATEGORIES


@pytest.mark.asyncio
async def test_security_category_cannot_be_disabled():
    db = AsyncMock()
    enabled = await _is_category_enabled_for_user(
        db,
        user_id=uuid.uuid4(),
        organization_id=uuid.uuid4(),
        category=NotificationCategory.SECURITY,
    )
    assert enabled is True
    db.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_create_notifications_deduplicates_recipients_and_skips_disabled_categories():
    user_a = uuid.uuid4()
    user_b = uuid.uuid4()
    org_id = uuid.uuid4()

    db = AsyncMock()
    # 1st execute: active membership check returns [user_a, user_b]
    exec_members = MagicMock()
    exec_members.scalars.return_value.all.return_value = [user_a, user_b]

    # Insert returning notification id for user_a
    notif_id_a = uuid.uuid4()
    notif_obj_a = _make_notification(user_a, org_id=org_id)
    notif_obj_a.id = notif_id_a

    exec_insert_a = MagicMock()
    exec_insert_a.scalar_one_or_none.return_value = notif_id_a
    exec_select_a = MagicMock()
    exec_select_a.scalar_one.return_value = notif_obj_a

    db.execute = AsyncMock(side_effect=[exec_members, exec_insert_a, exec_select_a])
    db.add = MagicMock()
    db.flush = AsyncMock()

    with patch(
        "app.modules.notifications.service._is_category_enabled_for_user",
        new=AsyncMock(side_effect=[True, False]),
    ):
        created = await create_notifications(
            db,
            organization_id=org_id,
            recipient_user_ids=[user_a, user_a, user_b],
            event_id="evt-123",
            notification_type=NotificationType.POST_PUBLISHED,
            category=NotificationCategory.PUBLISHING,
            severity=NotificationSeverity.SUCCESS,
            title="Post published",
            message="Published",
        )

    assert len(created) == 1
    assert created[0].recipient_user_id == user_a


@pytest.mark.asyncio
async def test_notify_safely_does_not_raise_on_failure():
    db = AsyncMock()
    db.begin_nested = MagicMock(side_effect=RuntimeError("db down"))
    # Must not raise so publishing/approval operations are never broken
    await notify_safely(
        db,
        organization_id=uuid.uuid4(),
        recipient_user_ids=[uuid.uuid4()],
        event_id="evt-fail-safe",
        notification_type=NotificationType.POST_PUBLISHED,
        category=NotificationCategory.PUBLISHING,
        title="Post published",
        message="ok",
    )


@pytest.mark.asyncio
async def test_cleanup_expired_notifications_deletes_in_batches_and_invalidates_cache():
    uid = uuid.uuid4()
    oid = uuid.uuid4()
    nid = uuid.uuid4()

    db = AsyncMock()
    select_res = MagicMock()
    select_res.all.return_value = [(nid, uid, oid)]
    delete_res = MagicMock()
    delete_res.rowcount = 1
    db.execute = AsyncMock(side_effect=[select_res, delete_res])
    db.commit = AsyncMock()

    with patch(
        "app.modules.notifications.service.invalidate_unread_count_cache",
        new=AsyncMock(),
    ) as mock_inv:
        deleted = await cleanup_expired_notifications(db, batch_size=10)

    assert deleted == 1
    mock_inv.assert_awaited_once_with(uid, oid)


@pytest.mark.asyncio
async def test_update_notification_preferences_keeps_security_enabled_and_logs_audit():
    uid = uuid.uuid4()
    oid = uuid.uuid4()
    db = AsyncMock()
    existing_res = MagicMock()
    existing_res.scalars.return_value.all.return_value = []
    final_res = MagicMock()
    final_res.scalars.return_value.all.return_value = []
    db.execute = AsyncMock(side_effect=[existing_res, final_res])
    db.add = MagicMock()
    db.commit = AsyncMock()

    with patch("app.modules.notifications.service.log_organization_event", new=AsyncMock()) as mock_audit:
        resp = await update_notification_preferences(
            db,
            user_id=uid,
            organization_id=oid,
            payload=NotificationPreferencesUpdateRequest(
                preferences=[
                    NotificationPreferenceUpdateItem(
                        category=NotificationCategory.SECURITY,
                        is_enabled=False,  # Should be ignored because SECURITY is required
                    ),
                    NotificationPreferenceUpdateItem(
                        category=NotificationCategory.PUBLISHING,
                        is_enabled=False,
                    ),
                ],
                sound_enabled=True,
            ),
        )

    mock_audit.assert_awaited_once()
    sec_item = next(p for p in resp.preferences if p.category == NotificationCategory.SECURITY)
    assert sec_item.is_enabled is True
    assert sec_item.is_required is True


@pytest.mark.asyncio
async def test_update_reminder_preferences_restores_defaults():
    uid = uuid.uuid4()
    oid = uuid.uuid4()
    row = NotificationReminderPreference(
        user_id=uid,
        organization_id=oid,
        scheduled_post_enabled=False,
        scheduled_post_minutes_before=60,
        pending_approval_enabled=False,
        pending_approval_hours_after=48,
        campaign_deadline_enabled=False,
        campaign_deadline_hours_before=12,
    )
    db = AsyncMock()
    res1 = MagicMock()
    res1.scalar_one_or_none.return_value = row
    res2 = MagicMock()
    res2.scalar_one_or_none.return_value = row
    db.execute = AsyncMock(side_effect=[res1, res2])
    db.commit = AsyncMock()
    db.refresh = AsyncMock()

    with patch("app.modules.notifications.service.log_organization_event", new=AsyncMock()):
        resp = await update_reminder_preferences(
            db,
            user_id=uid,
            organization_id=oid,
            payload=ReminderPreferencesUpdateRequest(restore_defaults=True),
        )

    assert resp.scheduled_post_enabled is True
    assert resp.scheduled_post_minutes_before == 30
    assert resp.pending_approval_hours_after == 24
    assert resp.campaign_deadline_hours_before == 24


def test_notifications_rest_api_list_and_unread_count():
    user = _make_user()
    org_id = uuid.uuid4()
    notif = _make_notification(user.id, org_id=org_id, is_read=False)
    fake_db = AsyncMock()

    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        with (
            patch(
                "app.modules.notifications.router._verify_optional_membership",
                new=AsyncMock(return_value=SimpleNamespace(id=uuid.uuid4())),
            ),
            patch(
                "app.modules.notifications.router.list_notifications",
                new=AsyncMock(return_value=([notif], 1, 1)),
            ),
            patch(
                "app.modules.notifications.router.get_unread_count",
                new=AsyncMock(return_value=1),
            ),
        ):
            client = TestClient(app)
            res = client.get(f"/api/v1/notifications?organization_id={org_id}")
            assert res.status_code == 200
            body = res.json()
            assert body["total"] == 1
            assert body["unread_count"] == 1
            assert body["items"][0]["title"] == "Post published"

            res_count = client.get(f"/api/v1/notifications/unread-count?organization_id={org_id}")
            assert res_count.status_code == 200
            assert res_count.json()["unread_count"] == 1
    finally:
        app.dependency_overrides.clear()


def test_notifications_cross_organization_access_denied():
    user = _make_user()
    org_id = uuid.uuid4()
    fake_db = AsyncMock()
    membership_res = MagicMock()
    membership_res.scalar_one_or_none.return_value = None
    fake_db.execute = AsyncMock(return_value=membership_res)

    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        res = client.get(f"/api/v1/notifications?organization_id={org_id}")
        assert res.status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_notifications_bulk_read_and_mark_all_read():
    user = _make_user()
    org_id = uuid.uuid4()
    nid = uuid.uuid4()
    fake_db = AsyncMock()

    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        with (
            patch(
                "app.modules.notifications.router._verify_optional_membership",
                new=AsyncMock(return_value=SimpleNamespace(id=uuid.uuid4())),
            ),
            patch(
                "app.modules.notifications.router.bulk_update_read_state",
                new=AsyncMock(return_value=(1, 0)),
            ),
            patch(
                "app.modules.notifications.router.mark_all_as_read",
                new=AsyncMock(return_value=(3, 0)),
            ),
        ):
            client = TestClient(app)
            r1 = client.post(
                f"/api/v1/notifications/bulk-read?organization_id={org_id}",
                json={"notification_ids": [str(nid)], "is_read": True},
            )
            assert r1.status_code == 200
            assert r1.json() == {"updated_count": 1, "unread_count": 0}

            r2 = client.post(f"/api/v1/notifications/mark-all-read?organization_id={org_id}")
            assert r2.status_code == 200
            assert r2.json() == {"updated_count": 3, "unread_count": 0}
    finally:
        app.dependency_overrides.clear()


def test_notifications_websocket_rejects_invalid_token():
    client = TestClient(app)
    with pytest.raises(Exception):
        with client.websocket_connect("/api/v1/ws/notifications?token=invalid.jwt.token"):
            pass


def test_notifications_websocket_rejects_revoked_or_missing_membership():
    uid = uuid.uuid4()
    oid = uuid.uuid4()
    token = create_access_token(user_id=uid, session_id=uuid.uuid4())

    fake_session = AsyncMock()
    user_res = MagicMock()
    user_res.scalar_one_or_none.return_value = _make_user(user_id=uid)
    mem_res = MagicMock()
    mem_res.scalar_one_or_none.return_value = None
    fake_session.execute = AsyncMock(side_effect=[user_res, mem_res])
    fake_session.__aenter__ = AsyncMock(return_value=fake_session)
    fake_session.__aexit__ = AsyncMock(return_value=False)

    with patch("app.modules.notifications.ws_router.AsyncSessionLocal", return_value=fake_session):
        client = TestClient(app)
        with pytest.raises(Exception):
            with client.websocket_connect(
                f"/api/v1/ws/notifications?token={token}&organization_id={oid}"
            ):
                pass


@pytest.mark.anyio
async def test_resolve_social_account_managers_uses_membership_join_and_deduplicates():
    from app.modules.notifications.recipients import resolve_social_account_managers
    from app.modules.organizations.models import Membership, MembershipRole, MembershipStatus

    org_id = uuid.uuid4()
    account_id = uuid.uuid4()
    owner_uid = uuid.uuid4()
    admin_uid = uuid.uuid4()
    assigned_member_uid = uuid.uuid4()
    unassigned_member_uid = uuid.uuid4()

    db = AsyncMock()
    assigned_result = MagicMock()
    assigned_scalars = MagicMock()
    assigned_scalars.all.return_value = [assigned_member_uid, owner_uid]
    assigned_result.scalars.return_value = assigned_scalars
    db.execute = AsyncMock(return_value=assigned_result)

    owner_mem = Membership(
        id=uuid.uuid4(),
        organization_id=org_id,
        user_id=owner_uid,
        role=MembershipRole.OWNER,
        status=MembershipStatus.ACTIVE,
    )
    admin_mem = Membership(
        id=uuid.uuid4(),
        organization_id=org_id,
        user_id=admin_uid,
        role=MembershipRole.ADMIN,
        status=MembershipStatus.ACTIVE,
    )
    assigned_mem = Membership(
        id=uuid.uuid4(),
        organization_id=org_id,
        user_id=assigned_member_uid,
        role=MembershipRole.MEMBER,
        status=MembershipStatus.ACTIVE,
    )
    unassigned_mem = Membership(
        id=uuid.uuid4(),
        organization_id=org_id,
        user_id=unassigned_member_uid,
        role=MembershipRole.MEMBER,
        status=MembershipStatus.ACTIVE,
    )

    with patch(
        "app.modules.notifications.recipients.get_active_org_memberships",
        AsyncMock(
            return_value=[
                (owner_mem, set()),
                (admin_mem, {"social_accounts.manage"}),
                (assigned_mem, set()),
                (unassigned_mem, set()),
            ]
        ),
    ):
        recipients = await resolve_social_account_managers(
            db,
            org_id,
            social_account_id=account_id,
        )

    assert recipients == [owner_uid, admin_uid, assigned_member_uid]
