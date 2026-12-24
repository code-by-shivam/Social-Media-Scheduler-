import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from app.core.config import get_settings
from app.db.base import Base
from app.modules.analytics.models import (  # noqa: F401
    AccountMetricSnapshot,
    AnalyticsMetricCapability,
    AnalyticsReport,
    AnalyticsSyncAttempt,
    AnalyticsSyncJob,
    PostMetricSnapshot,
)
from app.modules.audit.models import AuthAuditLog, OrganizationAuditEvent  # noqa: F401
from app.modules.campaigns.models import (  # noqa: F401
    Campaign,
    CampaignMember,
    CampaignSocialAccount,
)
from app.modules.notifications.models import (  # noqa: F401
    Notification,
    NotificationOutbox,
    NotificationPreference,
    NotificationReminderDispatch,
    NotificationReminderPreference,
)
from app.modules.organizations.models import Membership, Organization  # noqa: F401
from app.modules.permissions.models import (  # noqa: F401
    MembershipPermission,
    Permission,
    PermissionTemplate,
    TemplatePermission,
)
from app.modules.sessions.models import UserSession  # noqa: F401
from app.modules.social_accounts.models import (  # noqa: F401
    SocialAccount,
    SocialAccountAssignment,
    SocialAccountConnectionAttempt,
)
from app.modules.posts.models import (  # noqa: F401
    ContentRevision,
    MediaAsset,
    OrganizationApprovalPolicy,
    Post,
    PostTarget,
)
from app.modules.publishing.models import (  # noqa: F401
    PostSchedule,
    PublishingAttempt,
    PublishingJob,
    PublishingOccurrence,
    PublishingOutbox,
    PublishingTarget,
    RecurringPostRule,
)
from app.modules.users.models import OAuthAccount, User  # noqa: F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

settings = get_settings()
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL.replace("%", "%%"))

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Run migrations in 'online' mode using an async engine."""
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    import sys

    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
