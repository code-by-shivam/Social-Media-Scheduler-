from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
import uuid

from fastapi import HTTPException
import pytest

from app.integrations.base import IntegrationError, PlatformTarget
from app.integrations.composio.auth import derive_provider_user_id
from app.integrations.composio.service import ComposioIntegrationService
from app.integrations.platforms.facebook import FacebookAdapter
from app.integrations.platforms.instagram import InstagramAdapter
from app.integrations.platforms.twitter import TwitterAdapter
from app.modules.auth.dependencies import AuthContext
from app.modules.organizations.dependencies import OrgContext
from app.modules.organizations.models import (
    MemberClassification,
    Membership,
    MembershipRole,
    MembershipStatus,
    Organization,
    OrganizationStatus,
    OrganizationType,
)
from app.modules.social_accounts.models import (
    ConnectionAttemptStatus,
    SocialAccount,
    SocialAccountConnectionAttempt,
    SocialAccountStatus,
    SocialPlatform,
)
from app.modules.social_accounts.permissions import authorize_social_account_access
from app.modules.social_accounts.service import SocialAccountService


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def _make_ctx(
    *,
    role: MembershipRole = MembershipRole.OWNER,
    org_id: uuid.UUID | None = None,
    user_id: uuid.UUID | None = None,
    session_id: uuid.UUID | None = None,
) -> OrgContext:
    oid = org_id or uuid.uuid4()
    uid = user_id or uuid.uuid4()
    sid = session_id or uuid.uuid4()
    user = SimpleNamespace(
        id=uid,
        full_name="Test User",
        email="test@example.com",
        is_active=True,
    )
    org = Organization(
        id=oid,
        name="Northstar Digital",
        slug=f"northstar-{oid.hex[:6]}",
        organization_type=OrganizationType.MARKETING_AGENCY,
        status=OrganizationStatus.ACTIVE,
        created_by=uid,
    )
    membership = Membership(
        id=uuid.uuid4(),
        organization_id=oid,
        user_id=uid,
        role=role,
        member_type=MemberClassification.MARKETING_TEAM if role == MembershipRole.MEMBER else None,
        status=MembershipStatus.ACTIVE,
    )
    return OrgContext(
        auth=AuthContext(user=user, session_id=sid),
        organization=org,
        membership=membership,
    )


def _make_account(
    *,
    organization_id: uuid.UUID,
    platform: SocialPlatform = SocialPlatform.LINKEDIN,
    platform_account_id: str = "li_123",
    account_name: str = "Northstar Digital",
    status: SocialAccountStatus = SocialAccountStatus.CONNECTED,
    connected_account_id: str = "ca_123",
) -> SocialAccount:
    now = datetime.now(timezone.utc)
    acc = SocialAccount(
        id=uuid.uuid4(),
        organization_id=organization_id,
        platform=platform,
        provider="composio",
        provider_user_id="sp_org_user",
        provider_auth_config_id="ac_123",
        connected_account_id=connected_account_id,
        platform_account_id=platform_account_id,
        account_name=account_name,
        username="northstar",
        account_type="profile",
        status=status,
        capabilities={"can_publish": True, "can_read_profile": True, "target_eligible": True},
        account_metadata={},
        connected_at=now,
        last_synced_at=now,
    )
    acc.assignments = []
    return acc


def test_derive_provider_user_id_is_deterministic_and_org_scoped() -> None:
    org_a = uuid.uuid4()
    org_b = uuid.uuid4()
    user_id = uuid.uuid4()
    id_a1 = derive_provider_user_id(org_a, user_id)
    id_a2 = derive_provider_user_id(org_a, user_id)
    id_b = derive_provider_user_id(org_b, user_id)
    assert id_a1 == id_a2
    assert id_a1 != id_b
    assert id_a1.startswith("sp_")


