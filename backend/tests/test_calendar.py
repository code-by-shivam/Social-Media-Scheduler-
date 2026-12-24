from datetime import UTC, date, datetime, time, timedelta
import uuid

from fastapi.testclient import TestClient
import pytest

from app.core.security import create_access_token
from app.db.session import AsyncSessionLocal, dispose_database_engine
from app.infrastructure.redis import close_redis_client
from app.main import app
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
from app.modules.publishing.models import (
    PostSchedule,
    PostScheduleStatus,
    PublishingJob,
    PublishingJobStatus,
    PublishingTarget,
    PublishingTargetStatus,
    PublishingTriggerType,
    RecurrenceEndType,
    RecurrenceFrequency,
    RecurringPostRule,
)
from app.modules.sessions.models import UserSession
from app.modules.social_accounts.models import (
    SocialAccount,
    SocialAccountAssignment,
    SocialAccountStatus,
    SocialPlatform,
)
from app.modules.users.models import User
from sqlalchemy import select


async def _seed_calendar_fixture(db):
    await seed_permissions_and_templates(db)
    owner = User(
        email=f"cal-owner-{uuid.uuid4().hex[:8]}@example.com",
        full_name="Calendar Owner",
        password_hash="not-used",
        is_active=True,
    )
    member = User(
        email=f"cal-member-{uuid.uuid4().hex[:8]}@example.com",
        full_name="Calendar Member",
        password_hash="not-used",
        is_active=True,
    )
    db.add_all([owner, member])
    await db.flush()

    owner_session = UserSession(
        user_id=owner.id,
        token_family_id=uuid.uuid4(),
        refresh_token_hash=uuid.uuid4().hex,
        expires_at=datetime.now(UTC) + timedelta(days=1),
    )
    member_session = UserSession(
        user_id=member.id,
        token_family_id=uuid.uuid4(),
        refresh_token_hash=uuid.uuid4().hex,
        expires_at=datetime.now(UTC) + timedelta(days=1),
    )
    db.add_all([owner_session, member_session])
    await db.flush()

    org = Organization(
        name="Calendar Org",
        slug=f"cal-org-{uuid.uuid4().hex[:8]}",
        organization_type=OrganizationType.MARKETING_AGENCY,
        timezone="America/New_York",
        created_by=owner.id,
    )
    db.add(org)
    await db.flush()

    owner_m = Membership(
        organization_id=org.id,
        user_id=owner.id,
        role=MembershipRole.OWNER,
        status=MembershipStatus.ACTIVE,
    )
    member_m = Membership(
        organization_id=org.id,
        user_id=member.id,
        role=MembershipRole.MEMBER,
        member_type=MemberClassification.CONTENT_CREATOR,
        status=MembershipStatus.ACTIVE,
    )
    db.add_all([owner_m, member_m])
    await db.flush()

    # Grant posts.view to member
    perm_view = (
        await db.execute(select(Permission).where(Permission.permission_key == "posts.view"))
    ).scalar_one()
    db.add(MembershipPermission(membership_id=member_m.id, permission_id=perm_view.id))

    acc_li = SocialAccount(
        organization_id=org.id,
        platform=SocialPlatform.LINKEDIN,
        provider_user_id=f"org_{org.id}",
        connected_account_id=f"conn_li_{uuid.uuid4().hex[:6]}",
        platform_account_id=f"li_{uuid.uuid4().hex[:6]}",
        account_name="Cal LinkedIn",
        account_type="organization",
        status=SocialAccountStatus.CONNECTED,
        connected_by=owner.id,
    )
    acc_ig = SocialAccount(
        organization_id=org.id,
        platform=SocialPlatform.INSTAGRAM,
        provider_user_id=f"org_{org.id}",
        connected_account_id=f"conn_ig_{uuid.uuid4().hex[:6]}",
        platform_account_id=f"ig_{uuid.uuid4().hex[:6]}",
        account_name="Cal Instagram",
        account_type="business_account",
        status=SocialAccountStatus.CONNECTED,
        connected_by=owner.id,
    )
    db.add_all([acc_li, acc_ig])
    await db.flush()

    # Assign only LinkedIn to member (Instagram remains hidden from member)
    db.add(
        SocialAccountAssignment(
            organization_id=org.id,
            social_account_id=acc_li.id,
            membership_id=member_m.id,
            assigned_by=owner.id,
        )
    )

    scheduled_utc = datetime.now(UTC) + timedelta(days=2)
    post = Post(
        organization_id=org.id,
        created_by=owner.id,
        title="Multi-Channel Announcement",
        base_content="Big launch coming soon!",
        status=PostStatus.SCHEDULED,
        approval_status=ApprovalStatus.NOT_REQUIRED,
    )
    draft_post = Post(
        organization_id=org.id,
        created_by=owner.id,
        title="Unscheduled Idea",
        base_content="Draft content without date",
        status=PostStatus.DRAFT,
        approval_status=ApprovalStatus.NOT_REQUIRED,
    )
    db.add_all([post, draft_post])
    await db.flush()

    rev = ContentRevision(
        organization_id=org.id,
        post_id=post.id,
        revision_number=1,
        base_content=post.base_content,
        created_by=owner.id,
    )
    rev_draft = ContentRevision(
        organization_id=org.id,
        post_id=draft_post.id,
        revision_number=1,
        base_content=draft_post.base_content,
        created_by=owner.id,
    )
    db.add_all([rev, rev_draft])
    await db.flush()
    post.current_revision_id = rev.id
    draft_post.current_revision_id = rev_draft.id

    db.add_all(
        [
            PostTarget(organization_id=org.id, post_id=post.id, social_account_id=acc_li.id),
            PostTarget(organization_id=org.id, post_id=post.id, social_account_id=acc_ig.id),
            PostTarget(organization_id=org.id, post_id=draft_post.id, social_account_id=acc_li.id),
        ]
    )

    job = PublishingJob(
        organization_id=org.id,
        post_id=post.id,
        content_revision_id=rev.id,
        idempotency_key=f"cal-job-{uuid.uuid4().hex[:8]}",
        trigger_type=PublishingTriggerType.SCHEDULED,
        status=PublishingJobStatus.SCHEDULED,
        total_targets=2,
        created_by=owner.id,
        scheduled_for=scheduled_utc,
        organization_timezone="America/New_York",
    )
    db.add(job)
    await db.flush()

    db.add_all(
        [
            PublishingTarget(
                organization_id=org.id,
                publishing_job_id=job.id,
                post_id=post.id,
                social_account_id=acc_li.id,
                platform=SocialPlatform.LINKEDIN,
                external_target_key=build_external_target_key(acc_li.platform, acc_li.platform_account_id),
                status=PublishingTargetStatus.SCHEDULED,
            ),
            PublishingTarget(
                organization_id=org.id,
                publishing_job_id=job.id,
                post_id=post.id,
                social_account_id=acc_ig.id,
                platform=SocialPlatform.INSTAGRAM,
                external_target_key=build_external_target_key(acc_ig.platform, acc_ig.platform_account_id),
                status=PublishingTargetStatus.SCHEDULED,
            ),
        ]
    )

    # Recurring rule for preview occurrence check
    rule = RecurringPostRule(
        organization_id=org.id,
        post_id=post.id,
        content_revision_id=rev.id,
        frequency=RecurrenceFrequency.WEEKLY,
        interval_value=1,
        weekdays=[0],
        start_date=date.today() + timedelta(days=3),
        publication_time=time(10, 0),
        organization_timezone="America/New_York",
        end_type=RecurrenceEndType.MAX_OCCURRENCES,
        max_occurrences=3,
        next_occurrence_at=datetime.now(UTC) + timedelta(days=3),
        target_account_ids=[str(acc_li.id)],
        created_by=owner.id,
    )
    db.add(rule)
    await db.commit()
    return owner, owner_session, member, member_session, org, acc_li, acc_ig, post, draft_post, job


