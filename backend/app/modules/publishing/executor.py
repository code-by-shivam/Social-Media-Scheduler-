from datetime import UTC, datetime, timedelta
import logging
import random
from typing import Any
import uuid

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.integrations.composio.client import get_composio_client
from app.integrations.publishing.adapters import get_publishing_adapter
from app.integrations.publishing.base import (
    MediaItem,
    PublishingAdapterError,
    PublishingPayload,
)
from app.modules.audit.service import (
    AuditOutcome,
    OrganizationAuditEventType,
    log_organization_event,
)
from app.modules.campaigns.models import Campaign, CampaignStatus
from app.modules.organizations.models import Membership, MembershipRole, MembershipStatus
from app.modules.permissions.service import get_effective_permissions
from app.modules.posts.models import Post, PostStatus
from app.modules.publishing.coordination import (
    acquire_account_lock,
    release_account_lock,
)
from app.modules.notifications.models import (
    NotificationCategory,
    NotificationSeverity,
    NotificationType,
)
from app.modules.notifications.recipients import resolve_publishing_recipients
from app.modules.notifications.triggers import notify_safely
from app.modules.publishing.events import emit_publishing_event
from app.modules.publishing.models import (
    OutboxStatus,
    PublishingAttempt,
    PublishingAttemptStatus,
    PublishingErrorCategory,
    PublishingJob,
    PublishingJobStatus,
    PublishingOutbox,
    PublishingTarget,
    PublishingTargetStatus,
)
from app.modules.publishing.rate_limiter import (
    check_publishing_rate_limits,
    set_provider_cooldown,
)
from app.modules.social_accounts.models import (
    SocialAccount,
    SocialAccountAssignment,
    SocialAccountStatus,
)

logger = logging.getLogger(__name__)


def compute_job_status(targets: list[PublishingTarget]) -> tuple[PublishingJobStatus, int, int]:
    """Derive overall PublishingJobStatus, completed count, and failed count from target statuses."""
    if not targets:
        return PublishingJobStatus.FAILED, 0, 0

    statuses = [t.status for t in targets]
    completed = sum(1 for s in statuses if s == PublishingTargetStatus.PUBLISHED)
    failed = sum(1 for s in statuses if s == PublishingTargetStatus.FAILED)
    cancelled = sum(1 for s in statuses if s == PublishingTargetStatus.CANCELLED)
    verif = sum(1 for s in statuses if s == PublishingTargetStatus.VERIFICATION_REQUIRED)
    publishing = sum(1 for s in statuses if s == PublishingTargetStatus.PUBLISHING)
    retry_sched = sum(1 for s in statuses if s == PublishingTargetStatus.RETRY_SCHEDULED)
    queued = sum(1 for s in statuses if s == PublishingTargetStatus.QUEUED)
    scheduled = sum(1 for s in statuses if s == PublishingTargetStatus.SCHEDULED)

    total = len(targets)
    if completed == total:
        return PublishingJobStatus.PUBLISHED, completed, failed
    if cancelled == total:
        return PublishingJobStatus.CANCELLED, completed, failed
    if publishing > 0 or queued > 0:
        return PublishingJobStatus.PUBLISHING, completed, failed
    if retry_sched > 0:
        return PublishingJobStatus.RETRY_SCHEDULED, completed, failed
    if scheduled == total:
        return PublishingJobStatus.SCHEDULED, completed, failed
    if verif > 0 and completed == 0:
        return PublishingJobStatus.VERIFICATION_REQUIRED, completed, failed
    if completed > 0 and (failed > 0 or verif > 0 or cancelled > 0):
        return PublishingJobStatus.PARTIALLY_PUBLISHED, completed, failed
    if failed + cancelled == total and failed > 0:
        return PublishingJobStatus.FAILED, completed, failed
    return PublishingJobStatus.QUEUED, completed, failed


