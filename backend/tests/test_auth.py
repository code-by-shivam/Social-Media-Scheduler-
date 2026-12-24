import asyncio
from collections.abc import AsyncGenerator
import sys
from unittest.mock import AsyncMock, patch
import uuid

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import httpx
import pytest
from redis.exceptions import RedisError
from sqlalchemy import delete, select

from app.core.config import get_settings
from app.core.security import create_access_token, hash_password
from app.db.session import AsyncSessionLocal, dispose_database_engine
from app.infrastructure.rate_limiter import check_rate_limit
from app.infrastructure.redis import close_redis_client, get_redis_client
from app.main import app
from app.modules.audit.models import AuthAuditLog
from app.modules.auth.oauth import GoogleIdentity
from app.modules.organizations.models import Organization
from app.modules.sessions.models import UserSession
from app.modules.users.models import User

TEST_PASSWORD = "StrongPassword123!"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def async_client() -> AsyncGenerator[httpx.AsyncClient, None]:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client
    await close_redis_client()
    await dispose_database_engine()


@pytest.fixture
async def cleanup_test_data() -> AsyncGenerator[list[str], None]:
    emails: list[str] = []
    yield emails
    if emails:
        async with AsyncSessionLocal() as db:
            user_ids_res = await db.execute(select(User.id).where(User.email.in_(emails)))
            user_ids = list(user_ids_res.scalars().all())
            if user_ids:
                await db.execute(delete(Organization).where(Organization.created_by.in_(user_ids)))
                await db.execute(delete(AuthAuditLog).where(AuthAuditLog.user_id.in_(user_ids)))
                await db.execute(delete(User).where(User.id.in_(user_ids)))
            await db.commit()
    try:
        redis = get_redis_client()
        keys = [key async for key in redis.scan_iter("rl:*")]
        if keys:
            await redis.delete(*keys)
    except RedisError:
        pass


def _unique_email(prefix: str = "test") -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10]}@example.com"


@pytest.mark.anyio
async def test_registration_and_password_hashing(
    async_client: httpx.AsyncClient,
    cleanup_test_data: list[str],
) -> None:
    email = _unique_email("reg")
    cleanup_test_data.append(email)

    response = await async_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alex Morgan",
            "email": f"  {email.upper()}  ",
            "password": TEST_PASSWORD,
            "confirm_password": TEST_PASSWORD,
            **{},
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["access_token"]
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == email
    assert "password_hash" not in body["user"]
    assert get_settings().AUTH_COOKIE_NAME in response.cookies

    async with AsyncSessionLocal() as db:
        user = (await db.execute(select(User).where(User.email == email))).scalar_one()
        assert user.password_hash is not None
        assert user.password_hash.startswith("$argon2id$")
        assert user.password_hash != TEST_PASSWORD

        audit = (
            await db.execute(
                select(AuthAuditLog).where(
                    AuthAuditLog.user_id == user.id,
                    AuthAuditLog.event_type == "USER_REGISTERED",
                )
            )
        ).scalar_one_or_none()
        assert audit is not None
        assert audit.outcome == "success"


@pytest.mark.anyio
async def test_duplicate_and_invalid_registration(
    async_client: httpx.AsyncClient,
    cleanup_test_data: list[str],
) -> None:
    email = _unique_email("dup")
    cleanup_test_data.append(email)

    # Weak password rejected
    weak_res = await async_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alex",
            "email": email,
            "password": "weak",
            "confirm_password": "weak",
            **{},
        },
    )
    assert weak_res.status_code == 422

    # Client-supplied role field rejected
    role_res = await async_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alex",
            "email": email,
            "password": TEST_PASSWORD,
            "confirm_password": TEST_PASSWORD,
            **{},
            "role": "owner",
        },
    )
    assert role_res.status_code == 422

    # Valid registration
    ok_res = await async_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alex",
            "email": email,
            "password": TEST_PASSWORD,
            "confirm_password": TEST_PASSWORD,
            **{},
        },
    )
    assert ok_res.status_code == 201

    # Duplicate email
    dup_res = await async_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alex Two",
            "email": email,
            "password": TEST_PASSWORD,
            "confirm_password": TEST_PASSWORD,
            **{},
        },
    )
    assert dup_res.status_code == 409