@pytest.mark.asyncio
async def test_calendar_events_rbac_unscheduled_and_conflicts():
    async with AsyncSessionLocal() as db:
        (
            owner,
            owner_session,
            member,
            member_session,
            org,
            acc_li,
            acc_ig,
            post,
            draft_post,
            job,
        ) = await _seed_calendar_fixture(db)

    owner_token, _ = create_access_token(user_id=str(owner.id), session_id=str(owner_session.id))
    member_token, _ = create_access_token(user_id=str(member.id), session_id=str(member_session.id))

    start = (datetime.now(UTC) - timedelta(days=1)).isoformat()
    end = (datetime.now(UTC) + timedelta(days=14)).isoformat()

    with TestClient(app) as client:
        # 1. Owner sees both LinkedIn and Instagram targets grouped into 1 job event + recurring previews
        r_owner = client.get(
            f"/api/v1/organizations/{org.id}/calendar/events",
            params={"start": start, "end": end},
            headers={"Authorization": f"Bearer {owner_token}"},
        )
        assert r_owner.status_code == 200
        data_owner = r_owner.json()
        job_events = [e for e in data_owner["events"] if e["job_id"] == str(job.id)]
        assert len(job_events) == 1
        assert job_events[0]["target_count"] == 2
        preview_events = [e for e in data_owner["events"] if e["is_preview"]]
        assert len(preview_events) >= 1

        # 2. Member only sees assigned LinkedIn target (target_count == 1, Instagram hidden)
        r_member = client.get(
            f"/api/v1/organizations/{org.id}/calendar/events",
            params={"start": start, "end": end},
            headers={"Authorization": f"Bearer {member_token}"},
        )
        assert r_member.status_code == 200
        member_job_events = [e for e in r_member.json()["events"] if e["job_id"] == str(job.id)]
        assert len(member_job_events) == 1
        assert member_job_events[0]["target_count"] == 1
        assert member_job_events[0]["platforms"] == ["LINKEDIN"]

        # 3. Unscheduled drafts excludes scheduled post
        r_drafts = client.get(
            f"/api/v1/organizations/{org.id}/calendar/unscheduled",
            headers={"Authorization": f"Bearer {owner_token}"},
        )
        assert r_drafts.status_code == 200
        draft_ids = [d["post_id"] for d in r_drafts.json()["items"]]
        assert str(draft_post.id) in draft_ids
        assert str(post.id) not in draft_ids

        # 4. Conflict detection finds existing job at same time, excludes when exclude_job_id is passed
        local_dt = job.scheduled_for.astimezone(__import__("zoneinfo").ZoneInfo("America/New_York"))
        r_conf = client.post(
            f"/api/v1/organizations/{org.id}/calendar/check-conflicts",
            json={
                "social_account_ids": [str(acc_li.id)],
                "scheduled_date": local_dt.strftime("%Y-%m-%d"),
                "scheduled_time": local_dt.strftime("%H:%M"),
            },
            headers={"Authorization": f"Bearer {owner_token}"},
        )
        assert r_conf.status_code == 200
        assert r_conf.json()["has_conflicts"] is True
        assert r_conf.json()["overlapping_count"] == 1

        r_conf_excl = client.post(
            f"/api/v1/organizations/{org.id}/calendar/check-conflicts",
            json={
                "social_account_ids": [str(acc_li.id)],
                "scheduled_date": local_dt.strftime("%Y-%m-%d"),
                "scheduled_time": local_dt.strftime("%H:%M"),
                "exclude_job_id": str(job.id),
            },
            headers={"Authorization": f"Bearer {owner_token}"},
        )
        assert r_conf_excl.status_code == 200
        assert r_conf_excl.json()["has_conflicts"] is False

        # 5. Bounded range > 93 days rejected
        too_far = (datetime.now(UTC) + timedelta(days=120)).isoformat()
        r_bad = client.get(
            f"/api/v1/organizations/{org.id}/calendar/events",
            params={"start": start, "end": too_far},
            headers={"Authorization": f"Bearer {owner_token}"},
        )
        assert r_bad.status_code == 422

    await close_redis_client()
    await dispose_database_engine()
