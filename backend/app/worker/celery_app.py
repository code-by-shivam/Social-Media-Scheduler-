import asyncio
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from celery import Celery
from kombu import Queue

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "socialpilot",
    broker=settings.effective_celery_broker_url,
    backend=settings.effective_celery_result_backend,
    include=["app.worker.tasks"],
)
celery_app.autodiscover_tasks(["app.worker"])

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    result_expires=3600,
    timezone="UTC",
    enable_utc=True,
    broker_connection_retry_on_startup=True,
    worker_hijack_root_logger=False,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    worker_concurrency=settings.CELERY_WORKER_CONCURRENCY,
    task_soft_time_limit=settings.CELERY_TASK_SOFT_TIME_LIMIT_SECONDS,
    task_time_limit=settings.CELERY_TASK_TIME_LIMIT_SECONDS,
    task_default_queue="publishing",
    task_queues=(
        Queue("publishing"),
        Queue("scheduling"),
        Queue("maintenance"),
        Queue("analytics"),
        Queue("reports"),
        Queue("notifications"),
    ),
    task_routes={
        "app.worker.tasks.publish_target_task": {"queue": "publishing"},
        "app.worker.tasks.dispatch_due_schedules_task": {"queue": "scheduling"},
        "app.worker.tasks.dispatch_due_retries_task": {"queue": "scheduling"},
        "app.worker.tasks.generate_due_recurrences_task": {"queue": "scheduling"},
        "app.worker.tasks.flush_publishing_outbox_task": {"queue": "maintenance"},
        "app.worker.tasks.recover_stale_locks_and_jobs_task": {"queue": "maintenance"},
        "app.worker.tasks.ping_worker_task": {"queue": "maintenance"},
        "app.worker.tasks.beat_heartbeat_task": {"queue": "maintenance"},
        "app.worker.tasks.sync_campaign_lifecycles_task": {"queue": "maintenance"},
        "app.worker.tasks.sync_all_analytics_accounts_task": {"queue": "analytics"},
        "app.worker.tasks.sync_account_analytics_task": {"queue": "analytics"},
        "app.worker.tasks.generate_analytics_report_task": {"queue": "reports"},
        "app.worker.tasks.cleanup_expired_reports_task": {"queue": "reports"},
        "app.worker.tasks.flush_notification_outbox_task": {"queue": "notifications"},
        "app.worker.tasks.process_automated_reminders_task": {"queue": "notifications"},
        "app.worker.tasks.cleanup_expired_notifications_task": {"queue": "notifications"},
    },
    beat_schedule={
        "dispatch-due-schedules": {
            "task": "app.worker.tasks.dispatch_due_schedules_task",
            "schedule": settings.CELERY_BEAT_INTERVAL,
        },
        "dispatch-due-retries": {
            "task": "app.worker.tasks.dispatch_due_retries_task",
            "schedule": settings.CELERY_BEAT_INTERVAL,
        },
        "generate-due-recurrences": {
            "task": "app.worker.tasks.generate_due_recurrences_task",
            "schedule": settings.PUBLISHING_MAINTENANCE_POLL_SECONDS,
        },
        "flush-publishing-outbox": {
            "task": "app.worker.tasks.flush_publishing_outbox_task",
            "schedule": settings.PUBLISHING_OUTBOX_POLL_SECONDS,
        },
        "recover-stale-locks-and-jobs": {
            "task": "app.worker.tasks.recover_stale_locks_and_jobs_task",
            "schedule": settings.PUBLISHING_MAINTENANCE_POLL_SECONDS,
        },
        "beat-heartbeat": {
            "task": "app.worker.tasks.beat_heartbeat_task",
            "schedule": settings.CELERY_BEAT_INTERVAL,
        },
        "sync-campaign-lifecycles": {
            "task": "app.worker.tasks.sync_campaign_lifecycles_task",
            "schedule": settings.PUBLISHING_MAINTENANCE_POLL_SECONDS,
        },
        "sync-analytics-accounts": {
            "task": "app.worker.tasks.sync_all_analytics_accounts_task",
            "schedule": settings.ANALYTICS_SYNC_INTERVAL_SECONDS,
        },
        "cleanup-expired-reports": {
            "task": "app.worker.tasks.cleanup_expired_reports_task",
            "schedule": 86400,
        },
        "flush-notification-outbox": {
            "task": "app.worker.tasks.flush_notification_outbox_task",
            "schedule": settings.NOTIFICATION_OUTBOX_POLL_SECONDS,
        },
        "process-automated-reminders": {
            "task": "app.worker.tasks.process_automated_reminders_task",
            "schedule": settings.NOTIFICATION_REMINDER_POLL_SECONDS,
        },
        "cleanup-expired-notifications": {
            "task": "app.worker.tasks.cleanup_expired_notifications_task",
            "schedule": 86400,
        },
    },
)