@pytest.mark.anyio
async def test_login_invalid_credentials_and_inactive_user(
    async_client: httpx.AsyncClient,
    cleanup_test_data: list[str],
) -> None:
    email = _unique_email("login")
    cleanup_test_data.append(email)

    await async_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Jordan Lee",
            "email": email,
            "password": TEST_PASSWORD,
            "confirm_password": TEST_PASSWORD,
            **{},
        },
    )

    # Wrong password
    bad_res = await async_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "WrongPassword123!"},
    )
    assert bad_res.status_code == 401
    assert bad_res.json()["detail"] == "Invalid email or password."

    # Valid login
    ok_res = await async_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": TEST_PASSWORD},
    )
    assert ok_res.status_code == 200
    assert ok_res.json()["access_token"]

    # Deactivate user
    async with AsyncSessionLocal() as db:
        user = (await db.execute(select(User).where(User.email == email))).scalar_one()
        user.is_active = False
        await db.commit()

    inactive_res = await async_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": TEST_PASSWORD},
    )
    assert inactive_res.status_code == 403


@pytest.mark.anyio
async def test_jwt_validation_and_unauthorized_access(
    async_client: httpx.AsyncClient,
    cleanup_test_data: list[str],
) -> None:
    # Unauthenticated access
    assert (await async_client.get("/api/v1/auth/me")).status_code == 401
    assert (await async_client.get("/api/v1/auth/sessions")).status_code == 401
    assert (await async_client.post("/api/v1/auth/logout-all")).status_code == 401

    # Invalid JWT
    bad_jwt = await async_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer not-a-valid-jwt"},
    )
    assert bad_jwt.status_code == 401

    # Valid registration & /auth/me
    email = _unique_email("jwt")
    cleanup_test_data.append(email)
    reg_res = await async_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Taylor Swift",
            "email": email,
            "password": TEST_PASSWORD,
            "confirm_password": TEST_PASSWORD,
            **{},
        },
    )
    token = reg_res.json()["access_token"]
    me_res = await async_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["email"] == email


@pytest.mark.anyio
async def test_refresh_rotation_reuse_detection_and_concurrency(
    async_client: httpx.AsyncClient,
    cleanup_test_data: list[str],
) -> None:
    email = _unique_email("refresh")
    cleanup_test_data.append(email)
    cookie_name = get_settings().AUTH_COOKIE_NAME

    reg_res = await async_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Sam Rivera",
            "email": email,
            "password": TEST_PASSWORD,
            "confirm_password": TEST_PASSWORD,
            **{},
        },
    )
    old_refresh = reg_res.cookies[cookie_name]

    # Rotate once
    ref_res = await async_client.post("/api/v1/auth/refresh", cookies={cookie_name: old_refresh})
    assert ref_res.status_code == 200
    new_refresh = ref_res.cookies[cookie_name]
    assert new_refresh != old_refresh

    # Concurrent refresh with the same valid token: serialized safely, no 500
    r1, r2 = await asyncio.gather(
        async_client.post("/api/v1/auth/refresh", cookies={cookie_name: new_refresh}),
        async_client.post("/api/v1/auth/refresh", cookies={cookie_name: new_refresh}),
    )
    statuses = sorted([r1.status_code, r2.status_code])
    assert statuses == [200, 401]

    # Replay of old refresh token triggers family revocation & audit log
    replay_res = await async_client.post("/api/v1/auth/refresh", cookies={cookie_name: old_refresh})
    assert replay_res.status_code == 401

    async with AsyncSessionLocal() as db:
        user = (await db.execute(select(User).where(User.email == email))).scalar_one()
        sessions = (
            await db.execute(select(UserSession).where(UserSession.user_id == user.id))
        ).scalars().all()
        assert all(s.revoked_at is not None for s in sessions)

        reuse_audit = (
            await db.execute(
                select(AuthAuditLog).where(
                    AuthAuditLog.user_id == user.id,
                    AuthAuditLog.event_type == "REFRESH_TOKEN_REUSE_DETECTED",
                )
            )
        ).scalars().all()
        assert len(reuse_audit) >= 1


