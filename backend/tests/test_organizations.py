import asyncio
from collections.abc import AsyncGenerator
from datetime import UTC, datetime, timedelta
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
from app.db.session import AsyncSessionLocal, dispose_database_engine
from app.infrastructure.redis import close_redis_client, get_redis_client
from app.main import app
from app.modules.audit.models import AuthAuditLog, OrganizationAuditEvent
from app.modules.organizations.models import (
    Membership,
    MembershipRole,
    MembershipStatus,
    Organization,
)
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
async def cleanup_org_test_data() -> AsyncGenerator[list[str], None]:
    emails: list[str] = []
    yield emails
    if emails:
        async with AsyncSessionLocal() as db:
            user_ids = list(
                (await db.execute(select(User.id).where(User.email.in_(emails)))).scalars().all()
            )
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


def _unique_email(prefix: str = "orgtest") -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10]}@example.com"


async def _register_owner(
    client: httpx.AsyncClient,
    cleanup_emails: list[str],
    *,
    prefix: str = "owner",
    org_name: str = "Acme Org",
    org_type: str = "MARKETING_AGENCY",
) -> dict:
    email = _unique_email(prefix)
    cleanup_emails.append(email)
    res = await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": f"{prefix.title()} User",
            "email": email,
            "password": TEST_PASSWORD,
            "confirm_password": TEST_PASSWORD,
        },
    )
    assert res.status_code == 201, res.text
    data = res.json()
    headers = {"Authorization": f"Bearer {data['access_token']}"}
    org_res = await client.post(
        "/api/v1/organizations",
        headers=headers,
        json={
            "name": org_name,
            "organization_type": org_type,
            "industry": "SaaS",
            "timezone": "UTC",
        },
    )
    assert org_res.status_code == 201, org_res.text
    return {
        "email": email,
        "token": data["access_token"],
        "user": data["user"],
        "organization": org_res.json(),
        "headers": headers,
    }


@pytest.mark.anyio
async def test_owner_registration_rollback_and_multiple_orgs(
    async_client: httpx.AsyncClient,
    cleanup_org_test_data: list[str],
) -> None:
    # 1. Invalid organization type rejected when creating organization
    user_for_bad = _unique_email("badtype")
    cleanup_org_test_data.append(user_for_bad)
    reg_u = await async_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Bad Org",
            "email": user_for_bad,
            "password": TEST_PASSWORD,
            "confirm_password": TEST_PASSWORD,
        },
    )
    assert reg_u.status_code == 201
    bad_headers = {"Authorization": f"Bearer {reg_u.json()['access_token']}"}
    bad_res = await async_client.post(
        "/api/v1/organizations",
        headers=bad_headers,
        json={
            "name": "Bad Org",
            "organization_type": "SUPER_ADMIN",
            "timezone": "UTC",
        },
    )
    assert bad_res.status_code == 422

    # 2. Transaction rollback when organization creation fails
    rb_email = _unique_email("rollback")
    cleanup_org_test_data.append(rb_email)
    rb_reg = await async_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Rollback User",
            "email": rb_email,
            "password": TEST_PASSWORD,
            "confirm_password": TEST_PASSWORD,
        },
    )
    assert rb_reg.status_code == 201
    rb_headers = {"Authorization": f"Bearer {rb_reg.json()['access_token']}"}
    with patch(
        "app.modules.organizations.repository.OrganizationRepository.create_membership",
        new=AsyncMock(side_effect=RuntimeError("Simulated org creation failure")),
    ):
        with pytest.raises(RuntimeError, match="Simulated org creation failure"):
            await async_client.post(
                "/api/v1/organizations",
                headers=rb_headers,
                json={
                    "name": "Rollback Org",
                    "organization_type": "BUSINESS_COMPANY",
                    "timezone": "UTC",
                },
            )

    async with AsyncSessionLocal() as db:
        rb_org = (
            await db.execute(select(Organization).where(Organization.name == "Rollback Org"))
        ).scalar_one_or_none()
        assert rb_org is None

    # 3. Successful Owner registration creates user + org + OWNER membership + audit event
    owner = await _register_owner(async_client, cleanup_org_test_data, prefix="multi")
    org_id = owner["organization"]["id"]
    assert owner["organization"]["current_role"] == "OWNER"

    async with AsyncSessionLocal() as db:
        events = (
            await db.execute(
                select(OrganizationAuditEvent).where(
                    OrganizationAuditEvent.organization_id == uuid.UUID(org_id),
                    OrganizationAuditEvent.event_type == "ORGANIZATION_CREATED",
                )
            )
        ).scalars().all()
        assert len(events) == 1

    # 4. Create additional organization
    second_res = await async_client.post(
        "/api/v1/organizations",
        headers=owner["headers"],
        json={
            "name": "Second Brand",
            "organization_type": "INDIVIDUAL",
            "timezone": "America/New_York",
        },
    )
    assert second_res.status_code == 201
    assert second_res.json()["current_role"] == "OWNER"

    list_res = await async_client.get("/api/v1/organizations", headers=owner["headers"])
    assert list_res.status_code == 200
    assert len(list_res.json()) == 2


