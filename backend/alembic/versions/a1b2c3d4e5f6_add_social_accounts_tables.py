"""add_social_accounts_tables

Revision ID: a1b2c3d4e5f6
Revises: efdd7363974a
Create Date: 2026-12-20 21:20:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "5908b3050b8e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create social_accounts, social_account_assignments, and social_account_connection_attempts."""
    social_platform_enum = postgresql.ENUM(
        "LINKEDIN",
        "INSTAGRAM",
        "FACEBOOK",
        "TWITTER",
        "PINTEREST",
        name="social_platform_enum",
        create_type=False,
    )
    social_account_status_enum = postgresql.ENUM(
        "CONNECTED",
        "PENDING",
        "RECONNECT_REQUIRED",
        "FAILED",
        "DISCONNECTED",
        "CONFIGURATION_REQUIRED",
        name="social_account_status_enum",
        create_type=False,
    )
    connection_attempt_status_enum = postgresql.ENUM(
        "PENDING",
        "COMPLETED",
        "CANCELLED",
        "FAILED",
        "EXPIRED",
        name="connection_attempt_status_enum",
        create_type=False,
    )

    social_platform_enum.create(op.get_bind(), checkfirst=True)
    social_account_status_enum.create(op.get_bind(), checkfirst=True)
    connection_attempt_status_enum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "social_accounts",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("platform", social_platform_enum, nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False, server_default="composio"),
        sa.Column("provider_user_id", sa.String(length=128), nullable=False),
        sa.Column("provider_auth_config_id", sa.String(length=128), nullable=True),
        sa.Column("connected_account_id", sa.String(length=128), nullable=False),
        sa.Column("platform_account_id", sa.String(length=128), nullable=False),
        sa.Column("account_name", sa.String(length=255), nullable=False),
        sa.Column("username", sa.String(length=255), nullable=True),
        sa.Column("profile_image_url", sa.String(length=1024), nullable=True),
        sa.Column("account_type", sa.String(length=64), nullable=False, server_default="profile"),
        sa.Column("status", social_account_status_enum, nullable=False, server_default="CONNECTED"),
        sa.Column("connected_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "capabilities",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "connected_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("disconnected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["connected_by"],
            ["users.id"],
            name=op.f("fk_social_accounts_connected_by_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_social_accounts_organization_id_organizations"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_social_accounts")),
    )
    op.create_index(
        op.f("ix_social_accounts_organization_id"),
        "social_accounts",
        ["organization_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_social_accounts_connected_account_id"),
        "social_accounts",
        ["connected_account_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_social_accounts_connected_by"),
        "social_accounts",
        ["connected_by"],
        unique=False,
    )
    op.create_index(
        "ix_social_accounts_org_status",
        "social_accounts",
        ["organization_id", "status"],
        unique=False,
    )
    op.create_index(
        "ix_social_accounts_org_platform",
        "social_accounts",
        ["organization_id", "platform"],
        unique=False,
    )
    op.create_index(
        "uq_social_accounts_active_target",
        "social_accounts",
        ["organization_id", "platform", "platform_account_id"],
        unique=True,
        postgresql_where=sa.text("status != 'DISCONNECTED'"),
    )

    op.create_table(
        "social_account_assignments",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("social_account_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("membership_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("assigned_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "assigned_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["assigned_by"],
            ["users.id"],
            name=op.f("fk_social_account_assignments_assigned_by_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["membership_id"],
            ["memberships.id"],
            name=op.f("fk_social_account_assignments_membership_id_memberships"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_social_account_assignments_organization_id_organizations"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["social_account_id"],
            ["social_accounts.id"],
            name=op.f("fk_social_account_assignments_social_account_id_social_accounts"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_social_account_assignments")),
        sa.UniqueConstraint(
            "social_account_id",
            "membership_id",
            name="uq_social_account_assignments_account_membership",
        ),
    )
    op.create_index(
        op.f("ix_social_account_assignments_organization_id"),
        "social_account_assignments",
        ["organization_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_social_account_assignments_social_account_id"),
        "social_account_assignments",
        ["social_account_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_social_account_assignments_membership_id"),
        "social_account_assignments",
        ["membership_id"],
        unique=False,
    )
    op.create_index(
        "ix_social_assignments_org_membership",
        "social_account_assignments",
        ["organization_id", "membership_id"],
        unique=False,
    )

    op.create_table(
        "social_account_connection_attempts",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("initiated_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("platform", social_platform_enum, nullable=False),
        sa.Column("provider_user_id", sa.String(length=128), nullable=False),
        sa.Column("provider_auth_config_id", sa.String(length=128), nullable=True),
        sa.Column("provider_connection_reference", sa.String(length=128), nullable=True),
        sa.Column("reconnect_account_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("state_nonce", sa.String(length=128), nullable=False),
        sa.Column("status", connection_attempt_status_enum, nullable=False, server_default="PENDING"),
        sa.Column("sanitized_error_code", sa.String(length=64), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["initiated_by"],
            ["users.id"],
            name=op.f("fk_social_account_connection_attempts_initiated_by_users"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_social_account_connection_attempts_organization_id_organizations"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["reconnect_account_id"],
            ["social_accounts.id"],
            name=op.f("fk_social_account_connection_attempts_reconnect_account_id_social_accounts"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_social_account_connection_attempts")),
        sa.UniqueConstraint("state_nonce", name=op.f("uq_social_account_connection_attempts_state_nonce")),
    )
    op.create_index(
        op.f("ix_social_account_connection_attempts_organization_id"),
        "social_account_connection_attempts",
        ["organization_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_social_account_connection_attempts_initiated_by"),
        "social_account_connection_attempts",
        ["initiated_by"],
        unique=False,
    )
    op.create_index(
        "ix_social_conn_attempts_org_status",
        "social_account_connection_attempts",
        ["organization_id", "status"],
        unique=False,
    )
    op.create_index(
        "ix_social_conn_attempts_ref",
        "social_account_connection_attempts",
        ["provider_connection_reference"],
        unique=False,
    )


def downgrade() -> None:
    """Drop social account tables and enums."""
    op.drop_table("social_account_connection_attempts")
    op.drop_table("social_account_assignments")
    op.drop_table("social_accounts")

    postgresql.ENUM(name="connection_attempt_status_enum").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="social_account_status_enum").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="social_platform_enum").drop(op.get_bind(), checkfirst=True)
