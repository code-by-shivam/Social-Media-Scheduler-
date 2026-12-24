from datetime import UTC, date, datetime, timedelta
import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select

from app.core.security import create_access_token
from app.db.session import AsyncSessionLocal, dispose_database_engine
from app.infrastructure.redis import close_redis_client
from app.main import app
from app.modules.campaigns.models import Campaign, CampaignStatus
from app.modules.organizations.models import (
    MemberClassification,
    Membership,
    MembershipRole,
    MembershipStatus,
    Organization,
    OrganizationType,
)
from app.modules.permissions.catalog import seed_permissions_and_templates
from app.modules.permissions.models import MembershipPermission, Permission
from app.modules.posts.models import ApprovalStatus, ContentRevision, Post, PostStatus, PostTarget
from app.modules.publishing.coordination import build_external_target_key
from app.modules.publishing.executor import execute_target
from app.modules.publishing.models import (
    PostSchedule,
    PostScheduleStatus,
    PublishingJob,
    PublishingJobStatus,
    PublishingTarget,
    PublishingTargetStatus,
    PublishingTriggerType,
)
from app.modules.publishing.scheduler_service import sync_campaign_lifecycles
from app.modules.sessions.models import UserSession
from app.modules.social_accounts.models import SocialAccount, SocialAccountStatus, SocialPlatform
from app.modules.users.models import User


async def _seed_campaign_fixture(db):
    await seed_permissions_and_templates(db)
    owner = User(
        email=f"camp-owner-{uuid.uuid4().hex[:8]}@example.com",
        full_name="Camp Owner",
        password_hash="not-used",
        is_active=True,
    )
    member = User(
        email=f"camp-member-{uuid.uuid4().hex[:8]}@example.com",
        full_name="Camp Member",
        password_hash="not-used",
        is_active=True,
    )
    db.add_all([owner, member])
    await db.flush()

    s_owner = UserSession(
        user_id=owner.id,
        token_family_id=uuid.uuid4(),
        refresh_token_hash=uuid.uuid4().hex,
        expires_at=datetime.now(UTC) + timedelta(days=1),
    )
    s_member = UserSession(
        user_id=member.id,
        token_family_id=uuid.uuid4(),
        refresh_token_hash=uuid.uuid4().hex,
        expires_at=datetime.now(UTC) + timedelta(days=1),
    )
    db.add_all([s_owner, s_member])
    await db.flush()

    org = Organization(
        name="Camp Org",
        slug=f"camp-org-{uuid.uuid4().hex[:8]}",
        organization_type=OrganizationType.MARKETING_AGENCY,
        timezone="UTC",
        created_by=owner.id,
    )
    db.add(org)
    await db.flush()

    m_owner = Membership(
        organization_id=org.id,
        user_id=owner.id,
        role=MembershipRole.OWNER,
        status=MembershipStatus.ACTIVE,
    )
    m_member = Membership(
        organization_id=org.id,
        user_id=member.id,
        role=MembershipRole.MEMBER,
        member_type=MemberClassification.MARKETING_TEAM,
        status=MembershipStatus.ACTIVE,
    )
    db.add_all([m_owner, m_member])
    await db.flush()

    perm_view = (
        await db.execute(select(Permission).where(Permission.permission_key == "campaigns.view"))
    ).scalar_one()
    db.add(MembershipPermission(membership_id=m_member.id, permission_id=perm_view.id))

    acc = SocialAccount(
        organization_id=org.id,
        platform=SocialPlatform.LINKEDIN,
        provider_user_id=f"org_{org.id}",
        connected_account_id=f"conn_li_{uuid.uuid4().hex[:6]}",
        platform_account_id=f"li_{uuid.uuid4().hex[:6]}",
        account_name="Camp LinkedIn",
        account_type="organization",
        status=SocialAccountStatus.CONNECTED,
        connected_by=owner.id,
    )
    db.add(acc)
    await db.flush()

    post = Post(
        organization_id=org.id,
        created_by=owner.id,
        title="Campaign Post 1",
        base_content="Campaign launch post!",
        status=PostStatus.SCHEDULED,
        approval_status=ApprovalStatus.NOT_REQUIRED,
    )
    db.add(post)
    await db.flush()
    rev = ContentRevision(
        organization_id=org.id,
        post_id=post.id,
        revision_number=1,
        base_content=post.base_content,
        created_by=owner.id,
    )
    db.add(rev)
    await db.flush()
    post.current_revision_id = rev.id
    db.add(PostTarget(organization_id=org.id, post_id=post.id, social_account_id=acc.id))
    await db.commit()
    return owner, s_owner, member, s_member, org, m_member, acc, post, rev


