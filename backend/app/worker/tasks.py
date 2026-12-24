import asyncio
from datetime import UTC, datetime
import logging
import socket
import uuid

from app.core.config import get_settings
from app.db.session import AsyncSessionLocal
from app.infrastructure.redis import create_redis_client
# Ensure all SQLAlchemy ORM mappers are registered in worker processes
from app.modules.analytics import models as _analytics_models  # noqa: F401
from app.modules.audit import models as _audit_models  # noqa: F401
from app.modules.campaigns import models as _campaign_models  # noqa: F401
from app.modules.notifications import models as _notification_models  # noqa: F401
from app.modules.organizations import models as _org_models  # noqa: F401
from app.modules.permissions import models as _perm_models  # noqa: F401
from app.modules.posts import models as _post_models  # noqa: F401
from app.modules.publishing import models as _pub_models  # noqa: F401
from app.modules.sessions import models as _session_models  # noqa: F401
from app.modules.social_accounts import models as _social_models  # noqa: F401
from app.modules.users import models as _user_models  # noqa: F401
from app.modules.publishing.executor import execute_target
from app.modules.publishing.scheduler_service import (
    dispatch_due_retries,
    dispatch_due_schedules,
    flush_outbox_entries,
    generate_due_recurrences,
    recover_stale_locks_and_jobs,
    sync_campaign_lifecycles,
)
from app.worker.celery_app import celery_app

logger = logging.getLogger(__name__)


def _run_async(coro):
    return asyncio.run(coro)


@celery_app.task(name="app.worker.tasks.publish_target_task", bind=True, max_retries=0)
def publish_target_task(self, target_id: str) -> str:
    """Execute a single PublishingTarget in a Celery worker."""
    worker_id = f"{socket.gethostname()}:{self.request.id or 'sync'}"

    async def _run() -> str:
        async with AsyncSessionLocal() as db:
            return await execute_target(
                db,
                target_id=uuid.UUID(target_id),
                worker_id=worker_id,
            )

    return _run_async(_run())



@celery_app.task(name="app.worker.tasks.flush_publishing_outbox_task")
def flush_publishing_outbox_task() -> int:
    """Flush PENDING outbox rows to Celery publishing queue."""

    async def _run() -> int:
        async with AsyncSessionLocal() as db:
            return await flush_outbox_entries(
                db, celery_sender=lambda tid: publish_target_task.delay(tid)
            )

    return _run_async(_run())



@celery_app.task(name="app.worker.tasks.dispatch_due_schedules_task")
def dispatch_due_schedules_task() -> int:
    """Identify and dispatch due scheduled posts."""

    async def _run() -> int:
        async with AsyncSessionLocal() as db:
            return await dispatch_due_schedules(db)

    return _run_async(_run())



@celery_app.task(name="app.worker.tasks.dispatch_due_retries_task")
def dispatch_due_retries_task() -> int:
    """Identify and re-enqueue targets whose retry time has arrived."""

    async def _run() -> int:
        async with AsyncSessionLocal() as db:
            return await dispatch_due_retries(db)

    return _run_async(_run())



@celery_app.task(name="app.worker.tasks.generate_due_recurrences_task")
def generate_due_recurrences_task() -> int:
    """Materialize due recurring post occurrences."""

    async def _run() -> int:
        async with AsyncSessionLocal() as db:
            return await generate_due_recurrences(db)

    return _run_async(_run())



@celery_app.task(name="app.worker.tasks.recover_stale_locks_and_jobs_task")
def recover_stale_locks_and_jobs_task() -> int:
    """Recover targets whose worker lock lease expired after a crash."""

    async def _run() -> int:
        async with AsyncSessionLocal() as db:
            return await recover_stale_locks_and_jobs(db)

    return _run_async(_run())



@celery_app.task(
    name="app.worker.tasks.ping_worker_task",
    bind=True,
    max_retries=get_settings().CELERY_TASK_MAX_RETRIES,
)
def ping_worker_task(self, message: str = "pong") -> dict[str, str]:
    """Background verification task confirming broker delivery, worker execution, and result backend."""
    now_iso = datetime.now(UTC).isoformat()
    logger.info("Executing ping_worker_task (task_id=%s, message=%s)", self.request.id, message)
    return {
        "status": "ok",
        "message": message,
        "task_id": str(self.request.id or ""),
        "worker": socket.gethostname(),
        "executed_at": now_iso,
    }


@celery_app.task(name="app.worker.tasks.beat_heartbeat_task")
def beat_heartbeat_task() -> dict[str, str]:
    """Periodic verification task confirming Celery Beat scheduling without side effects."""
    now_iso = datetime.now(UTC).isoformat()

    async def _record() -> None:
        client = create_redis_client(get_settings().REDIS_URL)
        try:
            await client.set("celery:beat:last_heartbeat", now_iso, ex=3600)
        except Exception as exc:
            logger.warning("Unable to record Beat heartbeat in Redis: %s", exc)
        finally:
            await client.aclose()

    _run_async(_record())
    logger.info("Celery Beat heartbeat executed at %s", now_iso)
    return {"status": "ok", "heartbeat_at": now_iso, "worker": socket.gethostname()}