@pytest.mark.anyio
async def test_authorization_and_tenant_isolation(
    async_client: httpx.AsyncClient,
    cleanup_org_test_data: list[str],
) -> None:
    owner_a = await _register_owner(async_client, cleanup_org_test_data, prefix="ownera", org_name="Org A")
    owner_b = await _register_owner(async_client, cleanup_org_test_data, prefix="ownerb", org_name="Org B")
    org_a_id = owner_a["organization"]["id"]
    org_b_id = owner_b["organization"]["id"]

    # Tenant A cannot access Tenant B's data
    cross_get = await async_client.get(f"/api/v1/organizations/{org_b_id}", headers=owner_a["headers"])
    assert cross_get.status_code == 403

    # Owner A provisions Admin A and Member A directly
    admin_email = _unique_email("admina")
    cleanup_org_test_data.append(admin_email)
    prov_admin_res = await async_client.post(
        f"/api/v1/organizations/{org_a_id}/members",
        headers=owner_a["headers"],
        json={
            "full_name": "Admin A",
            "email": admin_email,
            "password": TEST_PASSWORD,
            "confirm_password": TEST_PASSWORD,
            "role": "ADMIN",
            "member_type": "MARKETING_TEAM",
        },
    )
    assert prov_admin_res.status_code == 201
    assert prov_admin_res.json()["role"] == "ADMIN"

    admin_login = await async_client.post(
        "/api/v1/auth/login",
        json={"email": admin_email, "password": TEST_PASSWORD},
    )
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    # Admin A only has 1 org (Org A)
    admin_orgs = await async_client.get("/api/v1/organizations", headers=admin_headers)
    assert len(admin_orgs.json()) == 1

    member_email = _unique_email("membera")
    cleanup_org_test_data.append(member_email)
    prov_member_res = await async_client.post(
        f"/api/v1/organizations/{org_a_id}/members",
        headers=owner_a["headers"],
        json={
            "full_name": "Member A",
            "email": member_email,
            "password": TEST_PASSWORD,
            "confirm_password": TEST_PASSWORD,
            "role": "MEMBER",
            "member_type": "CONTENT_CREATOR",
        },
    )
    assert prov_member_res.status_code == 201
    member_login = await async_client.post(
        "/api/v1/auth/login",
        json={"email": member_email, "password": TEST_PASSWORD},
    )
    assert member_login.status_code == 200
    member_headers = {"Authorization": f"Bearer {member_login.json()['access_token']}"}

    # Member cannot access admin endpoints
    assert (
        await async_client.get(f"/api/v1/organizations/{org_a_id}/members", headers=member_headers)
    ).status_code == 403
    assert (
        await async_client.post(
            f"/api/v1/organizations/{org_a_id}/members",
            headers=member_headers,
            json={
                "full_name": "Blocked User",
                "email": _unique_email("blocked"),
                "password": TEST_PASSWORD,
                "confirm_password": TEST_PASSWORD,
                "role": "MEMBER",
            },
        )
    ).status_code == 403

    # Admin cannot provision Admin
    assert (
        await async_client.post(
            f"/api/v1/organizations/{org_a_id}/members",
            headers=admin_headers,
            json={
                "full_name": "Escalated Admin",
                "email": _unique_email("esc"),
                "password": TEST_PASSWORD,
                "confirm_password": TEST_PASSWORD,
                "role": "ADMIN",
            },
        )
    ).status_code == 403

    # Admin cannot update org settings
    assert (
        await async_client.patch(
            f"/api/v1/organizations/{org_a_id}",
            headers=admin_headers,
            json={"name": "Hijacked"},
        )
    ).status_code == 403

    # Owner updates org settings
    upd = await async_client.patch(
        f"/api/v1/organizations/{org_a_id}",
        headers=owner_a["headers"],
        json={"name": "Org A Updated"},
    )
    assert upd.status_code == 200
    assert upd.json()["name"] == "Org A Updated"

    # Admin lists members -> sees only MEMBERs, not Owner or Admin
    admin_members = await async_client.get(
        f"/api/v1/organizations/{org_a_id}/members", headers=admin_headers
    )
    assert admin_members.status_code == 200
    assert all(m["role"] == "MEMBER" for m in admin_members.json())
    member_membership_id = admin_members.json()[0]["id"]

    # Owner lists all members -> sees Owner, Admin, Member
    owner_members = await async_client.get(
        f"/api/v1/organizations/{org_a_id}/members", headers=owner_a["headers"]
    )
    assert owner_members.status_code == 200
    assert len(owner_members.json()) == 3
    owner_membership_id = next(m["id"] for m in owner_members.json() if m["role"] == "OWNER")

    # Owner cannot be suspended or removed
    assert (
        await async_client.patch(
            f"/api/v1/organizations/{org_a_id}/members/{owner_membership_id}/status",
            headers=owner_a["headers"],
            json={"status": "SUSPENDED"},
        )
    ).status_code == 403
    assert (
        await async_client.delete(
            f"/api/v1/organizations/{org_a_id}/members/{owner_membership_id}",
            headers=owner_a["headers"],
        )
    ).status_code == 403

    # Admin suspends Member A -> Member A immediately loses access
    suspend_res = await async_client.patch(
        f"/api/v1/organizations/{org_a_id}/members/{member_membership_id}/status",
        headers=admin_headers,
        json={"status": "SUSPENDED"},
    )
    assert suspend_res.status_code == 200
    assert (
        await async_client.get(f"/api/v1/organizations/{org_a_id}", headers=member_headers)
    ).status_code == 403

    # Admin reactivates Member A -> access restored
    reactivate_res = await async_client.patch(
        f"/api/v1/organizations/{org_a_id}/members/{member_membership_id}/status",
        headers=admin_headers,
        json={"status": "ACTIVE"},
    )
    assert reactivate_res.status_code == 200
    assert (
        await async_client.get(f"/api/v1/organizations/{org_a_id}", headers=member_headers)
    ).status_code == 200

    # Owner B adds existing Member A to Org B as ADMIN -> Member A has different roles in Org A vs Org B
    add_b = await async_client.post(
        f"/api/v1/organizations/{org_b_id}/members",
        headers=owner_b["headers"],
        json={
            "full_name": "Member A",
            "email": member_email,
            "role": "ADMIN",
        },
    )
    assert add_b.status_code == 201
    assert add_b.json()["role"] == "ADMIN"

    # Removing Member A from Org A does NOT affect Org B or global account
    del_res = await async_client.delete(
        f"/api/v1/organizations/{org_a_id}/members/{member_membership_id}",
        headers=admin_headers,
    )
    assert del_res.status_code == 200
    # Repeated removal is idempotent
    del_again = await async_client.delete(
        f"/api/v1/organizations/{org_a_id}/members/{member_membership_id}",
        headers=admin_headers,
    )
    assert del_again.status_code == 200
    assert (
        await async_client.get(f"/api/v1/organizations/{org_a_id}", headers=member_headers)
    ).status_code == 403
    assert (
        await async_client.get(f"/api/v1/organizations/{org_b_id}", headers=member_headers)
    ).status_code == 200


