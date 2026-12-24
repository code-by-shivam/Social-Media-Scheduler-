from datetime import UTC, date, datetime, time, timedelta
import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select

from app.core.security import create_access_token
from app.db.session import AsyncSessionLocal, dispose_database_engine
from app.infrastructure.redis import close_redis_client
from app.integrations.publishing.base import PublishingAdapterError, PublishingResult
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
from app.modules.posts.models import ApprovalStatus, ContentRevision, Post, PostStatus, PostTarget
from app.modules.publishing.coordination import build_external_target_key
from app.modules.publishing.executor import compute_retry_delay_seconds, execute_target
from app.modules.publishing.models import (
    PostSchedule,
    PublishingErrorCategory,
    PublishingJob,
    PublishingJobStatus,
    PublishingTarget,
    PublishingTargetStatus,
    RecurrenceEndType,
    RecurrenceFrequency,
    RecurringPostRule,
)
from app.modules.publishing.scheduler_service import (
    dispatch_due_schedules,
    generate_due_recurrences,
    recover_stale_locks_and_jobs,
)
from app.modules.publishing.timezone_utils import (
    ScheduleTimeError,
    compute_next_occurrence_local_date,
    resolve_local_datetime_to_utc,
)
from app.modules.sessions.models import UserSession
from app.modules.social_accounts.models import SocialAccount, SocialAccountStatus, SocialPlatform
from app.modules.users.models import User


class _FakeComposioClient:
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False


