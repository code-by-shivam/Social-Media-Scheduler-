import asyncio
from collections.abc import AsyncGenerator
import sys
import uuid

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import httpx
import pytest
from sqlalchemy import delete, select

from app.db.session import AsyncSessionLocal, dispose_database_engine
from app.infrastructure.redis import close_redis_client, get_redis_client
from app.main import app
from app.modules.audit.models import AuthAuditLog, OrganizationAuditEvent
from app.modules.organizations.models import Organization
from app.modules.permissions.catalog import (
    PERMISSION_CATALOG,
    seed_permissions_and_templates,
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
async def cleanup_rbac_data() -> AsyncGenerator[list[str], None]:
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
    except Exception:
        pass


def _unique_email(prefix: str = "rbac") -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10]}@example.com"


async def _register_owner(
    client: httpx.AsyncClient,
    cleanup_emails: list[str],
    prefix: str = "owner",
    org_name: str = "RBAC Org",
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
            "organization_type": "MARKETING_AGENCY",
            "industry": "SaaS",
            "timezone": "UTC",
        },
    )
    assert org_res.status_code == 201, org_res.text
    return {
        "email": email,
        "user": data["user"],
        "organization": org_res.json(),
        "headers": headers,
    }


async def _provision_user(
    client: httpx.AsyncClient,
    cleanup_emails: list[str],
    *,
    org_id: str,
    actor_headers: dict,
    role: str,
    member_type: str | None = None,
    permission_keys: list[str] | None = None,
    template_id: str | None = None,
    prefix: str = "user",
) -> dict:
    email = _unique_email(prefix)
    cleanup_emails.append(email)
    payload: dict = {
        "full_name": f"{prefix.title()} User",
        "email": email,
        "password": TEST_PASSWORD,
        "confirm_password": TEST_PASSWORD,
        "role": role,
        "member_type": member_type,
    }
    if permission_keys is not None:
        payload["permission_keys"] = permission_keys
    if template_id is not None:
        payload["template_id"] = template_id

    prov_res = await client.post(
        f"/api/v1/organizations/{org_id}/members",
        headers=actor_headers,
        json=payload,
    )
    assert prov_res.status_code == 201, prov_res.text
    membership = prov_res.json()

    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": TEST_PASSWORD},
    )
    assert login_res.status_code == 200, login_res.text
    data = login_res.json()
    return {
        "email": email,
        "user": data["user"],
        "membership": membership,
        "headers": {"Authorization": f"Bearer {data['access_token']}"},
    }


@pytest.mark.anyio
async def test_catalog_and_template_seeding_idempotency(
    async_client: httpx.AsyncClient,
    cleanup_rbac_data: list[str],
) -> None:
    expected_keys = {p.key for p in PERMISSION_CATALOG}
    expected_categories = {p.category for p in PERMISSION_CATALOG}
    assert len(expected_keys) == len(PERMISSION_CATALOG)
    assert {
        "Analytics",
        "Approval Workflow",
        "Audit Logs",
        "Campaign Management",
        "Content Management",
        "Media Library",
        "Notifications",
        "Publishing and Scheduling",
        "Reports",
        "Social Accounts",
        "Team Management",
        "Workspace Management",
    } == expected_categories

    async with AsyncSessionLocal() as db:
        first = await seed_permissions_and_templates(db)
        second = await seed_permissions_and_templates(db)
        await db.commit()
        assert set(first.keys()) == expected_keys
        assert set(second.keys()) == expected_keys

    owner = await _register_owner(async_client, cleanup_rbac_data, prefix="seedowner")
    cat_res = await async_client.get("/api/v1/permissions/catalog", headers=owner["headers"])
    assert cat_res.status_code == 200
    returned_keys = {p["permission_key"] for p in cat_res.json()["permissions"]}
    assert returned_keys == expected_keys
    assert {
        "analytics.read",
        "analytics.organization.read",
        "reports.read",
        "reports.create",
        "posts.publish",
        "members.permissions.manage",
        "organization.update",
    }.issubset(returned_keys)
    assert len(cat_res.json()["categories"]) == len(expected_categories)

    tmpl_res = await async_client.get("/api/v1/permissions/templates", headers=owner["headers"])
    assert tmpl_res.status_code == 200
    slugs = {t["slug"] for t in tmpl_res.json()}
    assert {"admin", "content_creator", "marketing_team", "business_user"}.issubset(slugs)
    admin_tmpl = next(t for t in tmpl_res.json() if t["slug"] == "admin")
    assert "members.permissions.manage" not in admin_tmpl["permission_keys"]
    assert "posts.publish" not in admin_tmpl["permission_keys"]
    assert "social_accounts.disconnect" not in admin_tmpl["permission_keys"]