@pytest.mark.asyncio
async def test_campaign_crud_single_post_association_pause_resume_and_archive():
    async with AsyncSessionLocal() as db:
        owner, s_owner, member, s_member, org, m_member, acc, post, rev = await _seed_campaign_fixture(db)

    owner_tok, _ = create_access_token(user_id=str(owner.id), session_id=str(s_owner.id))
    member_tok, _ = create_access_token(user_id=str(member.id), session_id=str(s_member.id))
    h_owner = {"Authorization": f"Bearer {owner_tok}"}
    h_member = {"Authorization": f"Bearer {member_tok}"}

    today = date.today()
    with TestClient(app) as client:
        # 1. Custom objective validation
        bad_custom = client.post(
            f"/api/v1/organizations/{org.id}/campaigns",
            json={
                "name": "Bad Custom",
                "objective": "CUSTOM",
                "start_date": str(today),
                "end_date": str(today + timedelta(days=10)),
            },
            headers=h_owner,
        )
        assert bad_custom.status_code == 422

        # 2. Create two campaigns
        r1 = client.post(
            f"/api/v1/organizations/{org.id}/campaigns",
            json={
                "name": "Q1 Product Launch",
                "objective": "PRODUCT_LAUNCH",
                "start_date": str(today),
                "end_date": str(today + timedelta(days=14)),
                "social_account_ids": [str(acc.id)],
            },
            headers=h_owner,
        )
        assert r1.status_code == 201
        c1 = r1.json()
        assert c1["status"] == "ACTIVE"

        r2 = client.post(
            f"/api/v1/organizations/{org.id}/campaigns",
            json={
                "name": "Q2 Brand Push",
                "objective": "CUSTOM",
                "custom_objective": "Partner Co-Marketing",
                "start_date": str(today + timedelta(days=20)),
                "end_date": str(today + timedelta(days=30)),
            },
            headers=h_owner,
        )
        assert r2.status_code == 201
        c2 = r2.json()
        assert c2["status"] == "PLANNED"

        # 3. Unassigned member gets 403 on c1, then 200 after assignment
        assert client.get(f"/api/v1/organizations/{org.id}/campaigns/{c1['id']}", headers=h_member).status_code == 403
        r_assign = client.post(
            f"/api/v1/organizations/{org.id}/campaigns/{c1['id']}/members",
            json={"membership_ids": [str(m_member.id)]},
            headers=h_owner,
        )
        assert r_assign.status_code == 200
        assert client.get(f"/api/v1/organizations/{org.id}/campaigns/{c1['id']}", headers=h_member).status_code == 200

        # 4. Associate post with c1; attempting to associate with c2 fails with 409 (no silent transfer)
        assert (
            client.post(
                f"/api/v1/organizations/{org.id}/campaigns/{c1['id']}/posts",
                json={"post_ids": [str(post.id)]},
                headers=h_owner,
            ).status_code
            == 200
        )
        assert (
            client.post(
                f"/api/v1/organizations/{org.id}/campaigns/{c2['id']}/posts",
                json={"post_ids": [str(post.id)]},
                headers=h_owner,
            ).status_code
            == 409
        )

    await close_redis_client()
    await dispose_database_engine()

    # 5. Schedule a job on post, pause campaign, verify worker holds it, archive blocked while held, then resume
    async with AsyncSessionLocal() as db:
        job = PublishingJob(
            organization_id=org.id,
            post_id=post.id,
            content_revision_id=rev.id,
            idempotency_key=f"camp-hold-{uuid.uuid4().hex[:6]}",
            trigger_type=PublishingTriggerType.SCHEDULED,
            status=PublishingJobStatus.SCHEDULED,
            total_targets=1,
            scheduled_for=datetime.now(UTC) + timedelta(hours=2),
            organization_timezone="UTC",
            created_by=owner.id,
        )
        db.add(job)
        await db.flush()
        target = PublishingTarget(
            organization_id=org.id,
            publishing_job_id=job.id,
            post_id=post.id,
            social_account_id=acc.id,
            platform=SocialPlatform.LINKEDIN,
            external_target_key=build_external_target_key(acc.platform, acc.platform_account_id),
            status=PublishingTargetStatus.QUEUED,
        )
        db.add(target)
        await db.commit()
        target_id = target.id
        job_id = job.id

    with TestClient(app) as client:
        # Pause campaign
        r_pause = client.post(
            f"/api/v1/organizations/{org.id}/campaigns/{c1['id']}/pause",
            headers=h_owner,
        )
        assert r_pause.status_code == 200
        assert r_pause.json()["status"] == "PAUSED"

        # Archive blocked while pending job exists
        r_arch_blocked = client.post(
            f"/api/v1/organizations/{org.id}/campaigns/{c1['id']}/archive",
            headers=h_owner,
        )
        assert r_arch_blocked.status_code == 409

    await close_redis_client()
    await dispose_database_engine()

    # Worker execution must hold the target instead of publishing or failing
    async with AsyncSessionLocal() as db:
        res = await execute_target(db, target_id=target_id, worker_id="w-camp-test")
        assert res == "held_by_campaign"

    # Resume campaign & cancel job, then archive succeeds
    with TestClient(app) as client:
        r_resume = client.post(
            f"/api/v1/organizations/{org.id}/campaigns/{c1['id']}/resume",
            json={"missed_policy": "return_to_draft"},
            headers=h_owner,
        )
        assert r_resume.status_code == 200
        assert r_resume.json()["status"] == "ACTIVE"

        client.post(
            f"/api/v1/organizations/{org.id}/publishing/jobs/{job_id}/cancel",
            headers=h_owner,
        )
        r_arch = client.post(
            f"/api/v1/organizations/{org.id}/campaigns/{c1['id']}/archive",
            headers=h_owner,
        )
        assert r_arch.status_code == 200
        assert r_arch.json()["status"] == "ARCHIVED"

    await close_redis_client()
    await dispose_database_engine()


