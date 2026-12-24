from enum import StrEnum
import logging
from typing import Any
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import AsyncSessionLocal
from app.modules.audit.models import AuthAuditLog, OrganizationAuditEvent

logger = logging.getLogger(__name__)

_SENSITIVE_KEYS = frozenset(
    {
        "password",
        "password_hash",
        "new_password",
        "current_password",
        "access_token",
        "refresh_token",
        "id_token",
        "client_secret",
        "code",
        "authorization",
        "cookie",
        "token",
        "raw_token",
        "token_hash",
        "invitation_token",
        "oauth_secret",
        "secret",
        "api_key",
        "session_uri",
        "redirect_url",
        "callback_url",
    }
)


class AuditEventType(StrEnum):
    USER_REGISTERED = "USER_REGISTERED"
    LOGIN_SUCCESS = "LOGIN_SUCCESS"
    LOGIN_FAILED = "LOGIN_FAILED"
    GOOGLE_LOGIN_SUCCESS = "GOOGLE_LOGIN_SUCCESS"
    GOOGLE_LOGIN_FAILED = "GOOGLE_LOGIN_FAILED"
    GOOGLE_ACCOUNT_LINKED = "GOOGLE_ACCOUNT_LINKED"
    TOKEN_REFRESHED = "TOKEN_REFRESHED"
    REFRESH_TOKEN_REUSE_DETECTED = "REFRESH_TOKEN_REUSE_DETECTED"
    LOGOUT = "LOGOUT"
    LOGOUT_ALL = "LOGOUT_ALL"
    SESSION_REVOKED = "SESSION_REVOKED"
    PASSWORD_CHANGED = "PASSWORD_CHANGED"
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"
    NOTIFICATION_PREFERENCES_UPDATED = "NOTIFICATION_PREFERENCES_UPDATED"


