"""add_notifications_tables

Revision ID: d4e5f6a7b8c9
Revises: c7d8e9f0a1b2
Create Date: 2026-12-23 09:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "d4e5f6a7b8c9"
down_revision: Union[str, Sequence[str], None] = "c7d8e9f0a1b2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create notifications, preferences, reminder preferences, outbox, and reminder dispatches tables."""
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'notification_category_enum') THEN
                CREATE TYPE notification_category_enum AS ENUM (
                    'PUBLISHING',
                    'APPROVAL',
                    'SOCIAL_ACCOUNTS',
                    'CAMPAIGNS',
                    'TEAM_MANAGEMENT',
                    'ANALYTICS',
                    'REPORTS',
                    'SECURITY',
                    'REMINDERS'
                );
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'notification_severity_enum') THEN
                CREATE TYPE notification_severity_enum AS ENUM (
                    'INFO',
                    'SUCCESS',
                    'WARNING',
                    'ERROR',
                    'ACTION_REQUIRED'
                );
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'outbox_status_enum') THEN
                CREATE TYPE outbox_status_enum AS ENUM (
                    'PENDING',
                    'PROCESSING',
                    'DISPATCHED',
                    'FAILED'
                );
            END IF;
        END $$;
        """
    )

    notification_category_enum = postgresql.ENUM(
        "PUBLISHING",
        "APPROVAL",
        "SOCIAL_ACCOUNTS",
        "CAMPAIGNS",
        "TEAM_MANAGEMENT",
        "ANALYTICS",
        "REPORTS",
        "SECURITY",
        "REMINDERS",
        name="notification_category_enum",
        create_type=False,
    )
    notification_severity_enum = postgresql.ENUM(
        "INFO",
        "SUCCESS",
        "WARNING",
        "ERROR",
        "ACTION_REQUIRED",
        name="notification_severity_enum",
        create_type=False,
    )
    outbox_status_enum = postgresql.ENUM(
        "PENDING",
        "PROCESSING",
        "DISPATCHED",
        "FAILED",
        name="outbox_status_enum",
        create_type=False,
    )

    op.create_table(
        "notifications",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("recipient_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("actor_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("event_id", sa.String(length=128), nullable=False),
        sa.Column("notification_type", sa.String(length=64), nullable=False),
        sa.Column("category", notification_category_enum, nullable=False),
        sa.Column("severity", notification_severity_enum, nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("resource_type", sa.String(length=64), nullable=True),
        sa.Column("resource_id", sa.String(length=128), nullable=True),
        sa.Column("action_type", sa.String(length=64), nullable=True),
        sa.Column(
            "metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("is_read", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["recipient_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "event_id",
            "recipient_user_id",
            "notification_type",
            name="uq_notifications_event_recipient_type",
        ),
    )
    op.create_index("ix_notifications_organization_id", "notifications", ["organization_id"])
    op.create_index("ix_notifications_recipient_user_id", "notifications", ["recipient_user_id"])
    op.create_index("ix_notifications_notification_type", "notifications", ["notification_type"])
    op.create_index("ix_notifications_category", "notifications", ["category"])
    op.create_index("ix_notifications_created_at", "notifications", ["created_at"])
    op.create_index("ix_notifications_expires_at", "notifications", ["expires_at"])
    op.create_index(
        "ix_notifications_recipient_org_created",
        "notifications",
        ["recipient_user_id", "organization_id", "created_at"],
    )
    op.create_index(
        "ix_notifications_recipient_org_unread",
        "notifications",
        ["recipient_user_id", "organization_id", "is_read"],
    )

    op.create_table(
        "notification_preferences",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("category", notification_category_enum, nullable=False),
        sa.Column("is_enabled", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("sound_enabled", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "organization_id",
            "category",
            name="uq_notification_prefs_user_org_category",
        ),
    )
    op.create_index(
        "ix_notification_prefs_user_org",
        "notification_preferences",
        ["user_id", "organization_id"],
    )

    op.create_table(
        "notification_reminder_preferences",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "scheduled_post_enabled",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "scheduled_post_minutes_before",
            sa.Integer(),
            server_default=sa.text("30"),
            nullable=False,
        ),
        sa.Column(
            "pending_approval_enabled",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "pending_approval_hours_after",
            sa.Integer(),
            server_default=sa.text("24"),
            nullable=False,
        ),
        sa.Column(
            "campaign_deadline_enabled",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "campaign_deadline_hours_before",
            sa.Integer(),
            server_default=sa.text("24"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "organization_id",
            name="uq_notification_reminder_prefs_user_org",
        ),
    )

    op.create_table(
        "notification_outbox",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("event_id", sa.String(length=128), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column(
            "payload",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("status", outbox_status_enum, nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column(
            "available_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("dispatched_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_notification_outbox_organization_id", "notification_outbox", ["organization_id"])
    op.create_index("ix_notification_outbox_pending", "notification_outbox", ["status", "available_at"])

    op.create_table(
        "notification_reminder_dispatches",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("reminder_type", sa.String(length=64), nullable=False),
        sa.Column("resource_type", sa.String(length=64), nullable=False),
        sa.Column("resource_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("schedule_version", sa.String(length=128), nullable=False),
        sa.Column("recipient_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "sent_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["recipient_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "reminder_type",
            "resource_type",
            "resource_id",
            "schedule_version",
            "recipient_user_id",
            name="uq_reminder_dispatch_dedup",
        ),
    )
    op.create_index(
        "ix_reminder_dispatch_organization_id",
        "notification_reminder_dispatches",
        ["organization_id"],
    )
    op.create_index(
        "ix_reminder_dispatch_resource",
        "notification_reminder_dispatches",
        ["resource_type", "resource_id"],
    )


def downgrade() -> None:
    """Drop notifications tables."""
    op.drop_index("ix_reminder_dispatch_resource", table_name="notification_reminder_dispatches")
    op.drop_index("ix_reminder_dispatch_organization_id", table_name="notification_reminder_dispatches")
    op.drop_table("notification_reminder_dispatches")

    op.drop_index("ix_notification_outbox_pending", table_name="notification_outbox")
    op.drop_index("ix_notification_outbox_organization_id", table_name="notification_outbox")
    op.drop_table("notification_outbox")

    op.drop_table("notification_reminder_preferences")

    op.drop_index("ix_notification_prefs_user_org", table_name="notification_preferences")
    op.drop_table("notification_preferences")

    op.drop_index("ix_notifications_recipient_org_unread", table_name="notifications")
    op.drop_index("ix_notifications_recipient_org_created", table_name="notifications")
    op.drop_index("ix_notifications_expires_at", table_name="notifications")
    op.drop_index("ix_notifications_created_at", table_name="notifications")
    op.drop_index("ix_notifications_category", table_name="notifications")
    op.drop_index("ix_notifications_notification_type", table_name="notifications")
    op.drop_index("ix_notifications_recipient_user_id", table_name="notifications")
    op.drop_index("ix_notifications_organization_id", table_name="notifications")
    op.drop_table("notifications")