def test_missing_configuration_reports_configuration_required() -> None:
    with patch("app.integrations.composio.service.get_settings") as mock_settings:
        mock_settings.return_value = SimpleNamespace(
            COMPOSIO_API_KEY="",
            COMPOSIO_LINKEDIN_AUTH_CONFIG_ID="",
            COMPOSIO_INSTAGRAM_AUTH_CONFIG_ID="",
            COMPOSIO_FACEBOOK_AUTH_CONFIG_ID="",
            COMPOSIO_TWITTER_AUTH_CONFIG_ID="",
            COMPOSIO_PINTEREST_AUTH_CONFIG_ID="",
        )
        svc = ComposioIntegrationService()
        items = svc.list_platform_availability()
        assert len(items) == 5
        assert all(not item.configured for item in items)
        with pytest.raises(IntegrationError) as exc_info:
            svc.require_platform_configured(SocialPlatform.TWITTER)
        assert exc_info.value.sanitized_code == "COMPOSIO_NOT_CONFIGURED"

        mock_settings.return_value.COMPOSIO_API_KEY = "cmp_test_key"
        items_with_key = {i.descriptor.platform: i for i in svc.list_platform_availability()}
        assert not items_with_key[SocialPlatform.TWITTER].configured
        assert "custom Developer OAuth" in (
            items_with_key[SocialPlatform.TWITTER].configuration_reason or ""
        )


@pytest.mark.anyio
async def test_facebook_adapter_discovers_pages_and_rejects_personal_only() -> None:
    adapter = FacebookAdapter()
    mock_client = MagicMock()
    mock_client.tools.proxy = AsyncMock(
        return_value={"data": {"data": [{"id": "pg_1", "name": "Brand Page", "tasks": ["CREATE_CONTENT"]}]}}
    )
    targets = await adapter.discover_targets(
        mock_client,
        provider_user_id="sp_1",
        connected_account_id="ca_1",
        raw_account={"state": {"val": {"scope": "pages_manage_posts"}}},
    )
    assert len(targets) == 1
    assert targets[0].account_type == "page"
    assert targets[0].capabilities["target_eligible"] is True
    assert targets[0].capabilities["can_publish"] is True

    # No pages returned -> personal profile unsupported
    mock_client.tools.proxy = AsyncMock(return_value={"data": {"data": []}})
    no_pages = await adapter.discover_targets(
        mock_client,
        provider_user_id="sp_1",
        connected_account_id="ca_1",
        raw_account={},
    )
    assert no_pages[0].capabilities["target_eligible"] is False
    assert no_pages[0].capabilities["can_publish"] is False


@pytest.mark.anyio
async def test_instagram_and_twitter_adapters_verify_capabilities() -> None:
    ig = InstagramAdapter()
    mock_client = MagicMock()
    mock_client.tools.execute = AsyncMock(
        return_value={"data": {"id": "ig_1", "username": "northstar", "account_type": "PERSONAL"}}
    )
    ig_targets = await ig.discover_targets(
        mock_client,
        provider_user_id="sp_1",
        connected_account_id="ca_ig",
        raw_account={},
    )
    assert ig_targets[0].capabilities["target_eligible"] is False

    tw = TwitterAdapter()
    mock_client.tools.execute = AsyncMock(
        return_value={"data": {"data": {"id": "tw_1", "username": "northstar_x", "name": "Northstar X"}}}
    )
    tw_targets = await tw.discover_targets(
        mock_client,
        provider_user_id="sp_1",
        connected_account_id="ca_tw",
        raw_account={"state": {"val": {"scope": "tweet.read"}}},
    )
    assert tw_targets[0].capabilities["can_publish"] is False


@pytest.mark.anyio
async def test_authorize_social_account_access_enforces_rbac_and_org_isolation() -> None:
    db = AsyncMock()
    owner_ctx = _make_ctx(role=MembershipRole.OWNER)
    other_org_account = _make_account(organization_id=uuid.uuid4())

    with patch("app.modules.social_accounts.permissions.AuditService") as mock_audit:
        mock_audit.return_value.record_independent_organization_event = AsyncMock()
        with pytest.raises(HTTPException) as exc_cross:
            await authorize_social_account_access(
                db, owner_ctx, other_org_account, "social_accounts.view"
            )
        assert exc_cross.value.status_code == 404

    member_ctx = _make_ctx(role=MembershipRole.MEMBER, org_id=owner_ctx.organization.id)
    same_org_account = _make_account(organization_id=owner_ctx.organization.id)

    with (
        patch("app.modules.social_accounts.permissions.PermissionService") as mock_perm,
        patch("app.modules.social_accounts.permissions.SocialAccountRepository") as mock_repo,
        patch("app.modules.social_accounts.permissions.AuditService") as mock_audit,
    ):
        mock_perm.return_value.get_effective_permissions = AsyncMock(
            return_value={"social_accounts.view"}
        )
        mock_audit.return_value.record_independent_organization_event = AsyncMock()

        # Member cannot connect/disconnect/sync
        with pytest.raises(HTTPException) as exc_admin:
            await authorize_social_account_access(
                db, member_ctx, same_org_account, "social_accounts.sync"
            )
        assert exc_admin.value.status_code == 403

        # Member cannot view unassigned account
        mock_repo.return_value.is_assigned_to_membership = AsyncMock(return_value=False)
        with pytest.raises(HTTPException) as exc_unassigned:
            await authorize_social_account_access(
                db, member_ctx, same_org_account, "social_accounts.view"
            )
        assert exc_unassigned.value.status_code == 403

        # Member CAN view assigned account
        mock_repo.return_value.is_assigned_to_membership = AsyncMock(return_value=True)
        effective = await authorize_social_account_access(
            db, member_ctx, same_org_account, "social_accounts.view"
        )
        assert "social_accounts.view" in effective