@pytest.mark.anyio
async def test_hierarchical_rbac_and_delegation_rules(
    async_client: httpx.AsyncClient,
    cleanup_rbac_data: list[str],
) -> None:
    owner = await _register_owner(async_client, cleanup_rbac_data, prefix="rbacowner")
    org_id = owner["organization"]["id"]

    # Owner provisions Admin 1 with members.view and members.permissions.manage, plus posts.view
    admin1 = await _provision_user(
        async_client,
        cleanup_rbac_data,
        org_id=org_id,
        actor_headers=owner["headers"],
        role="ADMIN",
        permission_keys=[
            "organization.view",
            "members.view",
            "members.permissions.manage",
            "posts.view",
            "audit.self.view",
        ],
        prefix="admin1",
    )
    # Owner provisions Admin 2 with default admin template (no members.permissions.manage)
    admin2 = await _provision_user(
        async_client,
        cleanup_rbac_data,
        org_id=org_id,
        actor_headers=owner["headers"],
        role="ADMIN",
        prefix="admin2",
    )
    # Owner provisions Member 1
    member1 = await _provision_user(
        async_client,
        cleanup_rbac_data,
        org_id=org_id,
        actor_headers=owner["headers"],
        role="MEMBER",
        member_type="CONTENT_CREATOR",
        prefix="member1",
    )

    owner_mem_res = await async_client.get(
        f"/api/v1/organizations/{org_id}/membership", headers=owner["headers"]
    )
    owner_mem_id = owner_mem_res.json()["id"]

    # 1. Owner has all catalog permissions inherently
    owner_eff = await async_client.get(
        f"/api/v1/organizations/{org_id}/permissions/me", headers=owner["headers"]
    )
    assert owner_eff.status_code == 200
    assert owner_eff.json()["is_owner"] is True
    assert set(owner_eff.json()["permissions"]) == {p.key for p in PERMISSION_CATALOG}

    # 2. Admin 1 cannot provision users (missing members.create)
    assert (
        await async_client.post(
            f"/api/v1/organizations/{org_id}/members",
            headers=admin1["headers"],
            json={
                "full_name": "Blocked User",
                "email": _unique_email("blocked"),
                "password": TEST_PASSWORD,
                "confirm_password": TEST_PASSWORD,
                "role": "MEMBER",
            },
        )
    ).status_code == 403

    # 3. Admin 1 cannot modify own permissions
    assert (
        await async_client.put(
            f"/api/v1/organizations/{org_id}/members/{admin1['membership']['id']}/permissions",
            headers=admin1["headers"],
            json={"permission_keys": ["members.invite"]},
        )
    ).status_code == 403

    # 4. Admin 1 cannot modify Owner or Admin 2 permissions
    assert (
        await async_client.put(
            f"/api/v1/organizations/{org_id}/members/{owner_mem_id}/permissions",
            headers=admin1["headers"],
            json={"permission_keys": ["organization.view"]},
        )
    ).status_code == 403
    assert (
        await async_client.put(
            f"/api/v1/organizations/{org_id}/members/{admin2['membership']['id']}/permissions",
            headers=admin1["headers"],
            json={"permission_keys": ["organization.view"]},
        )
    ).status_code == 403

    # 5. Admin 1 cannot grant permissions they do not possess (e.g. posts.create)
    assert (
        await async_client.put(
            f"/api/v1/organizations/{org_id}/members/{member1['membership']['id']}/permissions",
            headers=admin1["headers"],
            json={"permission_keys": ["posts.view", "posts.create"]},
        )
    ).status_code == 403

    # 6. Admin 1 CAN grant permissions within their own delegated authority (posts.view, audit.self.view)
    upd_ok = await async_client.put(
        f"/api/v1/organizations/{org_id}/members/{member1['membership']['id']}/permissions",
        headers=admin1["headers"],
        json={"permission_keys": ["organization.view", "posts.view", "audit.self.view"]},
    )
    assert upd_ok.status_code == 200
    assert set(upd_ok.json()["permissions"]) == {"organization.view", "posts.view", "audit.self.view"}

    # 7. Admin 2 (without members.permissions.manage) cannot update Member 1 permissions
    assert (
        await async_client.put(
            f"/api/v1/organizations/{org_id}/members/{member1['membership']['id']}/permissions",
            headers=admin2["headers"],
            json={"permission_keys": ["organization.view"]},
        )
    ).status_code == 403

    # 8. Even Owner cannot assign administrative capabilities to an ordinary Member
    assert (
        await async_client.put(
            f"/api/v1/organizations/{org_id}/members/{member1['membership']['id']}/permissions",
            headers=owner["headers"],
            json={"permission_keys": ["members.permissions.manage"]},
        )
    ).status_code == 403

    # 9. Unknown permission key is rejected
    assert (
        await async_client.put(
            f"/api/v1/organizations/{org_id}/members/{member1['membership']['id']}/permissions",
            headers=owner["headers"],
            json={"permission_keys": ["nonexistent.permission"]},
        )
    ).status_code == 400

    # 10. Member cannot manage permissions or list members
    assert (
        await async_client.get(
            f"/api/v1/organizations/{org_id}/members", headers=member1["headers"]
        )
    ).status_code == 403


