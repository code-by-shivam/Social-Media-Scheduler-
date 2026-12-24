from datetime import datetime
from enum import StrEnum
from typing import Any
import uuid

from sqlalchemy import (
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class SocialPlatform(StrEnum):
    """Supported social media platforms."""

    LINKEDIN = "LINKEDIN"
    INSTAGRAM = "INSTAGRAM"
    FACEBOOK = "FACEBOOK"
    TWITTER = "TWITTER"
    PINTEREST = "PINTEREST"


class SocialAccountStatus(StrEnum):
    """Lifecycle status of an organization's social media account."""

    CONNECTED = "CONNECTED"
    PENDING = "PENDING"
    RECONNECT_REQUIRED = "RECONNECT_REQUIRED"
    FAILED = "FAILED"
    DISCONNECTED = "DISCONNECTED"
    CONFIGURATION_REQUIRED = "CONFIGURATION_REQUIRED"


class ConnectionAttemptStatus(StrEnum):
    """Lifecycle status of a short-lived OAuth connection attempt."""

    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    FAILED = "FAILED"
    EXPIRED = "EXPIRED"


class SocialAccount(Base):
    """Organization-scoped social media account or publishing target."""

    __tablename__ = "social_accounts"
    __table_args__ = (
        Index("ix_social_accounts_org_status", "organization_id", "status"),
        Index("ix_social_accounts_org_platform", "organization_id", "platform"),
        Index(
            "uq_social_accounts_active_target",
            "organization_id",
            "platform",
            "platform_account_id",
            unique=True,
            postgresql_where=text("status != 'DISCONNECTED'"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    platform: Mapped[SocialPlatform] = mapped_column(
        SAEnum(SocialPlatform, name="social_platform_enum", create_constraint=True),
        nullable=False,
    )
    provider: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="composio",
    )
    provider_user_id: Mapped[str] = mapped_column(String(128), nullable=False)
    provider_auth_config_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    connected_account_id: Mapped[str] = mapped_column(
        String(128),
        index=True,
        nullable=False,
    )
    platform_account_id: Mapped[str] = mapped_column(String(128), nullable=False)
    account_name: Mapped[str] = mapped_column(String(255), nullable=False)
    username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    profile_image_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    account_type: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="profile",
    )
    status: Mapped[SocialAccountStatus] = mapped_column(
        SAEnum(SocialAccountStatus, name="social_account_status_enum", create_constraint=True),
        nullable=False,
        default=SocialAccountStatus.CONNECTED,
    )
    connected_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    capabilities: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
    )
    account_metadata: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
    )
    connected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    last_synced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    disconnected_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    assignments: Mapped[list["SocialAccountAssignment"]] = relationship(
        back_populates="social_account",
        cascade="all, delete-orphan",
    )
    connected_by_user = relationship("User", foreign_keys=[connected_by], lazy="selectin")


class SocialAccountAssignment(Base):
    """Explicit member-level assignment granting access to a social account."""

    __tablename__ = "social_account_assignments"
    __table_args__ = (
        UniqueConstraint(
            "social_account_id",
            "membership_id",
            name="uq_social_account_assignments_account_membership",
        ),
        Index("ix_social_assignments_org_membership", "organization_id", "membership_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    social_account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("social_accounts.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    membership_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("memberships.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    assigned_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    social_account: Mapped["SocialAccount"] = relationship(back_populates="assignments")
    membership = relationship("Membership", foreign_keys=[membership_id], lazy="selectin")


class SocialAccountConnectionAttempt(Base):
    """Short-lived server-bound OAuth connection attempt."""

    __tablename__ = "social_account_connection_attempts"
    __table_args__ = (
        Index("ix_social_conn_attempts_org_status", "organization_id", "status"),
        Index("ix_social_conn_attempts_ref", "provider_connection_reference"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    initiated_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    platform: Mapped[SocialPlatform] = mapped_column(
        SAEnum(SocialPlatform, name="social_platform_enum", create_constraint=True),
        nullable=False,
    )
    provider_user_id: Mapped[str] = mapped_column(String(128), nullable=False)
    provider_auth_config_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    provider_connection_reference: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
    )
    reconnect_account_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("social_accounts.id", ondelete="SET NULL"),
        nullable=True,
    )
    state_nonce: Mapped[str] = mapped_column(
        String(128),
        unique=True,
        nullable=False,
    )
    status: Mapped[ConnectionAttemptStatus] = mapped_column(
        SAEnum(
            ConnectionAttemptStatus,
            name="connection_attempt_status_enum",
            create_constraint=True,
        ),
        nullable=False,
        default=ConnectionAttemptStatus.PENDING,
    )
    sanitized_error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