def sync_post_status_from_job(post: Post | None, job_status: PublishingJobStatus) -> None:
    """Update Post.status to reflect the latest authoritative job status."""
    if post is None:
        return
    mapping = {
        PublishingJobStatus.SCHEDULED: PostStatus.SCHEDULED,
        PublishingJobStatus.QUEUED: PostStatus.PUBLISHING,
        PublishingJobStatus.PUBLISHING: PostStatus.PUBLISHING,
        PublishingJobStatus.RETRY_SCHEDULED: PostStatus.PUBLISHING,
        PublishingJobStatus.PUBLISHED: PostStatus.PUBLISHED,
        PublishingJobStatus.PARTIALLY_PUBLISHED: PostStatus.PARTIALLY_PUBLISHED,
        PublishingJobStatus.FAILED: PostStatus.FAILED,
        PublishingJobStatus.CANCELLED: PostStatus.CANCELLED,
        PublishingJobStatus.VERIFICATION_REQUIRED: PostStatus.PARTIALLY_PUBLISHED,
    }
    if job_status in mapping:
        post.status = mapping[job_status]


def compute_retry_delay_seconds(
    attempt_count: int,
    provider_retry_after: int | None = None,
) -> int:
    """Compute exponential backoff with ±15% jitter, respecting provider Retry-After."""
    settings = get_settings()
    delays = settings.publishing_retry_delays
    idx = min(max(attempt_count - 1, 0), len(delays) - 1)
    base = delays[idx]
    jitter = random.uniform(0.85, 1.15)
    computed = max(int(round(base * jitter)), 1)
    if provider_retry_after is not None and provider_retry_after > computed:
        return int(provider_retry_after)
    return computed


async def _recompute_job_and_post(db: AsyncSession, job: PublishingJob) -> PublishingJobStatus:
    targets = (
        await db.execute(
            select(PublishingTarget).where(PublishingTarget.publishing_job_id == job.id)
        )
    ).scalars().all()
    new_status, completed, failed = compute_job_status(list(targets))
    job.status = new_status
    job.completed_targets = completed
    job.failed_targets = failed
    if new_status in (
        PublishingJobStatus.PUBLISHED,
        PublishingJobStatus.PARTIALLY_PUBLISHED,
        PublishingJobStatus.FAILED,
        PublishingJobStatus.CANCELLED,
        PublishingJobStatus.VERIFICATION_REQUIRED,
    ):
        job.completed_at = job.completed_at or datetime.now(UTC)

    post = await db.get(Post, job.post_id)
    sync_post_status_from_job(post, new_status)
    return new_status


async def _verify_actor_still_authorized(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    social_account_id: uuid.UUID,
) -> tuple[bool, str | None]:
    """Re-verify membership, publishing permissions, and social account assignment before execution."""
    if actor_user_id is None:
        return True, None

    membership = (
        await db.execute(
            select(Membership).where(
                Membership.organization_id == organization_id,
                Membership.user_id == actor_user_id,
                Membership.status == MembershipStatus.ACTIVE,
            )
        )
    ).scalar_one_or_none()
    if membership is None:
        return False, "Initiating user is no longer an active member of this organization."

    if membership.role == MembershipRole.OWNER:
        return True, None

    perms = await get_effective_permissions(db, membership)
    if not any(p in perms for p in ("posts.publish", "posts.schedule", "posts.retry")):
        return False, "Initiating user no longer has publishing permissions."

    if membership.role == MembershipRole.MEMBER:
        assigned = (
            await db.execute(
                select(SocialAccountAssignment).where(
                    SocialAccountAssignment.social_account_id == social_account_id,
                    SocialAccountAssignment.membership_id == membership.id,
                )
            )
        ).scalar_one_or_none()
        if assigned is None:
            return False, "Initiating member no longer has access to this social account."

    return True, None