@pytest.mark.anyio
async def test_direct_provisioning_lifecycle_and_rate_limit(
    async_client: httpx.AsyncClient,
    cleanup_org_test_data: list[str],
) -> None:
    owner = await _register_owner(async_client, cleanup_org_test_data, prefix="provowner")
    org_id = owner["organization"]["id"]

    # 1. Duplicate membership prevented (409)
    user_email = _unique_email("dup")
    cleanup_org_test_data.append(user_email)
    first_res = await async_client.post(
        f"/api/v1/organizations/{org_id}/members",
        headers=owner["headers"],
        json={
            "full_name": "Dup User",
            "email": user_email,
            "password": TEST_PASSWORD,
            "confirm_password": TEST_PASSWORD,
            "role": "MEMBER",
            "member_type": "BUSINESS_USER",
        },
    )
    assert first_res.status_code == 201
    dup_res = await async_client.post(
        f"/api/v1/organizations/{org_id}/members",
        headers=owner["headers"],
        json={
            "full_name": "Dup User",
            "email": user_email,
            "role": "MEMBER",
        },
    )
    assert dup_res.status_code == 409

    # 2. New user without password rejected (422)
    no_pw_res = await async_client.post(
        f"/api/v1/organizations/{org_id}/members",
        headers=owner["headers"],
        json={
            "full_name": "No Password User",
            "email": _unique_email("nopw"),
            "role": "MEMBER",
        },
    )
    assert no_pw_res.status_code == 422

    # 3. Provisioning rate limiting (429) — 3 attempts already recorded in this test
    with patch.object(get_settings(), "MEMBER_CREATE_RATE_LIMIT", 5):
        for idx in range(2):
            e = _unique_email(f"rl{idx}")
            cleanup_org_test_data.append(e)
            r = await async_client.post(
                f"/api/v1/organizations/{org_id}/members",
                headers=owner["headers"],
                json={
                    "full_name": f"RL User {idx}",
                    "email": e,
                    "password": TEST_PASSWORD,
                    "confirm_password": TEST_PASSWORD,
                    "role": "MEMBER",
                },
            )
            assert r.status_code == 201
        limited = await async_client.post(
            f"/api/v1/organizations/{org_id}/members",
            headers=owner["headers"],
            json={
                "full_name": "RL Blocked",
                "email": _unique_email("rlblocked"),
                "password": TEST_PASSWORD,
                "confirm_password": TEST_PASSWORD,
                "role": "MEMBER",
            },
        )
        assert limited.status_code == 429