@pytest.mark.anyio
async def test_callback_security_rejects_mismatch_replay_and_expired() -> None:
    db = AsyncMock()
    db.commit = AsyncMock()
    owner_ctx = _make_ctx(role=MembershipRole.OWNER)
    other_ctx = _make_ctx(role=MembershipRole.OWNER, org_id=owner_ctx.organization.id)
    now = datetime.now(timezone.utc)

    attempt = SocialAccountConnectionAttempt(
        id=uuid.uuid4(),
        organization_id=owner_ctx.organization.id,
        initiated_by=owner_ctx.auth.user.id,
        session_id=owner_ctx.auth.session_id,
        platform=SocialPlatform.LINKEDIN,
        provider_user_id="sp_1",
        state_nonce="valid_nonce_123456",
        status=ConnectionAttemptStatus.PENDING,
        created_at=now,
        expires_at=now + timedelta(minutes=10),
    )

    svc = SocialAccountService(db)
    svc.repo.get_connection_attempt = AsyncMock(return_value=attempt)
    svc.audit.record_independent_organization_event = AsyncMock()

    # Wrong user / session -> 403
    with pytest.raises(HTTPException) as exc_mismatch:
        await svc.handle_callback(
            auth_ctx=other_ctx.auth,
            attempt_id=attempt.id,
            state="valid_nonce_123456",
            session_uri="sess_1",
        )
    assert exc_mismatch.value.status_code == 403

    # Replay (already completed) -> 409
    attempt.status = ConnectionAttemptStatus.COMPLETED
    svc.org_repo.get_membership = AsyncMock(return_value=owner_ctx.membership)
    svc.perm_service.get_effective_permissions = AsyncMock(
        return_value={"social_accounts.connect"}
    )
    with pytest.raises(HTTPException) as exc_replay:
        await svc.handle_callback(
            auth_ctx=owner_ctx.auth,
            attempt_id=attempt.id,
            state="valid_nonce_123456",
            session_uri="sess_1",
        )
    assert exc_replay.value.status_code == 409

    # Expired -> 410
    attempt.status = ConnectionAttemptStatus.PENDING
    attempt.expires_at = now - timedelta(seconds=5)
    with pytest.raises(HTTPException) as exc_expired:
        await svc.handle_callback(
            auth_ctx=owner_ctx.auth,
            attempt_id=attempt.id,
            state="valid_nonce_123456",
            session_uri="sess_1",
        )
    assert exc_expired.value.status_code == 410