async def _enqueue_next_account_target(
    db: AsyncSession,
    *,
    external_target_key: str,
    exclude_target_id: uuid.UUID,
) -> None:
    """Enqueue an outbox dispatch for the next eligible QUEUED target on the same account."""
    now = datetime.now(UTC)
    next_target = (
        await db.execute(
            select(PublishingTarget)
            .where(
                PublishingTarget.external_target_key == external_target_key,
                PublishingTarget.id != exclude_target_id,
                PublishingTarget.status == PublishingTargetStatus.QUEUED,
            )
            .order_by(PublishingTarget.created_at.asc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if next_target is not None:
        db.add(
            PublishingOutbox(
                organization_id=next_target.organization_id,
                aggregate_type="publishing_target",
                aggregate_id=next_target.id,
                event_type="dispatch_target",
                payload={"target_id": str(next_target.id), "job_id": str(next_target.publishing_job_id)},
                status=OutboxStatus.PENDING,
                available_at=now,
            )
        )


async def execute_target(
    db: AsyncSession,
    *,
    target_id: uuid.UUID,
    worker_id: str,
    composio_client_factory: Any = get_composio_client,
) -> str:
    """Execute a single PublishingTarget with strict per-account sequential coordination."""
    now = datetime.now(UTC)
    target = await db.get(PublishingTarget, target_id)
    if target is None:
        return "not_found"

    if target.status in (
        PublishingTargetStatus.PUBLISHED,
        PublishingTargetStatus.CANCELLED,
        PublishingTargetStatus.FAILED,
        PublishingTargetStatus.VERIFICATION_REQUIRED,
    ):
        return f"skipped_{target.status.value.lower()}"

    if target.status == PublishingTargetStatus.RETRY_SCHEDULED and target.next_retry_at:
        if target.next_retry_at > now:
            return "deferred_retry_not_due"

    job = await db.get(PublishingJob, target.publishing_job_id)
    if job is None or job.status == PublishingJobStatus.CANCELLED:
        target.status = PublishingTargetStatus.CANCELLED
        await _recompute_job_and_post(db, job) if job else None
        await db.commit()
        return "cancelled"

    if job.is_held_by_campaign:
        return "held_by_campaign"
    post_obj = await db.get(Post, job.post_id)
    if post_obj and post_obj.campaign_id:
        camp = await db.get(Campaign, post_obj.campaign_id)
        if camp and camp.status in (CampaignStatus.PAUSED, CampaignStatus.ARCHIVED):
            return "held_by_campaign"

    # Check account-level blockers: active PUBLISHING, unresolved VERIFICATION_REQUIRED,
    # or an earlier QUEUED / RETRY_SCHEDULED item in this account's FIFO queue.
    blocker = (
        await db.execute(
            select(PublishingTarget.id, PublishingTarget.status)
            .where(
                PublishingTarget.external_target_key == target.external_target_key,
                PublishingTarget.id != target.id,
                or_(
                    and_(
                        PublishingTarget.status == PublishingTargetStatus.PUBLISHING,
                        or_(
                            PublishingTarget.lock_expires_at.is_(None),
                            PublishingTarget.lock_expires_at > now,
                        ),
                    ),
                    PublishingTarget.status == PublishingTargetStatus.VERIFICATION_REQUIRED,
                    and_(
                        PublishingTarget.status.in_(
                            [
                                PublishingTargetStatus.QUEUED,
                                PublishingTargetStatus.RETRY_SCHEDULED,
                            ]
                        ),
                        PublishingTarget.created_at < target.created_at,
                    ),
                ),
            )
            .limit(1)
        )
    ).first()
    if blocker is not None:
        if target.status == PublishingTargetStatus.RETRY_SCHEDULED:
            target.status = PublishingTargetStatus.QUEUED
            await db.commit()
        return f"blocked_by_account_queue_{blocker[1].value.lower()}"

    # Acquire distributed Redis lease for this external account
    lock_token = await acquire_account_lock(target.external_target_key)
    if lock_token is None:
        return "deferred_account_lock_busy"

    try:
        # Re-check cancellation, campaign hold & authorization immediately before external API call
        await db.refresh(target)
        await db.refresh(job)
        if job.is_held_by_campaign:
            return "held_by_campaign"
        if job.status == PublishingJobStatus.CANCELLED or target.status == PublishingTargetStatus.CANCELLED:
            target.status = PublishingTargetStatus.CANCELLED
            db.add(
                PublishingAttempt(
                    organization_id=target.organization_id,
                    publishing_job_id=job.id,
                    publishing_target_id=target.id,
                    attempt_number=target.attempt_count + 1,
                    worker_id=worker_id,
                    correlation_id=uuid.uuid4().hex,
                    provider_idempotency_key=f"{target.id}:{target.attempt_count + 1}",
                    status=PublishingAttemptStatus.CANCELLED_BEFORE_SEND,
                    error_category=PublishingErrorCategory.CANCELLED,
                    sanitized_error_message="Publication cancelled before external API transmission.",
                    completed_at=datetime.now(UTC),
                )
            )
            await _recompute_job_and_post(db, job)
            await db.commit()
            return "cancelled_before_send"

        auth_ok, auth_reason = await _verify_actor_still_authorized(
            db,
            organization_id=target.organization_id,
            actor_user_id=job.created_by,
            social_account_id=target.social_account_id,
        )
        if not auth_ok:
            target.status = PublishingTargetStatus.FAILED
            target.error_category = PublishingErrorCategory.PERMISSION_DENIED
            target.sanitized_error_message = auth_reason
            target.completed_at = datetime.now(UTC)
            new_job_status = await _recompute_job_and_post(db, job)
            await log_organization_event(
                db,
                organization_id=target.organization_id,
                actor_user_id=job.created_by,
                action=OrganizationAuditEventType.PUBLISHING_FAILED,
                resource_type="publishing_target",
                resource_id=str(target.id),
                outcome=AuditOutcome.DENIED,
                metadata={"reason": auth_reason, "platform": target.platform.value},
            )
            await _enqueue_next_account_target(
                db, external_target_key=target.external_target_key, exclude_target_id=target.id
            )
            await db.commit()
            recipients = await resolve_publishing_recipients(
                db, target.organization_id, post_id=job.post_id, author_user_id=job.created_by
            )
            await notify_safely(
                db,
                organization_id=target.organization_id,
                recipient_user_ids=recipients,
                actor_user_id=job.created_by,
                event_id=f"publishing:failed:{target.id}:{attempt_num}",
                notification_type=NotificationType.PUBLISHING_FAILED,
                category=NotificationCategory.PUBLISHING,
                severity=NotificationSeverity.ERROR,
                title="Publishing failed",
                message=f"Publishing to {target.platform.value} failed: {err.message}",
                resource_type="social_account" if target.requires_reconnection else "publishing_job",
                resource_id=str(target.social_account_id if target.requires_reconnection else job.id),
                action_type="RECONNECT_ACCOUNT" if target.requires_reconnection else "RETRY_PUBLISHING",
                metadata={
                    "target_id": str(target.id),
                    "job_id": str(job.id),
                    "platform": target.platform.value,
                    "requires_reconnection": target.requires_reconnection,
                },
                commit_and_broadcast=True,
            )
            await emit_publishing_event(
                organization_id=target.organization_id,
                event_type="publishing.failed",
                job_id=job.id,
                payload={"target_id": str(target.id), "job_status": new_job_status.value},
            )
            return "permission_denied"

        account = await db.get(SocialAccount, target.social_account_id)
        if account is None or account.status != SocialAccountStatus.CONNECTED:
            target.status = PublishingTargetStatus.FAILED
            target.error_category = PublishingErrorCategory.AUTH_REVOKED
            target.requires_reconnection = True
            target.sanitized_error_message = (
                "Social account is disconnected or requires reconnection before publishing."
            )
            target.completed_at = datetime.now(UTC)
            new_job_status = await _recompute_job_and_post(db, job)
            await _enqueue_next_account_target(
                db, external_target_key=target.external_target_key, exclude_target_id=target.id
            )
            await db.commit()
            recipients = await resolve_publishing_recipients(
                db, target.organization_id, post_id=job.post_id, author_user_id=job.created_by
            )
            await notify_safely(
                db,
                organization_id=target.organization_id,
                recipient_user_ids=recipients,
                actor_user_id=job.created_by,
                event_id=f"publishing:failed:{target.id}:{attempt_num}",
                notification_type=NotificationType.PUBLISHING_FAILED,
                category=NotificationCategory.PUBLISHING,
                severity=NotificationSeverity.ERROR,
                title="Publishing failed",
                message=f"Publishing to {target.platform.value} failed: {err.message}",
                resource_type="social_account" if target.requires_reconnection else "publishing_job",
                resource_id=str(target.social_account_id if target.requires_reconnection else job.id),
                action_type="RECONNECT_ACCOUNT" if target.requires_reconnection else "RETRY_PUBLISHING",
                metadata={
                    "target_id": str(target.id),
                    "job_id": str(job.id),
                    "platform": target.platform.value,
                    "requires_reconnection": target.requires_reconnection,
                },
                commit_and_broadcast=True,
            )
            await emit_publishing_event(
                organization_id=target.organization_id,
                event_type="publishing.failed",
                job_id=job.id,
                payload={"target_id": str(target.id), "job_status": new_job_status.value},
            )
            return "account_not_connected"

        # Check distributed rate limits
        rl = await check_publishing_rate_limits(
            external_target_key=target.external_target_key,
            platform=target.platform,
        )
        if not rl.allowed:
            target.status = PublishingTargetStatus.RETRY_SCHEDULED
            target.error_category = PublishingErrorCategory.RATE_LIMITED
            target.sanitized_error_message = rl.reason
            target.next_retry_at = datetime.now(UTC) + timedelta(seconds=rl.retry_after_seconds)
            new_job_status = await _recompute_job_and_post(db, job)
            await db.commit()
            await emit_publishing_event(
                organization_id=target.organization_id,
                event_type="publishing.retry_scheduled",
                job_id=job.id,
                payload={
                    "target_id": str(target.id),
                    "next_retry_at": target.next_retry_at.isoformat(),
                    "job_status": new_job_status.value,
                },
            )
            return "rate_limited_deferred"

        # Claim target atomically in PostgreSQL and record STARTED attempt
        settings = get_settings()
        attempt_num = target.attempt_count + 1
        correlation_id = uuid.uuid4().hex
        provider_idem_key = f"{target.id}:{attempt_num}"
        target.status = PublishingTargetStatus.PUBLISHING
        target.attempt_count = attempt_num
        target.started_at = target.started_at or now
        target.lock_owner = lock_token
        target.lock_expires_at = now + timedelta(seconds=settings.PUBLISHING_LOCK_TTL_SECONDS)
        if job.started_at is None:
            job.started_at = now
        job.status = PublishingJobStatus.PUBLISHING

        attempt = PublishingAttempt(
            organization_id=target.organization_id,
            publishing_job_id=job.id,
            publishing_target_id=target.id,
            attempt_number=attempt_num,
            worker_id=worker_id,
            correlation_id=correlation_id,
            provider_idempotency_key=provider_idem_key,
            status=PublishingAttemptStatus.STARTED,
        )
        db.add(attempt)
        await log_organization_event(
            db,
            organization_id=target.organization_id,
            actor_user_id=job.created_by,
            action=OrganizationAuditEventType.PUBLISHING_ATTEMPTED,
            resource_type="publishing_target",
            resource_id=str(target.id),
            metadata={"attempt_number": attempt_num, "platform": target.platform.value},
        )
        await db.commit()
        await emit_publishing_event(
            organization_id=target.organization_id,
            event_type="publishing.started",
            job_id=job.id,
            payload={"target_id": str(target.id), "attempt_number": attempt_num},
        )

        # Build immutable payload from target_snapshot
        snap = target.target_snapshot or {}
        media_items = tuple(
            MediaItem(
                id=str(m.get("id") or ""),
                url=str(m.get("url") or ""),
                resource_type=str(m.get("resource_type") or "IMAGE"),
                mime_type=str(m.get("mime_type") or "image/jpeg"),
                alt_text=m.get("alt_text"),
            )
            for m in (snap.get("media") or [])
            if m.get("url")
        )
        payload = PublishingPayload(
            platform=target.platform,
            connected_account_id=account.connected_account_id,
            provider_user_id=account.provider_user_id,
            platform_account_id=account.platform_account_id,
            account_type=account.account_type,
            text=str(snap.get("text") or ""),
            link_url=snap.get("link_url"),
            media=media_items,
            target_metadata=snap.get("target_metadata") or {},
            idempotency_key=provider_idem_key,
        )
        adapter = get_publishing_adapter(target.platform)

        # Execute external publication via Composio
        try:
            client = composio_client_factory()
            async with client:
                result = await adapter.publish(client, payload)
        except PublishingAdapterError as err:
            finish_time = datetime.now(UTC)
            target.lock_owner = None
            target.lock_expires_at = None

            if err.category == PublishingErrorCategory.UNCERTAIN_OUTCOME or err.requires_verification:
                attempt.status = PublishingAttemptStatus.UNCERTAIN_TIMEOUT
                attempt.error_category = PublishingErrorCategory.UNCERTAIN_OUTCOME
                attempt.sanitized_error_message = err.message
                attempt.completed_at = finish_time
                target.status = PublishingTargetStatus.VERIFICATION_REQUIRED
                target.error_category = PublishingErrorCategory.UNCERTAIN_OUTCOME
                target.sanitized_error_message = err.message
                target.requires_verification = True
                new_job_status = await _recompute_job_and_post(db, job)
                await log_organization_event(
                    db,
                    organization_id=target.organization_id,
                    actor_user_id=job.created_by,
                    action=OrganizationAuditEventType.PUBLISHING_VERIFICATION_REQUIRED,
                    resource_type="publishing_target",
                    resource_id=str(target.id),
                    outcome=AuditOutcome.FAILURE,
                    metadata={"attempt_number": attempt_num, "platform": target.platform.value},
                )
                await db.commit()
                recipients = await resolve_publishing_recipients(
                    db, target.organization_id, post_id=job.post_id, author_user_id=job.created_by
                )
                await notify_safely(
                    db,
                    organization_id=target.organization_id,
                    recipient_user_ids=recipients,
                    actor_user_id=job.created_by,
                    event_id=f"publishing:verification:{target.id}:{attempt_num}",
                    notification_type=NotificationType.PUBLICATION_VERIFICATION_REQUIRED,
                    category=NotificationCategory.PUBLISHING,
                    severity=NotificationSeverity.ACTION_REQUIRED,
                    title="Publication requires verification",
                    message=f"Publishing to {target.platform.value} timed out and requires verification.",
                    resource_type="publishing_job",
                    resource_id=str(job.id),
                    action_type="VIEW_PUBLISHING_PROGRESS",
                    metadata={"target_id": str(target.id), "platform": target.platform.value},
                    commit_and_broadcast=True,
                )
                await emit_publishing_event(
                    organization_id=target.organization_id,
                    event_type="publishing.verification_required",
                    job_id=job.id,
                    payload={"target_id": str(target.id), "job_status": new_job_status.value},
                )
                return "verification_required"

            if err.category == PublishingErrorCategory.RATE_LIMITED and err.retry_after_seconds:
                await set_provider_cooldown(
                    external_target_key=target.external_target_key,
                    platform=target.platform,
                    retry_after_seconds=err.retry_after_seconds,
                )

            non_retryable = err.category in (
                PublishingErrorCategory.INVALID_CONTENT,
                PublishingErrorCategory.UNSUPPORTED_MEDIA,
                PublishingErrorCategory.AUTH_REVOKED,
                PublishingErrorCategory.PERMISSION_DENIED,
                PublishingErrorCategory.CREDITS_EXHAUSTED,
            )
            can_retry = (not non_retryable) and (target.attempt_count <= target.max_retries)

            if can_retry:
                delay = compute_retry_delay_seconds(target.attempt_count, err.retry_after_seconds)
                attempt.status = (
                    PublishingAttemptStatus.RATE_LIMITED
                    if err.category == PublishingErrorCategory.RATE_LIMITED
                    else PublishingAttemptStatus.FAILED
                )
                attempt.error_category = err.category
                attempt.sanitized_error_message = err.message
                attempt.retry_after_seconds = delay
                attempt.completed_at = finish_time
                target.status = PublishingTargetStatus.RETRY_SCHEDULED
                target.error_category = err.category
                target.sanitized_error_message = err.message
                target.next_retry_at = finish_time + timedelta(seconds=delay)
                new_job_status = await _recompute_job_and_post(db, job)
                await log_organization_event(
                    db,
                    organization_id=target.organization_id,
                    actor_user_id=job.created_by,
                    action=OrganizationAuditEventType.PUBLISHING_RETRY_SCHEDULED,
                    resource_type="publishing_target",
                    resource_id=str(target.id),
                    outcome=AuditOutcome.FAILURE,
                    metadata={"attempt_number": attempt_num, "delay_seconds": delay},
                )
                await db.commit()
                recipients = await resolve_publishing_recipients(
                    db, target.organization_id, post_id=job.post_id, author_user_id=job.created_by
                )
                await notify_safely(
                    db,
                    organization_id=target.organization_id,
                    recipient_user_ids=recipients,
                    actor_user_id=job.created_by,
                    event_id=f"publishing:retry:{target.id}:{attempt_num}",
                    notification_type=NotificationType.PUBLISHING_RETRY_SCHEDULED,
                    category=NotificationCategory.PUBLISHING,
                    severity=NotificationSeverity.WARNING,
                    title="Publishing retry scheduled",
                    message=f"{target.platform.value} publishing failed and will retry in {delay}s.",
                    resource_type="publishing_job",
                    resource_id=str(job.id),
                    action_type="VIEW_PUBLISHING_PROGRESS",
                    metadata={"target_id": str(target.id), "platform": target.platform.value},
                    commit_and_broadcast=True,
                )
                await emit_publishing_event(
                    organization_id=target.organization_id,
                    event_type="publishing.retry_scheduled",
                    job_id=job.id,
                    payload={
                        "target_id": str(target.id),
                        "next_retry_at": target.next_retry_at.isoformat(),
                        "job_status": new_job_status.value,
                    },
                )
                return "retry_scheduled"

            # Permanent failure or retries exhausted
            attempt.status = PublishingAttemptStatus.FAILED
            attempt.error_category = err.category
            attempt.sanitized_error_message = err.message
            attempt.completed_at = finish_time
            target.status = PublishingTargetStatus.FAILED
            target.error_category = err.category
            target.sanitized_error_message = err.message
            target.requires_reconnection = err.requires_reconnection
            target.completed_at = finish_time
            new_job_status = await _recompute_job_and_post(db, job)
            await log_organization_event(
                db,
                organization_id=target.organization_id,
                actor_user_id=job.created_by,
                action=OrganizationAuditEventType.PUBLISHING_FAILED,
                resource_type="publishing_target",
                resource_id=str(target.id),
                outcome=AuditOutcome.FAILURE,
                metadata={"attempt_number": attempt_num, "category": err.category.value},
            )
            await _enqueue_next_account_target(
                db, external_target_key=target.external_target_key, exclude_target_id=target.id
            )
            await db.commit()
            recipients = await resolve_publishing_recipients(
                db, target.organization_id, post_id=job.post_id, author_user_id=job.created_by
            )
            await notify_safely(
                db,
                organization_id=target.organization_id,
                recipient_user_ids=recipients,
                actor_user_id=job.created_by,
                event_id=f"publishing:failed:{target.id}:{attempt_num}",
                notification_type=NotificationType.PUBLISHING_FAILED,
                category=NotificationCategory.PUBLISHING,
                severity=NotificationSeverity.ERROR,
                title="Publishing failed",
                message=f"Publishing to {target.platform.value} failed: {err.message}",
                resource_type="social_account" if target.requires_reconnection else "publishing_job",
                resource_id=str(target.social_account_id if target.requires_reconnection else job.id),
                action_type="RECONNECT_ACCOUNT" if target.requires_reconnection else "RETRY_PUBLISHING",
                metadata={
                    "target_id": str(target.id),
                    "job_id": str(job.id),
                    "platform": target.platform.value,
                    "requires_reconnection": target.requires_reconnection,
                },
                commit_and_broadcast=True,
            )
            await emit_publishing_event(
                organization_id=target.organization_id,
                event_type="publishing.failed",
                job_id=job.id,
                payload={"target_id": str(target.id), "job_status": new_job_status.value},
            )
            return "failed"

        # Success!
        finish_time = datetime.now(UTC)
        attempt.status = PublishingAttemptStatus.SUCCEEDED
        attempt.external_post_id = result.external_post_id
        attempt.external_post_url = result.external_post_url
        attempt.completed_at = finish_time

        target.status = PublishingTargetStatus.PUBLISHED
        target.external_post_id = result.external_post_id
        target.external_post_url = result.external_post_url
        target.error_category = None
        target.sanitized_error_message = None
        target.requires_reconnection = False
        target.requires_verification = False
        target.lock_owner = None
        target.lock_expires_at = None
        target.completed_at = finish_time

        new_job_status = await _recompute_job_and_post(db, job)
        await log_organization_event(
            db,
            organization_id=target.organization_id,
            actor_user_id=job.created_by,
            action=OrganizationAuditEventType.PUBLISHING_SUCCEEDED,
            resource_type="publishing_target",
            resource_id=str(target.id),
            metadata={
                "attempt_number": attempt_num,
                "platform": target.platform.value,
                "external_post_id": result.external_post_id,
            },
        )
        await _enqueue_next_account_target(
            db, external_target_key=target.external_target_key, exclude_target_id=target.id
        )
        await db.commit()
        await emit_publishing_event(
            organization_id=target.organization_id,
            event_type="publishing.target.completed",
            job_id=job.id,
            payload={
                "target_id": str(target.id),
                "external_post_id": result.external_post_id,
                "external_post_url": result.external_post_url,
                "job_status": new_job_status.value,
            },
        )
        if new_job_status in (
            PublishingJobStatus.PUBLISHED,
            PublishingJobStatus.PARTIALLY_PUBLISHED,
        ):
            is_partial = new_job_status == PublishingJobStatus.PARTIALLY_PUBLISHED
            recipients = await resolve_publishing_recipients(
                db, target.organization_id, post_id=job.post_id, author_user_id=job.created_by
            )
            await notify_safely(
                db,
                organization_id=target.organization_id,
                recipient_user_ids=recipients,
                actor_user_id=job.created_by,
                event_id=f"publishing:completed:{job.id}:{new_job_status.value}",
                notification_type=(
                    NotificationType.POST_PARTIALLY_PUBLISHED
                    if is_partial
                    else NotificationType.POST_PUBLISHED
                ),
                category=NotificationCategory.PUBLISHING,
                severity=(
                    NotificationSeverity.WARNING if is_partial else NotificationSeverity.SUCCESS
                ),
                title="Post partially published" if is_partial else "Post published",
                message=(
                    "Some targets published while others failed."
                    if is_partial
                    else "Your post has been published successfully."
                ),
                resource_type="publishing_job",
                resource_id=str(job.id),
                action_type="VIEW_PUBLISHING_PROGRESS",
                metadata={"post_id": str(job.post_id), "job_status": new_job_status.value},
                commit_and_broadcast=True,
            )
            await emit_publishing_event(
                organization_id=target.organization_id,
                event_type="publishing.completed",
                job_id=job.id,
                payload={"job_status": new_job_status.value},
            )
        return "published"
    finally:
        await release_account_lock(target.external_target_key, lock_token)