class OrganizationAuditEventType(StrEnum):
    ORGANIZATION_CREATED = "ORGANIZATION_CREATED"
    ORGANIZATION_UPDATED = "ORGANIZATION_UPDATED"
    ORGANIZATION_ARCHIVED = "ORGANIZATION_ARCHIVED"
    ADMIN_CREATED = "ADMIN_CREATED"
    MEMBER_CREATED = "MEMBER_CREATED"
    MEMBER_JOINED = "MEMBER_JOINED"
    MEMBER_UPDATED = "MEMBER_UPDATED"
    MEMBER_SUSPENDED = "MEMBER_SUSPENDED"
    MEMBER_REACTIVATED = "MEMBER_REACTIVATED"
    MEMBER_REMOVED = "MEMBER_REMOVED"
    PERMISSIONS_ASSIGNED = "PERMISSIONS_ASSIGNED"
    PERMISSIONS_UPDATED = "PERMISSIONS_UPDATED"
    PERMISSIONS_REVOKED = "PERMISSIONS_REVOKED"
    PERMISSION_DENIED = "PERMISSION_DENIED"
    UNAUTHORIZED_ACCESS_ATTEMPT = "UNAUTHORIZED_ACCESS_ATTEMPT"
    # Social account integration events
    SOCIAL_ACCOUNT_CONNECTION_STARTED = "SOCIAL_ACCOUNT_CONNECTION_STARTED"
    SOCIAL_ACCOUNT_CONNECTED = "SOCIAL_ACCOUNT_CONNECTED"
    SOCIAL_ACCOUNT_CONNECTION_FAILED = "SOCIAL_ACCOUNT_CONNECTION_FAILED"
    SOCIAL_ACCOUNT_SYNCED = "SOCIAL_ACCOUNT_SYNCED"
    SOCIAL_ACCOUNT_RECONNECTED = "SOCIAL_ACCOUNT_RECONNECTED"
    SOCIAL_ACCOUNT_DISCONNECTED = "SOCIAL_ACCOUNT_DISCONNECTED"
    SOCIAL_ACCOUNT_ACCESS_ASSIGNED = "SOCIAL_ACCOUNT_ACCESS_ASSIGNED"
    SOCIAL_ACCOUNT_ACCESS_REVOKED = "SOCIAL_ACCOUNT_ACCESS_REVOKED"
    UNAUTHORIZED_SOCIAL_ACCOUNT_ACCESS = "UNAUTHORIZED_SOCIAL_ACCOUNT_ACCESS"
    POST_CREATED = "POST_CREATED"
    POST_SUBMITTED_FOR_APPROVAL = "POST_SUBMITTED_FOR_APPROVAL"
    POST_APPROVED = "POST_APPROVED"
    POST_REJECTED = "POST_REJECTED"
    POST_SCHEDULED = "POST_SCHEDULED"
    POST_PUBLISHED = "POST_PUBLISHED"
    PUBLISHING_REQUESTED = "PUBLISHING_REQUESTED"
    SCHEDULE_CREATED = "SCHEDULE_CREATED"
    SCHEDULE_UPDATED = "SCHEDULE_UPDATED"
    PUBLISHING_ATTEMPTED = "PUBLISHING_ATTEMPTED"
    PUBLISHING_SUCCEEDED = "PUBLISHING_SUCCEEDED"
    PUBLISHING_FAILED = "PUBLISHING_FAILED"
    PUBLISHING_RETRY_SCHEDULED = "PUBLISHING_RETRY_SCHEDULED"
    PUBLISHING_MANUAL_RETRY = "PUBLISHING_MANUAL_RETRY"
    PUBLISHING_CANCELLED = "PUBLISHING_CANCELLED"
    PUBLISHING_VERIFICATION_REQUIRED = "PUBLISHING_VERIFICATION_REQUIRED"
    RECURRENCE_CREATED = "RECURRENCE_CREATED"
    RECURRENCE_UPDATED = "RECURRENCE_UPDATED"
    RECURRENCE_PAUSED = "RECURRENCE_PAUSED"
    RECURRENCE_RESUMED = "RECURRENCE_RESUMED"
    RECURRENCE_CANCELLED = "RECURRENCE_CANCELLED"
    CALENDAR_CONFLICT_ACKNOWLEDGED = "CALENDAR_CONFLICT_ACKNOWLEDGED"
    CAMPAIGN_CREATED = "CAMPAIGN_CREATED"
    CAMPAIGN_UPDATED = "CAMPAIGN_UPDATED"
    CAMPAIGN_PAUSED = "CAMPAIGN_PAUSED"
    CAMPAIGN_RESUMED = "CAMPAIGN_RESUMED"
    CAMPAIGN_COMPLETED = "CAMPAIGN_COMPLETED"
    CAMPAIGN_ARCHIVED = "CAMPAIGN_ARCHIVED"
    CAMPAIGN_MEMBER_ASSIGNED = "CAMPAIGN_MEMBER_ASSIGNED"
    CAMPAIGN_MEMBER_REMOVED = "CAMPAIGN_MEMBER_REMOVED"
    CAMPAIGN_ACCOUNTS_UPDATED = "CAMPAIGN_ACCOUNTS_UPDATED"
    CAMPAIGN_POST_ASSOCIATED = "CAMPAIGN_POST_ASSOCIATED"
    CAMPAIGN_POST_REMOVED = "CAMPAIGN_POST_REMOVED"
    ANALYTICS_SYNC_REQUESTED = "ANALYTICS_SYNC_REQUESTED"
    ANALYTICS_SYNC_FAILED = "ANALYTICS_SYNC_FAILED"
    REPORT_GENERATED = "REPORT_GENERATED"
    REPORT_DOWNLOADED = "REPORT_DOWNLOADED"
    REPORT_DELETED = "REPORT_DELETED"
    ANALYTICS_CONFIG_UPDATED = "ANALYTICS_CONFIG_UPDATED"
    NOTIFICATION_PREFERENCES_UPDATED = "NOTIFICATION_PREFERENCES_UPDATED"
    REMINDER_PREFERENCES_UPDATED = "REMINDER_PREFERENCES_UPDATED"


class AuditOutcome(StrEnum):
    SUCCESS = "success"
    FAILURE = "failure"
    BLOCKED = "blocked"
    DENIED = "denied"


def sanitize_audit_payload(payload: dict[str, Any] | None) -> dict[str, Any]:
    """Recursively strip sensitive keys from audit payloads."""
    if not payload:
        return {}
    cleaned: dict[str, Any] = {}
    for key, value in payload.items():
        if str(key).lower() in _SENSITIVE_KEYS:
            continue
        if isinstance(value, dict):
            cleaned[key] = sanitize_audit_payload(value)
        elif isinstance(value, list):
            cleaned[key] = [
                sanitize_audit_payload(item) if isinstance(item, dict) else item
                for item in value
            ]
        else:
            cleaned[key] = value
    return cleaned