@pytest.mark.anyio
async def test_new_organization_types_and_logo_upload_security(
    async_client: httpx.AsyncClient,
    cleanup_org_test_data: list[str],
) -> None:
    valid_png = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + b"\x00" * 32
    valid_webp = b"RIFF\x24\x00\x00\x00WEBPVP8 " + b"\x00" * 24

    # 1. Register Owner first, then create organization with multipart logo and INDIVIDUAL org type
    email_a = _unique_email("logoowner")
    cleanup_org_test_data.append(email_a)
    reg_res = await async_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Logo Owner",
            "email": email_a,
            "password": TEST_PASSWORD,
            "confirm_password": TEST_PASSWORD,
        },
    )
    assert reg_res.status_code == 201, reg_res.text
    headers_a = {"Authorization": f"Bearer {reg_res.json()['access_token']}"}
    org_res = await async_client.post(
        "/api/v1/organizations",
        headers=headers_a,
        data={
            "name": "Solo Brand",
            "organization_type": "INDIVIDUAL",
            "timezone": "UTC",
        },
        files={"logo": ("brand.png", valid_png, "image/png")},
    )
    assert org_res.status_code == 201, org_res.text
    org_a = org_res.json()
    assert org_a["organization_type"] == "INDIVIDUAL"
    assert org_a["logo_url"] is not None
    assert org_a["logo_url"].endswith(".png")

    # Active member can retrieve logo
    logo_get = await async_client.get(
        f"/api/v1/organizations/{org_a['id']}/logo", headers=headers_a
    )
    assert logo_get.status_code == 200
    assert logo_get.content == valid_png

    # 2. Create additional organizations with MARKETING_AGENCY, BUSINESS_COMPANY, and OTHER
    for org_type in ("MARKETING_AGENCY", "BUSINESS_COMPANY", "OTHER"):
        create_res = await async_client.post(
            "/api/v1/organizations",
            headers=headers_a,
            json={
                "name": f"Org {org_type}",
                "organization_type": org_type,
                "timezone": "UTC",
            },
        )
        assert create_res.status_code == 201
        assert create_res.json()["organization_type"] == org_type

    # 3. Reject invalid file content (fake PNG with plain text bytes) and >2MB file
    bad_content = await async_client.post(
        f"/api/v1/organizations/{org_a['id']}/logo",
        headers=headers_a,
        files={"logo": ("fake.png", b"not-actually-a-png", "image/png")},
    )
    assert bad_content.status_code == 400

    oversized = await async_client.post(
        f"/api/v1/organizations/{org_a['id']}/logo",
        headers=headers_a,
        files={"logo": ("big.png", valid_png + b"\x00" * (2 * 1024 * 1024), "image/png")},
    )
    assert oversized.status_code == 413

    # 4. Replace logo with WebP, then remove it
    replace_res = await async_client.post(
        f"/api/v1/organizations/{org_a['id']}/logo",
        headers=headers_a,
        files={"logo": ("new.webp", valid_webp, "image/webp")},
    )
    assert replace_res.status_code == 200
    assert replace_res.json()["logo_url"].endswith(".webp")

    # 5. Unauthorized tenant cannot access or modify Org A's logo
    other = await _register_owner(async_client, cleanup_org_test_data, prefix="otherlogo")
    assert (
        await async_client.get(
            f"/api/v1/organizations/{org_a['id']}/logo", headers=other["headers"]
        )
    ).status_code == 403
    assert (
        await async_client.post(
            f"/api/v1/organizations/{org_a['id']}/logo",
            headers=other["headers"],
            files={"logo": ("hack.png", valid_png, "image/png")},
        )
    ).status_code == 403
    assert (
        await async_client.delete(
            f"/api/v1/organizations/{org_a['id']}/logo", headers=other["headers"]
        )
    ).status_code == 403

    # 6. Owner removes logo
    del_res = await async_client.delete(
        f"/api/v1/organizations/{org_a['id']}/logo", headers=headers_a
    )
    assert del_res.status_code == 200
    assert del_res.json()["logo_url"] is None
    assert (
        await async_client.get(f"/api/v1/organizations/{org_a['id']}/logo", headers=headers_a)
    ).status_code == 404