@pytest.mark.anyio
async def test_logout_logout_all_session_ownership_and_password_change(
    async_client: httpx.AsyncClient,
    cleanup_test_data: list[str],
) -> None:
    email_a = _unique_email("usera")
    email_b = _unique_email("userb")
    cleanup_test_data.extend([email_a, email_b])
    cookie_name = get_settings().AUTH_COOKIE_NAME

    reg_a = await async_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "User A",
            "email": email_a,
            "password": TEST_PASSWORD,
            "confirm_password": TEST_PASSWORD,
            **{},
        },
    )
    token_a1 = reg_a.json()["access_token"]
    cookie_a1 = reg_a.cookies[cookie_name]

    # Second login for User A
    login_a2 = await async_client.post(
        "/api/v1/auth/login",
        json={"email": email_a, "password": TEST_PASSWORD},
    )
    token_a2 = login_a2.json()["access_token"]

    # Register User B
    reg_b = await async_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "User B",
            "email": email_b,
            "password": TEST_PASSWORD,
            "confirm_password": TEST_PASSWORD,
            **{},
        },
    )
    token_b = reg_b.json()["access_token"]

    # List User A sessions (should be 2)
    sessions_a = await async_client.get(
        "/api/v1/auth/sessions",
        headers={"Authorization": f"Bearer {token_a2}"},
    )
    assert sessions_a.status_code == 200
    assert len(sessions_a.json()) == 2
    other_session_id = next(s["id"] for s in sessions_a.json() if not s["is_current"])

    # User B cannot revoke User A's session
    cross_revoke = await async_client.delete(
        f"/api/v1/auth/sessions/{other_session_id}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert cross_revoke.status_code == 404

    # User A changes password -> revokes other session (a1), keeps current (a2)
    new_pw = "NewStrongPassword456!"
    pw_res = await async_client.post(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {token_a2}"},
        json={
            "current_password": TEST_PASSWORD,
            "new_password": new_pw,
            "confirm_new_password": new_pw,
        },
    )
    assert pw_res.status_code == 200

    # Session a1 is immediately rejected on /auth/me
    assert (
        await async_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token_a1}"})
    ).status_code == 401
    # Session a2 still works
    assert (
        await async_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token_a2}"})
    ).status_code == 200

    # Logout-all revokes remaining session
    logout_all_res = await async_client.post(
        "/api/v1/auth/logout-all",
        headers={"Authorization": f"Bearer {token_a2}"},
    )
    assert logout_all_res.status_code == 200
    assert (
        await async_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token_a2}"})
    ).status_code == 401

    # Current-session logout clears cookie
    login_b2 = await async_client.post(
        "/api/v1/auth/login",
        json={"email": email_b, "password": TEST_PASSWORD},
    )
    token_b2 = login_b2.json()["access_token"]
    cookie_b2 = login_b2.cookies[cookie_name]
    logout_res = await async_client.post(
        "/api/v1/auth/logout",
        cookies={cookie_name: cookie_b2},
    )
    assert logout_res.status_code == 200
    assert (
        await async_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token_b2}"})
    ).status_code == 401
    # Avoid unused variable warning
    assert cookie_a1


@pytest.mark.anyio
async def test_rate_limiting_and_redis_fallback(
    async_client: httpx.AsyncClient,
    cleanup_test_data: list[str],
) -> None:
    email = _unique_email("ratelimit")
    cleanup_test_data.append(email)

    max_attempts = get_settings().LOGIN_MAX_ATTEMPTS
    for _ in range(max_attempts):
        res = await async_client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "WrongPassword123!"},
        )
        assert res.status_code == 401

    blocked = await async_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "WrongPassword123!"},
    )
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) >= 1

    # Redis unavailable fail-open behavior
    with patch("app.infrastructure.rate_limiter.get_redis_client") as mock_redis:
        mock_redis.return_value.eval = AsyncMock(side_effect=RedisError("redis down"))
        result = await check_rate_limit("rl:test:fallback", 5, 60)
        assert result.allowed is True