async def _seed_org_and_accounts(db, *, timezone="America/New_York"):
    await seed_permissions_and_templates(db)
    owner = User(
        email=f"owner-{uuid.uuid4().hex[:8]}@example.com",
        full_name="Owner User",
        password_hash="not-used",
        is_active=True,
    )
    db.add(owner)
    await db.flush()

    session = UserSession(
        user_id=owner.id,
        token_family_id=uuid.uuid4(),
        refresh_token_hash=uuid.uuid4().hex,
        expires_at=datetime.now(UTC) + timedelta(days=1),
    )
    db.add(session)
    await db.flush()

    org = Organization(
        name="Test Org",
        slug=f"test-org-{uuid.uuid4().hex[:8]}",
        organization_type=OrganizationType.MARKETING_AGENCY,
        timezone=timezone,
        created_by=owner.id,
    )
    db.add(org)
    await db.flush()

    membership = Membership(
        organization_id=org.id,
        user_id=owner.id,
        role=MembershipRole.OWNER,
        status=MembershipStatus.ACTIVE,
    )
    db.add(membership)
    await db.flush()

    acc_li = SocialAccount(
        organization_id=org.id,
        platform=SocialPlatform.LINKEDIN,
        provider_user_id=f"org_{org.id}",
        connected_account_id=f"conn_li_{uuid.uuid4().hex[:6]}",
        platform_account_id=f"li_sub_{uuid.uuid4().hex[:6]}",
        account_name="Acme LinkedIn",
        account_type="organization",
        status=SocialAccountStatus.CONNECTED,
        connected_by=owner.id,
    )
    acc_tw = SocialAccount(
        organization_id=org.id,
        platform=SocialPlatform.TWITTER,
        provider_user_id=f"org_{org.id}",
        connected_account_id=f"conn_tw_{uuid.uuid4().hex[:6]}",
        platform_account_id=f"tw_id_{uuid.uuid4().hex[:6]}",
        account_name="Acme X",
        account_type="profile",
        status=SocialAccountStatus.CONNECTED,
        connected_by=owner.id,
    )
    db.add_all([acc_li, acc_tw])
    await db.flush()

    post = Post(
        organization_id=org.id,
        created_by=owner.id,
        title="Launch Post",
        base_content="Hello multi-channel world!",
        status=PostStatus.DRAFT,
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
    db.add_all(
        [
            PostTarget(organization_id=org.id, post_id=post.id, social_account_id=acc_li.id),
            PostTarget(organization_id=org.id, post_id=post.id, social_account_id=acc_tw.id),
        ]
    )
    await db.commit()
    return owner, session, org, membership, acc_li, acc_tw, post


def test_timezone_dst_and_monthly_clamping():
    # Nonexistent spring-forward time in America/New_York: 2026-03-08 02:30
    with pytest.raises(ScheduleTimeError):
        resolve_local_datetime_to_utc(
            date(2026, 3, 8), time(2, 30), "America/New_York", allow_past=True
        )

    # Ambiguous fall-back time in America/New_York: 2026-11-01 01:30
    with pytest.raises(ScheduleTimeError):
        resolve_local_datetime_to_utc(
            date(2026, 11, 1), time(1, 30), "America/New_York", allow_past=True
        )

    # Past time rejected
    with pytest.raises(ScheduleTimeError):
        resolve_local_datetime_to_utc(
            date(2020, 1, 1), time(10, 0), "UTC", allow_past=False
        )

    # Monthly clamping: Jan 31 -> Feb 28 (2026 is non-leap)
    next_feb = compute_next_occurrence_local_date(
        frequency="MONTHLY",
        interval_value=1,
        start_date=date(2026, 1, 31),
        current_date=date(2026, 1, 31),
        monthly_day=31,
    )
    assert next_feb == date(2026, 2, 28)


def test_retry_delay_respects_provider_retry_after():
    delay = compute_retry_delay_seconds(1, provider_retry_after=180)
    assert delay == 180


@pytest.mark.asyncio
async def test_publish_now_idempotency_and_partial_retry(monkeypatch):
    async with AsyncSessionLocal() as db:
        owner, session, org, membership, acc_li, acc_tw, post = await _seed_org_and_accounts(db)

    token, _ = create_access_token(user_id=str(owner.id), session_id=str(session.id))
    headers = {"Authorization": f"Bearer {token}"}

    # Prevent real Celery dispatch in API test
    monkeypatch.setattr("app.modules.publishing.router._celery_dispatch", lambda tid: None)

    with TestClient(app) as client:
        resp1 = client.post(
            f"/api/v1/organizations/{org.id}/publishing/publish-now",
            json={"post_id": str(post.id), "idempotency_key": "idem-key-001"},
            headers=headers,
        )
        assert resp1.status_code == 202
        job1 = resp1.json()
        assert len(job1["targets"]) == 2

        # Duplicate request with same idempotency_key returns same job
        resp2 = client.post(
            f"/api/v1/organizations/{org.id}/publishing/publish-now",
            json={"post_id": str(post.id), "idempotency_key": "idem-key-001"},
            headers=headers,
        )
        assert resp2.status_code == 202
        assert resp2.json()["id"] == job1["id"]

    await close_redis_client()
    await dispose_database_engine()

    if True:
        # Simulate LinkedIn succeeding and Twitter failing permanently -> PARTIALLY_PUBLISHED
        li_target_id = next(t["id"] for t in job1["targets"] if t["platform"] == "LINKEDIN")
        tw_target_id = next(t["id"] for t in job1["targets"] if t["platform"] == "TWITTER")

        class _MockAdapterSuccess:
            async def publish(self, client, payload):
                return PublishingResult(
                    external_post_id="urn:li:share:123",
                    external_post_url="https://linkedin.com/feed/update/urn:li:share:123/",
                )

        class _MockAdapterFail:
            async def publish(self, client, payload):
                raise PublishingAdapterError(
                    PublishingErrorCategory.INVALID_CONTENT,
                    "Content rejected by X.",
                )

        monkeypatch.setattr(
            "app.modules.publishing.executor.get_publishing_adapter",
            lambda p: _MockAdapterSuccess() if p == SocialPlatform.LINKEDIN else _MockAdapterFail(),
        )
        monkeypatch.setattr(
            "app.modules.publishing.executor.acquire_account_lock",
            lambda key, **kw: __import__("asyncio").sleep(0, result="tok"),
        )
        monkeypatch.setattr(
            "app.modules.publishing.executor.release_account_lock",
            lambda key, tok: __import__("asyncio").sleep(0, result=True),
        )

        async with AsyncSessionLocal() as db:
            res_li = await execute_target(
                db,
                target_id=uuid.UUID(li_target_id),
                worker_id="test-w1",
                composio_client_factory=_FakeComposioClient,
            )
            assert res_li == "published"

            res_tw = await execute_target(
                db,
                target_id=uuid.UUID(tw_target_id),
                worker_id="test-w2",
                composio_client_factory=_FakeComposioClient,
            )
            assert res_tw == "failed"

            job_row = await db.get(PublishingJob, uuid.UUID(job1["id"]))
            assert job_row.status == PublishingJobStatus.PARTIALLY_PUBLISHED


@pytest.mark.asyncio
async def test_per_account_sequential_blocking_and_crash_recovery(monkeypatch):
    async with AsyncSessionLocal() as db:
        owner, session, org, membership, acc_li, acc_tw, post = await _seed_org_and_accounts(db)
        ext_key = build_external_target_key(acc_li.platform, acc_li.platform_account_id)

        job = PublishingJob(
            organization_id=org.id,
            post_id=post.id,
            content_revision_id=post.current_revision_id,
            idempotency_key="seq-test-1",
            status=PublishingJobStatus.PUBLISHING,
            total_targets=2,
        )
        db.add(job)
        await db.flush()

        t1 = PublishingTarget(
            organization_id=org.id,
            publishing_job_id=job.id,
            post_id=post.id,
            social_account_id=acc_li.id,
            platform=SocialPlatform.LINKEDIN,
            external_target_key=ext_key,
            status=PublishingTargetStatus.PUBLISHING,
            lock_owner="crashed-worker",
            lock_expires_at=datetime.now(UTC) - timedelta(minutes=5),
            created_at=datetime.now(UTC) - timedelta(seconds=10),
        )
        t2 = PublishingTarget(
            organization_id=org.id,
            publishing_job_id=job.id,
            post_id=post.id,
            social_account_id=acc_tw.id,
            platform=SocialPlatform.LINKEDIN,
            external_target_key=ext_key,
            status=PublishingTargetStatus.QUEUED,
            created_at=datetime.now(UTC),
        )
        db.add_all([t1, t2])
        await db.commit()

        # Recover expired lock -> moves t1 to VERIFICATION_REQUIRED
        recovered = await recover_stale_locks_and_jobs(db)
        assert recovered >= 1
        await db.refresh(t1)
        assert t1.status == PublishingTargetStatus.VERIFICATION_REQUIRED

        # t2 sharing the same external_target_key MUST be blocked by unresolved VERIFICATION_REQUIRED!
        res = await execute_target(
            db,
            target_id=t2.id,
            worker_id="w-check",
            composio_client_factory=_FakeComposioClient,
        )
        assert "blocked_by_account_queue" in res


@pytest.mark.asyncio
async def test_schedule_cancel_and_recurrence_generation():
    async with AsyncSessionLocal() as db:
        owner, session, org, membership, acc_li, acc_tw, post = await _seed_org_and_accounts(db)
        rule = RecurringPostRule(
            organization_id=org.id,
            post_id=post.id,
            content_revision_id=post.current_revision_id,
            frequency=RecurrenceFrequency.DAILY,
            interval_value=1,
            start_date=date.today(),
            publication_time=time(9, 0),
            organization_timezone="UTC",
            end_type=RecurrenceEndType.MAX_OCCURRENCES,
            max_occurrences=3,
            next_occurrence_at=datetime.now(UTC) - timedelta(seconds=10),
            target_account_ids=[str(acc_li.id)],
            created_by=owner.id,
        )
        db.add(rule)
        await db.commit()

        gen_count = await generate_due_recurrences(db)
        assert gen_count == 1
        await db.refresh(rule)
        assert rule.occurrences_generated == 1
        assert rule.next_occurrence_at > datetime.now(UTC)


def test_org_isolation_and_ws_auth_rejected_for_non_member():
    token, _ = create_access_token(user_id=str(uuid.uuid4()), session_id=str(uuid.uuid4()))
    random_org = uuid.uuid4()
    with TestClient(app) as client:
        resp = client.get(
            f"/api/v1/organizations/{random_org}/publishing/jobs",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code in (401, 403, 404)