@pytest.mark.anyio
async def test_direct_provisioning_security_and_multi_tenancy(
    async_client: httpx.AsyncClient,
    cleanup_rbac_data: list[str],
) -> None:
    owner_a = await _register_owner(async_client, cleanup_rbac_data, prefix="ownera", org_name="Org A")
    owner_b = await _register_owner(async_client, cleanup_rbac_data, prefix="ownerb", org_name="Org B")
    org_a_id = owner_a["organization"]["id"]
    org_b_id = owner_b["organization"]["id"]

    # Admin in Org A with members.create + members.permissions.manage + posts.view
    admin_a = await _provision_user(
        async_client,
        cleanup_rbac_data,
        org_id=org_a_id,
        actor_headers=owner_a["headers"],
        role="ADMIN",
        permission_keys=[
            "organization.view",
            "members.view",
            "members.create",
            "members.permissions.manage",
            "posts.view",
        ],
        prefix="admina",
    )

    # Admin A cannot provision an ADMIN
    assert (
        await async_client.post(
            f"/api/v1/organizations/{org_a_id}/members",
            headers=admin_a["headers"],
            json={
                "full_name": "Escalated Admin",
                "email": _unique_email("esc"),
                "password": TEST_PASSWORD,
                "confirm_password": TEST_PASSWORD,
                "role": "ADMIN",
            },
        )
    ).status_code == 403

    # Admin A cannot provision a Member with permissions outside Admin A's own authority
    assert (
        await async_client.post(
            f"/api/v1/organizations/{org_a_id}/members",
            headers=admin_a["headers"],
            json={
                "full_name": "Overprivileged Member",
                "email": _unique_email("overpriv"),
                "password": TEST_PASSWORD,
                "confirm_password": TEST_PASSWORD,
                "role": "MEMBER",
                "permission_keys": ["posts.create"],
            },
        )
    ).status_code == 403

    # Admin A provisions Member A within authority
    member_a = await _provision_user(
        async_client,
        cleanup_rbac_data,
        org_id=org_a_id,
        actor_headers=admin_a["headers"],
        role="MEMBER",
        member_type="CONTENT_CREATOR",
        permission_keys=["organization.view", "posts.view"],
        prefix="membera",
    )
    assert member_a["membership"]["role"] == "MEMBER"

    # Owner B can add existing Member A to Org B as ADMIN without changing their password
    add_existing = await async_client.post(
        f"/api/v1/organizations/{org_b_id}/members",
        headers=owner_b["headers"],
        json={
            "full_name": "Ignored Name",
            "email": member_a["email"],
            "role": "ADMIN",
        },
    )
    assert add_existing.status_code == 201
    assert add_existing.json()["role"] == "ADMIN"

    # Multi-tenancy: Owner B cannot access Org A's permissions or audit logs
    assert (
        await async_client.get(
            f"/api/v1/organizations/{org_a_id}/permissions/me", headers=owner_b["headers"]
        )
    ).status_code == 403
    assert (
        await async_client.get(
            f"/api/v1/organizations/{org_a_id}/audit-logs", headers=owner_b["headers"]
        )
    ).status_code == 403
    assert (
        await async_client.get(
            f"/api/v1/organizations/{org_b_id}/members/{admin_a['membership']['id']}/permissions",
            headers=owner_b["headers"],
        )
    ).status_code == 404

    # Legacy invitation endpoints are completely removed
    assert (
        await async_client.post(
            "/api/v1/invitations/validate",
            json={"token": "nonexistent-token-123456"},
        )
    ).status_code == 404