@pytest.mark.anyio
async def test_google_oauth_state_validation_and_unsafe_linking_prevention(
    async_client: httpx.AsyncClient,
    cleanup_test_data: list[str],
) -> None:
    # Missing state / bind cookie redirects to login with error
    bad_cb = await async_client.get("/api/v1/auth/google/callback?code=abc&state=missing")
    assert bad_cb.status_code == 302
    assert "/login?error=" in bad_cb.headers["location"]

    # Mock Google OAuth login for an existing unlinked local email/password user -> must NOT auto-link
    existing_email = _unique_email("existinglocal")
    cleanup_test_data.append(existing_email)
    await async_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Local User",
            "email": existing_email,
            "password": TEST_PASSWORD,
            "confirm_password": TEST_PASSWORD,
            **{},
        },
    )

    with (
        patch("app.modules.auth.service.consume_oauth_state", new=AsyncMock()) as mock_state,
        patch(
            "app.modules.auth.service.exchange_code_for_tokens",
            new=AsyncMock(return_value={"id_token": "mock-id-token"}),
        ),
        patch(
            "app.modules.auth.service.verify_google_id_token",
            new=AsyncMock(
                return_value=GoogleIdentity(
                    sub="google-sub-12345",
                    email=existing_email,
                    email_verified=True,
                    full_name="Local User",
                    avatar_url=None,
                )
            ),
        ),
    ):
        mock_state.return_value.mode = "login"
        mock_state.return_value.user_id = None
        mock_state.return_value.code_verifier = "verifier"
        mock_state.return_value.nonce = "nonce"

        res = await async_client.get("/api/v1/auth/google/callback?code=code123&state=state123")
        assert res.status_code == 302
        assert res.headers["location"].endswith("/login?error=account_exists_link_required")

    # Mock Google OAuth login for a brand-new user -> redirects to /oauth/complete-registration with pending cookie
    new_google_email = _unique_email("googleuser")
    cleanup_test_data.append(new_google_email)

    with (
        patch("app.modules.auth.service.consume_oauth_state", new=AsyncMock()) as mock_state,
        patch(
            "app.modules.auth.service.exchange_code_for_tokens",
            new=AsyncMock(return_value={"id_token": "mock-id-token"}),
        ),
        patch(
            "app.modules.auth.service.verify_google_id_token",
            new=AsyncMock(
                return_value=GoogleIdentity(
                    sub=f"google-sub-{uuid.uuid4().hex[:8]}",
                    email=new_google_email,
                    email_verified=True,
                    full_name="Google User",
                    avatar_url="https://example.com/avatar.png",
                )
            ),
        ),
    ):
        mock_state.return_value.mode = "login"
        mock_state.return_value.user_id = None
        mock_state.return_value.code_verifier = "verifier"
        mock_state.return_value.nonce = "nonce"

        ok_cb = await async_client.get("/api/v1/auth/google/callback?code=code123&state=state123")
        assert ok_cb.status_code == 302
        assert ok_cb.headers["location"].endswith("/oauth/complete-registration")
        pending_cookie = get_settings().OAUTH_PENDING_COOKIE_NAME
        assert pending_cookie in ok_cb.cookies

        complete_res = await async_client.post(
            "/api/v1/auth/google/complete-registration",
            cookies={pending_cookie: ok_cb.cookies[pending_cookie]},
            json={
                "organization_name": "Google Studio",
                "organization_type": "INDIVIDUAL",
                "timezone": "UTC",
            },
        )
        assert complete_res.status_code == 201
        assert complete_res.json()["organization"]["name"] == "Google Studio"
        assert complete_res.json()["organization"]["current_role"] == "OWNER"
        assert get_settings().AUTH_COOKIE_NAME in complete_res.cookies