@celery_app.task(name="app.worker.tasks.sync_campaign_lifecycles_task")
def sync_campaign_lifecycles_task() -> int:
    """Periodically transition PLANNED/ACTIVE campaigns based on organization timezone dates."""

    async def _run() -> int:
        async with AsyncSessionLocal() as db:
            return await sync_campaign_lifecycles(db)

    return _run_async(_run())


@celery_app.task(name="app.worker.tasks.sync_all_analytics_accounts_task")
def sync_all_analytics_accounts_task() -> int:
    """Periodic 6-hour Beat task to enqueue analytics sync jobs for connected accounts."""
    from datetime import date, timedelta
    from sqlalchemy import select
    from app.modules.analytics.models import AnalyticsSyncJob, AnalyticsSyncStatus, AnalyticsSyncType
    from app.modules.social_accounts.models import SocialAccount, SocialAccountStatus

    async def _run() -> int:
        dispatched = 0
        async with AsyncSessionLocal() as db:
            accts = (
                await db.execute(
                    select(SocialAccount).where(SocialAccount.status == SocialAccountStatus.CONNECTED)
                )
            ).scalars().all()
            today = date.today()
            for acct in accts:
                active = (
                    await db.execute(
                        select(AnalyticsSyncJob).where(
                            AnalyticsSyncJob.social_account_id == acct.id,
                            AnalyticsSyncJob.status.in_(
                                [AnalyticsSyncStatus.QUEUED, AnalyticsSyncStatus.SYNCHRONIZING]
                            ),
                        )
                    )
                ).scalar_one_or_none()
                if active:
                    continue
                job = AnalyticsSyncJob(
                    organization_id=acct.organization_id,
                    social_account_id=acct.id,
                    platform=acct.platform,
                    sync_type=AnalyticsSyncType.SCHEDULED,
                    status=AnalyticsSyncStatus.QUEUED,
                    period_start=today - timedelta(days=7),
                    period_end=today,
                )
                db.add(job)
                await db.flush()
                sync_account_analytics_task.apply_async(
                    args=[str(job.id)], queue="analytics", countdown=dispatched * 3
                )
                dispatched += 1
            await db.commit()
        return dispatched

    return _run_async(_run())


@celery_app.task(name="app.worker.tasks.sync_account_analytics_task")
def sync_account_analytics_task(job_id: str) -> None:
    """Execute analytics synchronization for a single AnalyticsSyncJob."""
    import uuid
    from app.modules.analytics.service import execute_sync_job

    async def _run() -> None:
        async with AsyncSessionLocal() as db:
            await execute_sync_job(db, uuid.UUID(job_id))

    _run_async(_run())


@celery_app.task(name="app.worker.tasks.generate_analytics_report_task")
def generate_analytics_report_task(report_id: str) -> None:
    """Render PDF/CSV/Excel report asynchronously on the reports queue."""
    import uuid
    from app.modules.analytics.service import execute_report_generation

    async def _run() -> None:
        async with AsyncSessionLocal() as db:
            await execute_report_generation(db, uuid.UUID(report_id))

    _run_async(_run())


@celery_app.task(name="app.worker.tasks.cleanup_expired_reports_task")
def cleanup_expired_reports_task() -> int:
    """Delete expired report files and records according to REPORTS_RETENTION_DAYS."""
    from datetime import datetime, timezone
    from sqlalchemy import select
    from app.modules.analytics.models import AnalyticsReport
    from app.modules.analytics.report_generator import cleanup_expired_reports

    async def _run() -> int:
        now = datetime.now(timezone.utc)
        async with AsyncSessionLocal() as db:
            expired = (
                await db.execute(
                    select(AnalyticsReport).where(
                        AnalyticsReport.expires_at.is_not(None),
                        AnalyticsReport.expires_at < now,
                    )
                )
            ).scalars().all()
            paths = [r.storage_path for r in expired if r.storage_path]
            for r in expired:
                await db.delete(r)
            await db.commit()
        return cleanup_expired_reports(paths)

    return _run_async(_run())


@celery_app.task(name="app.worker.tasks.flush_notification_outbox_task")
def flush_notification_outbox_task() -> int:
    """Flush pending NotificationOutbox rows to Redis Pub/Sub."""
    from app.modules.notifications.service import flush_notification_outbox

    async def _run() -> int:
        async with AsyncSessionLocal() as db:
            return await flush_notification_outbox(db)

    return _run_async(_run())


@celery_app.task(name="app.worker.tasks.process_automated_reminders_task")
def process_automated_reminders_task() -> int:
    """Evaluate and dispatch upcoming post, pending approval, and campaign deadline reminders."""
    from app.modules.notifications.reminders import process_automated_reminders

    async def _run() -> int:
        async with AsyncSessionLocal() as db:
            return await process_automated_reminders(db)

    return _run_async(_run())


@celery_app.task(name="app.worker.tasks.cleanup_expired_notifications_task")
def cleanup_expired_notifications_task() -> int:
    """Delete expired notifications in bounded batches according to NOTIFICATION_RETENTION_DAYS."""
    from app.modules.notifications.service import cleanup_expired_notifications

    async def _run() -> int:
        async with AsyncSessionLocal() as db:
            return await cleanup_expired_notifications(db)

    return _run_async(_run())