@pytest.mark.anyio
async def test_audit_log_visibility_and_sanitization(
    async_client: httpx.AsyncClient,
    cleanup_rbac_data: list[str],
) -> None:
    owner = await _register_owner(async_client, cleanup_rbac_data, prefix="auditowner")
    org_id = owner["organization"]["id"]

    # Admin with audit.members.view and audit.members.export
    admin = await _provision_user(
        async_client,
        cleanup_rbac_data,
        org_id=org_id,
        actor_headers=owner["headers"],
        role="ADMIN",
        permission_keys=[
            "organization.view",
            "members.view",
            "audit.members.view",
            "audit.members.export",
            "audit.self.view",
        ],
        prefix="auditadmin",
    )

    # Member with audit.self.view
    member = await _provision_user(
        async_client,
        cleanup_rbac_data,
        org_id=org_id,
        actor_headers=owner["headers"],
        role="MEMBER",
        member_type="BUSINESS_USER",
        prefix="auditmember",
    )

    # Trigger a Member denied attempt (member tries to view org members -> logs PERMISSION_DENIED as MEMBER)
    denied_res = await async_client.get(
        f"/api/v1/organizations/{org_id}/members", headers=member["headers"]
    )
    assert denied_res.status_code == 403

    # 1. Owner sees all events (including OWNER and ADMIN events)
    owner_logs = await async_client.get(
        f"/api/v1/organizations/{org_id}/audit-logs", headers=owner["headers"]
    )
    assert owner_logs.status_code == 200
    owner_roles = {item["actor_role_at_event"] for item in owner_logs.json()["items"]}
    assert "OWNER" in owner_roles
    assert "MEMBER" in owner_roles

    # 2. Admin sees ONLY MEMBER events, never OWNER or ADMIN events
    admin_logs = await async_client.get(
        f"/api/v1/organizations/{org_id}/audit-logs", headers=admin["headers"]
    )
    assert admin_logs.status_code == 200
    for item in admin_logs.json()["items"]:
        assert item["actor_role_at_event"] == "MEMBER"

    # Admin cannot fetch an Owner audit event by ID
    owner_event_id = next(
        item["id"]
        for item in owner_logs.json()["items"]
        if item["actor_role_at_event"] == "OWNER"
    )
    assert (
        await async_client.get(
            f"/api/v1/organizations/{org_id}/audit-logs/{owner_event_id}",
            headers=admin["headers"],
        )
    ).status_code == 403

    # 3. Member cannot view org audit logs or export, but CAN view their own via /audit-logs/me
    assert (
        await async_client.get(
            f"/api/v1/organizations/{org_id}/audit-logs", headers=member["headers"]
        )
    ).status_code == 403
    assert (
        await async_client.get(
            f"/api/v1/organizations/{org_id}/audit-logs/export", headers=member["headers"]
        )
    ).status_code == 403

    me_logs = await async_client.get(
        f"/api/v1/organizations/{org_id}/audit-logs/me", headers=member["headers"]
    )
    assert me_logs.status_code == 200
    assert me_logs.json()["total"] >= 1
    assert all(
        item["actor_user_id"] == member["user"]["id"] for item in me_logs.json()["items"]
    )

    # 4. CSV export works for Admin and only contains MEMBER events
    export_res = await async_client.get(
        f"/api/v1/organizations/{org_id}/audit-logs/export", headers=admin["headers"]
    )
    assert export_res.status_code == 200
    assert "text/csv" in export_res.headers["content-type"]
    assert "OWNER" not in export_res.text

    # 5. Audit logs are append-only (no PUT/PATCH/DELETE endpoints)
    assert (
        await async_client.delete(
            f"/api/v1/organizations/{org_id}/audit-logs/{owner_event_id}",
            headers=owner["headers"],
        )
    ).status_code == 405