@pytest.mark.asyncio
async def test_celery_beat_lifecycle_sync_never_activates_draft_or_paused():
    async with AsyncSessionLocal() as db:
        owner, _, _, _, org, _, _, _, _ = await _seed_campaign_fixture(db)
        today = date.today()
        c_planned = Campaign(
            organization_id=org.id,
            name="Planned Ready",
            start_date=today,
            end_date=today + timedelta(days=5),
            timezone="UTC",
            status=CampaignStatus.PLANNED,
            created_by=owner.id,
        )
        c_draft = Campaign(
            organization_id=org.id,
            name="Still Draft",
            start_date=today,
            end_date=today + timedelta(days=5),
            timezone="UTC",
            status=CampaignStatus.DRAFT,
            created_by=owner.id,
        )
        c_ended = Campaign(
            organization_id=org.id,
            name="Ended Active",
            start_date=today - timedelta(days=10),
            end_date=today - timedelta(days=1),
            timezone="UTC",
            status=CampaignStatus.ACTIVE,
            created_by=owner.id,
        )
        db.add_all([c_planned, c_draft, c_ended])
        await db.commit()

        await sync_campaign_lifecycles(db)
        await db.refresh(c_planned)
        await db.refresh(c_draft)
        await db.refresh(c_ended)
        assert c_planned.status == CampaignStatus.ACTIVE
        assert c_draft.status == CampaignStatus.DRAFT
        assert c_ended.status == CampaignStatus.COMPLETED