@pytest.mark.anyio
async def test_reconnect_identity_mismatch_and_disconnect_shared_revocation() -> None:
    db = AsyncMock()
    db.commit = AsyncMock()
    owner_ctx = _make_ctx(role=MembershipRole.OWNER)
    existing = _make_account(
        organization_id=owner_ctx.organization.id,
        platform_account_id="expected_id_1",
        connected_account_id="ca_shared",
    )
    now = datetime.now(timezone.utc)
    attempt = SocialAccountConnectionAttempt(
        id=uuid.uuid4(),
        organization_id=owner_ctx.organization.id,
        initiated_by=owner_ctx.auth.user.id,
        session_id=owner_ctx.auth.session_id,
        platform=SocialPlatform.LINKEDIN,
        provider_user_id="sp_1",
        reconnect_account_id=existing.id,
        state_nonce="nonce_reconnect_1234",
        status=ConnectionAttemptStatus.PENDING,
        created_at=now,
        expires_at=now + timedelta(minutes=10),
    )

    integration = MagicMock()
    integration.complete_callback = AsyncMock(
        return_value=SimpleNamespace(connected_account_id="ca_new", toolkit_slug="linkedin")
    )
    integration.fetch_connected_account = AsyncMock(return_value={"status": "ACTIVE"})
    integration.discover_targets = AsyncMock(
        return_value=[
            PlatformTarget(platform_account_id="different_id_999", account_name="Wrong Account")
        ]
    )
    integration.revoke_connected_account = AsyncMock()

    svc = SocialAccountService(db, integration=integration)
    svc.repo.get_connection_attempt = AsyncMock(return_value=attempt)
    svc.org_repo.get_membership = AsyncMock(return_value=owner_ctx.membership)
    svc.perm_service.get_effective_permissions = AsyncMock(
        return_value={"social_accounts.reconnect", "social_accounts.disconnect"}
    )
    svc.repo.get_account_by_id = AsyncMock(return_value=existing)
    svc.audit.record_organization_event = AsyncMock()

    with patch("app.modules.social_accounts.permissions.PermissionService") as mock_perm_cls:
        mock_perm_cls.return_value.get_effective_permissions = AsyncMock(
            return_value={"social_accounts.reconnect", "social_accounts.disconnect"}
        )
        with pytest.raises(HTTPException) as exc_identity:
            await svc.handle_callback(
                auth_ctx=owner_ctx.auth,
                attempt_id=attempt.id,
                state="nonce_reconnect_1234",
                session_uri="sess_ok",
            )
        assert exc_identity.value.status_code == 409
        assert existing.connected_account_id == "ca_shared"

        # Disconnect when another target shares ca_shared -> does NOT revoke provider connection
        db_res = MagicMock()
        db_res.scalars.return_value.all.return_value = []
        db.execute = AsyncMock(return_value=db_res)
        svc.repo.count_active_by_connected_account_id = AsyncMock(return_value=1)
        await svc.disconnect_account(owner_ctx, existing.id)
        integration.revoke_connected_account.assert_not_called()
        assert existing.status == SocialAccountStatus.DISCONNECTED


@pytest.mark.anyio
async def test_sync_rate_limit_and_admin_delegation_limits() -> None:
    db = AsyncMock()
    db.commit = AsyncMock()
    admin_ctx = _make_ctx(role=MembershipRole.ADMIN)
    other_admin = Membership(
        id=uuid.uuid4(),
        organization_id=admin_ctx.organization.id,
        user_id=uuid.uuid4(),
        role=MembershipRole.ADMIN,
        status=MembershipStatus.ACTIVE,
        user=SimpleNamespace(full_name="Other Admin", email="admin2@example.com"),
    )
    account = _make_account(organization_id=admin_ctx.organization.id)

    svc = SocialAccountService(db)
    svc.repo.get_account_by_id = AsyncMock(return_value=account)
    svc.repo.list_active_org_memberships = AsyncMock(return_value=[admin_ctx.membership, other_admin])
    svc.perm_service.get_effective_permissions = AsyncMock(
        return_value={"social_accounts.assign", "social_accounts.manage", "social_accounts.sync"}
    )

    # Admin cannot assign an account to another Admin
    with patch("app.modules.social_accounts.permissions.PermissionService") as mock_perm_cls:
        mock_perm_cls.return_value.get_effective_permissions = AsyncMock(
            return_value={"social_accounts.assign", "social_accounts.manage", "social_accounts.sync"}
        )
        with pytest.raises(HTTPException) as exc_delegation:
            await svc.update_account_assignments(admin_ctx, account.id, [other_admin.id])
        assert exc_delegation.value.status_code == 403

        # Rate limit exceeded on sync -> 429
        with patch(
            "app.modules.social_accounts.service.check_rate_limit",
            new=AsyncMock(
                return_value=SimpleNamespace(allowed=False, current_count=16, limit=15, retry_after=45)
            ),
        ):
            with pytest.raises(HTTPException) as exc_rl:
                await svc.sync_account(admin_ctx, account.id)
            assert exc_rl.value.status_code == 429
            assert exc_rl.value.headers["Retry-After"] == "45"