@pytest.mark.anyio
async def test_organization_request_parsing_and_validation_serialization(
    async_client: httpx.AsyncClient,
    cleanup_org_test_data: list[str],
) -> None:
    owner = await _register_owner(async_client, cleanup_org_test_data, prefix="parseowner")
    headers = owner["headers"]

    # Malformed JSON -> 400
    bad_json = await async_client.post(
        "/api/v1/organizations",
        headers={**headers, "Content-Type": "application/json"},
        content=b"{not-valid-json",
    )
    assert bad_json.status_code == 400

    # Empty JSON body -> 400
    empty_body = await async_client.post(
        "/api/v1/organizations",
        headers={**headers, "Content-Type": "application/json"},
        content=b"",
    )
    assert empty_body.status_code == 400

    # Unsupported Content-Type -> 415
    unsupported = await async_client.post(
        "/api/v1/organizations",
        headers={**headers, "Content-Type": "application/x-www-form-urlencoded"},
        content=b"name=Test&organization_type=MARKETING_AGENCY",
    )
    assert unsupported.status_code == 415

    # Pydantic ValueError in validation_exception_handler -> 422 (never 500)
    bad_campaign = await async_client.post(
        f"/api/v1/organizations/{owner['organization']['id']}/campaigns",
        headers=headers,
        json={
            "name": "Custom Objective Missing Text",
            "objective": "CUSTOM",
            "start_date": "2026-12-25",
            "end_date": "2026-12-30",
        },
    )
    assert bad_campaign.status_code == 422
    assert bad_campaign.json()["detail"] == "Validation error"