class AuditService:
    """Append-only service for recording authentication and organization audit events."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def record_event(
        self,
        *,
        event_type: AuditEventType | str,
        outcome: AuditOutcome | str,
        user_id: uuid.UUID | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AuthAuditLog:
        entry = AuthAuditLog(
            user_id=user_id,
            event_type=str(event_type),
            outcome=str(outcome),
            ip_address=ip_address,
            user_agent=user_agent,
            event_metadata=sanitize_audit_payload(metadata),
        )
        self.db.add(entry)
        await self.db.flush()
        return entry

    async def record_organization_event(
        self,
        *,
        organization_id: uuid.UUID,
        actor_id: uuid.UUID | None = None,
        actor_user_id: uuid.UUID | None = None,
        actor_membership_id: uuid.UUID | None = None,
        actor_role_at_event: str | None = None,
        actor_name_snapshot: str | None = None,
        actor_email_snapshot: str | None = None,
        event_type: OrganizationAuditEventType | str | None = None,
        action: OrganizationAuditEventType | str | None = None,
        resource_type: str,
        resource_id: str | uuid.UUID | None = None,
        target_user_id: uuid.UUID | None = None,
        outcome: AuditOutcome | str = AuditOutcome.SUCCESS,
        old_values: dict[str, Any] | None = None,
        new_values: dict[str, Any] | None = None,
        metadata: dict[str, Any] | None = None,
        request_id: str | None = None,
    ) -> OrganizationAuditEvent:
        resolved_actor_id = actor_user_id if actor_user_id is not None else actor_id
        resolved_action = str(action or event_type or "UNKNOWN")
        entry = OrganizationAuditEvent(
            organization_id=organization_id,
            actor_user_id=resolved_actor_id,
            actor_membership_id=actor_membership_id,
            actor_role_at_event=actor_role_at_event,
            actor_name_snapshot=actor_name_snapshot,
            actor_email_snapshot=actor_email_snapshot,
            action=resolved_action,
            resource_type=resource_type,
            resource_id=str(resource_id) if resource_id is not None else None,
            target_user_id=target_user_id,
            outcome=str(outcome),
            old_values=sanitize_audit_payload(old_values),
            new_values=sanitize_audit_payload(new_values),
            event_metadata=sanitize_audit_payload(metadata),
            request_id=request_id,
        )
        self.db.add(entry)
        await self.db.flush()
        return entry

    async def record_independent_organization_event(
        self,
        *,
        organization_id: uuid.UUID,
        actor_id: uuid.UUID | None = None,
        actor_user_id: uuid.UUID | None = None,
        actor_membership_id: uuid.UUID | None = None,
        actor_role_at_event: str | None = None,
        actor_name_snapshot: str | None = None,
        actor_email_snapshot: str | None = None,
        event_type: OrganizationAuditEventType | str | None = None,
        action: OrganizationAuditEventType | str | None = None,
        resource_type: str,
        resource_id: str | uuid.UUID | None = None,
        target_user_id: uuid.UUID | None = None,
        outcome: AuditOutcome | str = AuditOutcome.DENIED,
        old_values: dict[str, Any] | None = None,
        new_values: dict[str, Any] | None = None,
        metadata: dict[str, Any] | None = None,
        request_id: str | None = None,
    ) -> None:
        """Record a security/denial event in an independent DB transaction so rollbacks never erase it."""
        try:
            async with AsyncSessionLocal() as isolated_db:
                isolated_service = AuditService(isolated_db)
                await isolated_service.record_organization_event(
                    organization_id=organization_id,
                    actor_id=actor_id,
                    actor_user_id=actor_user_id,
                    actor_membership_id=actor_membership_id,
                    actor_role_at_event=actor_role_at_event,
                    actor_name_snapshot=actor_name_snapshot,
                    actor_email_snapshot=actor_email_snapshot,
                    event_type=event_type,
                    action=action,
                    resource_type=resource_type,
                    resource_id=resource_id,
                    target_user_id=target_user_id,
                    outcome=outcome,
                    old_values=old_values,
                    new_values=new_values,
                    metadata=metadata,
                    request_id=request_id,
                )
                await isolated_db.commit()
        except Exception:
            logger.exception("Failed to record independent organization audit event")


async def log_organization_event(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None = None,
    action: OrganizationAuditEventType | str,
    resource_type: str,
    resource_id: str | uuid.UUID | None = None,
    outcome: AuditOutcome | str = AuditOutcome.SUCCESS,
    metadata: dict[str, Any] | None = None,
) -> OrganizationAuditEvent:
    """Convenience helper wrapping AuditService.record_organization_event."""
    return await AuditService(db).record_organization_event(
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        outcome=outcome,
        metadata=metadata,
    )
