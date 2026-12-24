from datetime import datetime, timedelta, timezone
import hmac
import json
import logging
import secrets
from typing import Any
from urllib.parse import urlencode
import uuid

from fastapi import HTTPException, status
from redis.exceptions import RedisError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.infrastructure.rate_limiter import check_rate_limit
from app.infrastructure.redis import get_redis_client
from app.integrations.base import IntegrationError
from app.integrations.composio.auth import derive_provider_user_id
from app.integrations.composio.service import ComposioIntegrationService
from app.modules.audit.service import AuditOutcome, AuditService, OrganizationAuditEventType
from app.modules.notifications.models import (
    NotificationCategory,
    NotificationSeverity,
    NotificationType,
)
from app.modules.notifications.recipients import resolve_social_account_managers
from app.modules.notifications.triggers import notify_safely
from app.modules.auth.dependencies import AuthContext
from app.modules.organizations.dependencies import OrgContext
from app.modules.organizations.models import Membership, MembershipRole, MembershipStatus
from app.modules.organizations.repository import OrganizationRepository
from app.modules.permissions.service import PermissionService
from app.modules.social_accounts.models import (
    ConnectionAttemptStatus,
    SocialAccount,
    SocialAccountConnectionAttempt,
    SocialAccountStatus,
    SocialPlatform,
)
from app.modules.social_accounts.permissions import (
    authorize_social_account_access,
    compute_allowed_actions,
)
from app.modules.social_accounts.repository import SocialAccountRepository
from app.modules.social_accounts.schemas import (
    AccountActivityItem,
    AccountAssignmentsResponse,
    AssignedMemberPreview,
    ConnectAccountResponse,
    ConnectionAttemptResponse,
    EligibleMemberTarget,
    MemberSocialAccountItem,
    MemberSocialAccountsResponse,
    PlatformListResponse,
    PlatformStatusItem,
    SocialAccountDetailResponse,
    SocialAccountListResponse,
    SocialAccountResponse,
    SocialAccountSummaryResponse,
)

logger = logging.getLogger(__name__)


def _account_cache_key(organization_id: uuid.UUID, account_id: uuid.UUID) -> str:
    return f"soc_acct:{organization_id}:{account_id}"


def _attempt_nonce_key(attempt_id: uuid.UUID) -> str:
    return f"soc_attempt_nonce:{attempt_id}"


def _serialize_account(
    account: SocialAccount,
    *,
    effective_perms: set[str],
    membership: Membership,
) -> SocialAccountResponse:
    connected_by_name = (
        account.connected_by_user.full_name
        if getattr(account, "connected_by_user", None) is not None
        else None
    )
    assigned_count = len(account.assignments) if hasattr(account, "assignments") and account.assignments is not None else 0
    return SocialAccountResponse(
        id=account.id,
        organization_id=account.organization_id,
        platform=account.platform,
        provider=account.provider,
        account_name=account.account_name,
        username=account.username,
        profile_image_url=account.profile_image_url,
        account_type=account.account_type,
        status=account.status,
        connected_by=account.connected_by,
        connected_by_name=connected_by_name,
        capabilities=dict(account.capabilities or {}),
        connected_at=account.connected_at,
        last_synced_at=account.last_synced_at,
        disconnected_at=account.disconnected_at,
        assigned_member_count=assigned_count,
        allowed_actions=compute_allowed_actions(effective_perms, membership, account),
    )


async def _invalidate_account_cache(organization_id: uuid.UUID, account_id: uuid.UUID) -> None:
    try:
        redis = get_redis_client()
        await redis.delete(_account_cache_key(organization_id, account_id))
    except RedisError:
        logger.debug("Redis unavailable while invalidating social account cache", exc_info=True)


async def _enforce_rate_limit(
    *,
    key: str,
    max_attempts: int,
    window_seconds: int,
    detail: str,
) -> None:
    result = await check_rate_limit(key, max_attempts, window_seconds)
    if not result.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=detail,
            headers={"Retry-After": str(result.retry_after)},
        )


def _raise_from_integration_error(exc: IntegrationError) -> None:
    headers = {"Retry-After": str(exc.retry_after)} if exc.retry_after else None
    raise HTTPException(
        status_code=exc.status_code,
        detail={"message": exc.message, "code": exc.sanitized_code},
        headers=headers,
    ) from exc


class SocialAccountService:
    """Organization-scoped social media account and Composio integration service."""

    def __init__(
        self,
        db: AsyncSession,
        integration: ComposioIntegrationService | None = None,
    ) -> None:
        self.db = db
        self.repo = SocialAccountRepository(db)
        self.org_repo = OrganizationRepository(db)
        self.perm_service = PermissionService(db)
        self.audit = AuditService(db)
        self.integration = integration or ComposioIntegrationService()

    async def _scoped_membership_filter(
        self,
        ctx: OrgContext,
        effective_perms: set[str],
    ) -> uuid.UUID | None:
        """Return membership_id filter when caller is restricted to assigned accounts."""
        if ctx.membership.role == MembershipRole.OWNER:
            return None
        if ctx.membership.role == MembershipRole.ADMIN and (
            "social_accounts.manage" in effective_perms
            or "social_accounts.assign" in effective_perms
        ):
            return None
        return ctx.membership.id

    async def list_platforms(self, ctx: OrgContext) -> PlatformListResponse:
        effective = await self.perm_service.get_effective_permissions(ctx.membership, authoritative=True)
        scoped_mid = await self._scoped_membership_filter(ctx, effective)
        counts = await self.repo.count_by_platform(
            ctx.organization.id,
            assigned_membership_id=scoped_mid,
        )
        availability = self.integration.list_platform_availability()
        items = [
            PlatformStatusItem(
                platform=item.descriptor.platform,
                display_name=item.descriptor.display_name,
                toolkit_slug=item.descriptor.toolkit_slug,
                account_target_label=item.descriptor.account_target_label,
                requires_custom_credentials=item.descriptor.requires_custom_credentials,
                configured=item.configured,
                configuration_reason=item.configuration_reason,
                description=item.descriptor.description,
                connected_count=counts.get(item.descriptor.platform, 0),
            )
            for item in availability
        ]
        return PlatformListResponse(items=items)

    async def get_summary(self, ctx: OrgContext) -> SocialAccountSummaryResponse:
        effective = await self.perm_service.get_effective_permissions(ctx.membership, authoritative=True)
        scoped_mid = await self._scoped_membership_filter(ctx, effective)
        counts = await self.repo.get_summary_counts(
            ctx.organization.id,
            assigned_membership_id=scoped_mid,
        )
        return SocialAccountSummaryResponse(**counts)

    async def list_accounts(
        self,
        ctx: OrgContext,
        *,
        search: str | None = None,
        platform: SocialPlatform | None = None,
        status_filter: SocialAccountStatus | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> SocialAccountListResponse:
        effective = await self.perm_service.get_effective_permissions(ctx.membership, authoritative=True)
        scoped_mid = await self._scoped_membership_filter(ctx, effective)
        rows, total = await self.repo.list_accounts(
            ctx.organization.id,
            assigned_membership_id=scoped_mid,
            search=search,
            platform=platform,
            status_filter=status_filter,
            page=page,
            page_size=page_size,
        )
        summary_counts = await self.repo.get_summary_counts(
            ctx.organization.id,
            assigned_membership_id=scoped_mid,
        )
        total_pages = max(1, (total + page_size - 1) // page_size)
        return SocialAccountListResponse(
            items=[
                _serialize_account(row, effective_perms=effective, membership=ctx.membership)
                for row in rows
            ],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            summary=SocialAccountSummaryResponse(**summary_counts),
        )

    async def get_account_detail(
        self,
        ctx: OrgContext,
        account_id: uuid.UUID,
    ) -> SocialAccountDetailResponse:
        account = await self.repo.get_account_by_id(
            ctx.organization.id,
            account_id,
            include_assignments=True,
        )
        if account is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Social account not found.",
            )
        effective = await authorize_social_account_access(
            self.db,
            ctx,
            account,
            "social_accounts.view",
        )

        # Cache non-sensitive metadata in Redis (never used as authorization source)
        settings = get_settings()
        try:
            redis = get_redis_client()
            await redis.setex(
                _account_cache_key(ctx.organization.id, account.id),
                settings.SOCIAL_ACCOUNT_SYNC_CACHE_TTL,
                json.dumps(
                    {
                        "account_name": account.account_name,
                        "username": account.username,
                        "status": str(account.status),
                    }
                ),
            )
        except RedisError:
            logger.debug("Redis unavailable while caching account metadata", exc_info=True)

        base = _serialize_account(account, effective_perms=effective, membership=ctx.membership)
        assigned_members: list[AssignedMemberPreview] = []
        if ctx.membership.role in (MembershipRole.OWNER, MembershipRole.ADMIN):
            for assignment in account.assignments:
                m = assignment.membership
                if m is None or m.user is None or m.status != MembershipStatus.ACTIVE:
                    continue
                assigned_members.append(
                    AssignedMemberPreview(
                        membership_id=m.id,
                        user_id=m.user_id,
                        full_name=m.user.full_name,
                        email=m.user.email,
                        role=str(m.role),
                        member_type=str(m.member_type) if m.member_type else None,
                        assigned_at=assignment.assigned_at,
                    )
                )

        events = await self.repo.list_account_audit_events(ctx.organization.id, account.id)
        recent_activity = [
            AccountActivityItem(
                id=ev.id,
                action=ev.action,
                outcome=ev.outcome,
                actor_name=ev.actor_name_snapshot,
                actor_role=ev.actor_role_at_event,
                created_at=ev.created_at,
                metadata=dict(ev.event_metadata or {}),
            )
            for ev in events
        ]

        return SocialAccountDetailResponse(
            **base.model_dump(),
            platform_account_id=account.platform_account_id,
            metadata=dict(account.account_metadata or {}),
            assigned_members=assigned_members,
            recent_activity=recent_activity,
        )

    async def initiate_connection(
        self,
        ctx: OrgContext,
        platform: SocialPlatform,
        *,
        reconnect_account: SocialAccount | None = None,
    ) -> ConnectAccountResponse:
        settings = get_settings()
        if reconnect_account is not None:
            await _enforce_rate_limit(
                key=f"rl:social:reconnect:{ctx.organization.id}:{ctx.auth.user.id}",
                max_attempts=settings.SOCIAL_ACCOUNT_RECONNECT_RATE_LIMIT,
                window_seconds=settings.SOCIAL_ACCOUNT_RECONNECT_RATE_LIMIT_WINDOW_SECONDS,
                detail="Too many reconnection attempts. Please try again later.",
            )
        else:
            await _enforce_rate_limit(
                key=f"rl:social:connect:{ctx.organization.id}:{ctx.auth.user.id}",
                max_attempts=settings.SOCIAL_ACCOUNT_CONNECT_RATE_LIMIT,
                window_seconds=settings.SOCIAL_ACCOUNT_CONNECT_RATE_LIMIT_WINDOW_SECONDS,
                detail="Too many social account connection attempts. Please try again later.",
            )

        provider_user_id = derive_provider_user_id(ctx.organization.id, ctx.auth.user.id)
        state_nonce = secrets.token_urlsafe(32)
        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(seconds=settings.SOCIAL_ACCOUNT_CONNECT_ATTEMPT_TTL_SECONDS)

        attempt = SocialAccountConnectionAttempt(
            organization_id=ctx.organization.id,
            initiated_by=ctx.auth.user.id,
            session_id=ctx.auth.session_id,
            platform=platform,
            provider_user_id=provider_user_id,
            provider_auth_config_id=self.integration.get_auth_config_id(platform) or None,
            reconnect_account_id=reconnect_account.id if reconnect_account else None,
            state_nonce=state_nonce,
            status=ConnectionAttemptStatus.PENDING,
            expires_at=expires_at,
        )
        await self.repo.create_connection_attempt(attempt)

        try:
            redis = get_redis_client()
            await redis.setex(
                _attempt_nonce_key(attempt.id),
                settings.SOCIAL_ACCOUNT_CONNECT_ATTEMPT_TTL_SECONDS,
                state_nonce,
            )
        except RedisError:
            logger.debug("Redis unavailable while storing attempt nonce", exc_info=True)

        callback_params = urlencode({"attempt_id": str(attempt.id), "state": state_nonce})
        separator = "&" if "?" in settings.COMPOSIO_CALLBACK_URL else "?"
        callback_url = f"{settings.COMPOSIO_CALLBACK_URL}{separator}{callback_params}"
        alias = f"org_{ctx.organization.id.hex[:8]}_{platform.value.lower()}_{attempt.id.hex[:8]}"

        try:
            link_result = await self.integration.initiate_connection(
                platform=platform,
                provider_user_id=provider_user_id,
                callback_url=callback_url,
                alias=alias,
            )
        except IntegrationError as exc:
            attempt.status = ConnectionAttemptStatus.FAILED
            attempt.sanitized_error_code = exc.sanitized_code
            attempt.completed_at = datetime.now(timezone.utc)
            await self.audit.record_organization_event(
                organization_id=ctx.organization.id,
                actor_id=ctx.auth.user.id,
                actor_membership_id=ctx.membership.id,
                actor_role_at_event=str(ctx.membership.role),
                actor_name_snapshot=ctx.auth.user.full_name,
                actor_email_snapshot=ctx.auth.user.email,
                event_type=OrganizationAuditEventType.SOCIAL_ACCOUNT_CONNECTION_FAILED,
                resource_type="social_account_connection_attempt",
                resource_id=str(attempt.id),
                outcome=AuditOutcome.FAILURE,
                metadata={"platform": str(platform), "error_code": exc.sanitized_code},
            )
            await self.db.commit()
            _raise_from_integration_error(exc)

        attempt.provider_connection_reference = link_result.connection_reference
        await self.audit.record_organization_event(
            organization_id=ctx.organization.id,
            actor_id=ctx.auth.user.id,
            actor_membership_id=ctx.membership.id,
            actor_role_at_event=str(ctx.membership.role),
            actor_name_snapshot=ctx.auth.user.full_name,
            actor_email_snapshot=ctx.auth.user.email,
            event_type=OrganizationAuditEventType.SOCIAL_ACCOUNT_CONNECTION_STARTED,
            resource_type="social_account_connection_attempt",
            resource_id=str(attempt.id),
            outcome=AuditOutcome.SUCCESS,
            metadata={
                "platform": str(platform),
                "is_reconnect": reconnect_account is not None,
            },
        )
        await self.db.commit()

        return ConnectAccountResponse(
            attempt_id=attempt.id,
            platform=platform,
            redirect_url=link_result.redirect_url,
            expires_at=expires_at,
            status=attempt.status,
        )

    async def get_connection_attempt(
        self,
        ctx: OrgContext,
        attempt_id: uuid.UUID,
    ) -> ConnectionAttemptResponse:
        await self.repo.expire_stale_attempts(ctx.organization.id)
        attempt = await self.repo.get_connection_attempt(
            attempt_id,
            organization_id=ctx.organization.id,
        )
        if attempt is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Connection attempt not found.",
            )
        effective = await self.perm_service.get_effective_permissions(ctx.membership, authoritative=True)
        connected_accounts: list[SocialAccountResponse] = []
        if attempt.status == ConnectionAttemptStatus.COMPLETED:
            rows, _ = await self.repo.list_accounts(
                ctx.organization.id,
                platform=attempt.platform,
                page=1,
                page_size=20,
            )
            connected_accounts = [
                _serialize_account(r, effective_perms=effective, membership=ctx.membership)
                for r in rows
                if r.status != SocialAccountStatus.DISCONNECTED
            ]
        await self.db.commit()
        return ConnectionAttemptResponse(
            id=attempt.id,
            organization_id=attempt.organization_id,
            platform=attempt.platform,
            status=attempt.status,
            sanitized_error_code=attempt.sanitized_error_code,
            reconnect_account_id=attempt.reconnect_account_id,
            created_at=attempt.created_at,
            expires_at=attempt.expires_at,
            completed_at=attempt.completed_at,
            connected_accounts=connected_accounts,
        )

    async def handle_callback(
        self,
        *,
        auth_ctx: AuthContext,
        attempt_id: uuid.UUID,
        state: str,
        session_uri: str | None = None,
        connected_account_id: str | None = None,
        error: str | None = None,
        status_param: str | None = None,
    ) -> ConnectionAttemptResponse:
        attempt = await self.repo.get_connection_attempt(attempt_id)
        if attempt is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Connection attempt not found.",
            )

        # Verify returning user & session match the initiating actor
        if attempt.initiated_by != auth_ctx.user.id or attempt.session_id != auth_ctx.session_id:
            await self.audit.record_independent_organization_event(
                organization_id=attempt.organization_id,
                actor_id=auth_ctx.user.id,
                actor_role_at_event=None,
                actor_name_snapshot=auth_ctx.user.full_name,
                actor_email_snapshot=auth_ctx.user.email,
                event_type=OrganizationAuditEventType.UNAUTHORIZED_SOCIAL_ACCOUNT_ACCESS,
                resource_type="social_account_connection_attempt",
                resource_id=str(attempt.id),
                outcome=AuditOutcome.DENIED,
                metadata={"reason": "callback_identity_or_session_mismatch"},
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Callback identity verification failed.",
            )

        # Revalidate active membership & permission at completion time
        membership = await self.org_repo.get_membership(attempt.organization_id, auth_ctx.user.id)
        if membership is None or membership.status != MembershipStatus.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Active organization membership is required to complete connection.",
            )
        required_perm = (
            "social_accounts.reconnect"
            if attempt.reconnect_account_id is not None
            else "social_accounts.connect"
        )
        effective = await self.perm_service.get_effective_permissions(membership, authoritative=True)
        if required_perm not in effective:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required permission: {required_perm}",
            )

        # Replay & expiry checks
        if attempt.status != ConnectionAttemptStatus.PENDING:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Connection attempt has already been finalized.",
            )

        now = datetime.now(timezone.utc)
        if attempt.expires_at < now:
            attempt.status = ConnectionAttemptStatus.EXPIRED
            attempt.sanitized_error_code = "ATTEMPT_EXPIRED"
            attempt.completed_at = now
            await self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_410_GONE,
                detail="Connection attempt has expired.",
            )

        if not hmac.compare_digest(attempt.state_nonce, state):
            attempt.status = ConnectionAttemptStatus.FAILED
            attempt.sanitized_error_code = "INVALID_STATE"
            attempt.completed_at = now
            await self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid callback state parameter.",
            )

        # Consume Redis nonce if present
        try:
            redis = get_redis_client()
            await redis.delete(_attempt_nonce_key(attempt.id))
        except RedisError:
            pass

        # Handle explicit cancellation or provider error
        if error or (status_param and status_param.lower() in ("cancelled", "canceled", "denied", "failed")):
            is_cancel = (error or "").lower() in ("access_denied", "user_cancelled") or (
                status_param or ""
            ).lower() in ("cancelled", "canceled", "denied")
            attempt.status = (
                ConnectionAttemptStatus.CANCELLED if is_cancel else ConnectionAttemptStatus.FAILED
            )
            attempt.sanitized_error_code = "USER_CANCELLED" if is_cancel else "PROVIDER_AUTH_FAILED"
            attempt.completed_at = now
            await self.audit.record_organization_event(
                organization_id=attempt.organization_id,
                actor_id=auth_ctx.user.id,
                actor_membership_id=membership.id,
                actor_role_at_event=str(membership.role),
                actor_name_snapshot=auth_ctx.user.full_name,
                actor_email_snapshot=auth_ctx.user.email,
                event_type=OrganizationAuditEventType.SOCIAL_ACCOUNT_CONNECTION_FAILED,
                resource_type="social_account_connection_attempt",
                resource_id=str(attempt.id),
                outcome=AuditOutcome.FAILURE,
                metadata={
                    "platform": str(attempt.platform),
                    "error_code": attempt.sanitized_error_code,
                },
            )
            await self.db.commit()
            return ConnectionAttemptResponse(
                id=attempt.id,
                organization_id=attempt.organization_id,
                platform=attempt.platform,
                status=attempt.status,
                sanitized_error_code=attempt.sanitized_error_code,
                reconnect_account_id=attempt.reconnect_account_id,
                created_at=attempt.created_at,
                expires_at=attempt.expires_at,
                completed_at=attempt.completed_at,
                connected_accounts=[],
            )

        # Complete OAuth via Composio
        try:
            if session_uri:
                completion = await self.integration.complete_callback(
                    provider_user_id=attempt.provider_user_id,
                    session_uri=session_uri,
                )
                resolved_connected_id = completion.connected_account_id
            elif connected_account_id:
                resolved_connected_id = connected_account_id
            else:
                raise IntegrationError(
                    "MISSING_CALLBACK_VERIFICATION_PARAMS",
                    "Missing callback verification parameters from provider.",
                    status_code=400,
                )

            raw_account = await self.integration.fetch_connected_account(resolved_connected_id)
            provider_status = str(raw_account.get("status") or "").upper()
            if provider_status and provider_status not in ("ACTIVE", "CONNECTED", "INITIALIZED"):
                raise IntegrationError(
                    "PROVIDER_ACCOUNT_INACTIVE",
                    "The provider connection is not active.",
                    status_code=400,
                )

            targets = await self.integration.discover_targets(
                platform=attempt.platform,
                provider_user_id=attempt.provider_user_id,
                connected_account_id=resolved_connected_id,
                raw_account=raw_account,
            )
        except IntegrationError as exc:
            attempt.status = ConnectionAttemptStatus.FAILED
            attempt.sanitized_error_code = exc.sanitized_code
            attempt.completed_at = datetime.now(timezone.utc)
            await self.audit.record_organization_event(
                organization_id=attempt.organization_id,
                actor_id=auth_ctx.user.id,
                actor_membership_id=membership.id,
                actor_role_at_event=str(membership.role),
                actor_name_snapshot=auth_ctx.user.full_name,
                actor_email_snapshot=auth_ctx.user.email,
                event_type=OrganizationAuditEventType.SOCIAL_ACCOUNT_CONNECTION_FAILED,
                resource_type="social_account_connection_attempt",
                resource_id=str(attempt.id),
                outcome=AuditOutcome.FAILURE,
                metadata={"platform": str(attempt.platform), "error_code": exc.sanitized_code},
            )
            await self.db.commit()
            _raise_from_integration_error(exc)

        saved_accounts: list[SocialAccount] = []
        if attempt.reconnect_account_id is not None:
            existing_account = await self.repo.get_account_by_id(
                attempt.organization_id,
                attempt.reconnect_account_id,
            )
            if existing_account is None:
                attempt.status = ConnectionAttemptStatus.FAILED
                attempt.sanitized_error_code = "RECONNECT_TARGET_MISSING"
                attempt.completed_at = now
                await self.db.commit()
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Target social account for reconnection no longer exists.",
                )
            matching_target = next(
                (t for t in targets if t.platform_account_id == existing_account.platform_account_id),
                None,
            )
            if matching_target is None:
                attempt.status = ConnectionAttemptStatus.FAILED
                attempt.sanitized_error_code = "RECONNECT_IDENTITY_MISMATCH"
                attempt.completed_at = now
                await self.audit.record_organization_event(
                    organization_id=attempt.organization_id,
                    actor_id=auth_ctx.user.id,
                    actor_membership_id=membership.id,
                    actor_role_at_event=str(membership.role),
                    actor_name_snapshot=auth_ctx.user.full_name,
                    actor_email_snapshot=auth_ctx.user.email,
                    event_type=OrganizationAuditEventType.SOCIAL_ACCOUNT_CONNECTION_FAILED,
                    resource_type="social_account",
                    resource_id=str(existing_account.id),
                    outcome=AuditOutcome.FAILURE,
                    metadata={
                        "platform": str(attempt.platform),
                        "error_code": "RECONNECT_IDENTITY_MISMATCH",
                    },
                )
                await self.db.commit()
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail={
                        "message": "Reconnected account does not match the original social account.",
                        "code": "RECONNECT_IDENTITY_MISMATCH",
                    },
                )

            existing_account.connected_account_id = resolved_connected_id
            existing_account.provider_user_id = attempt.provider_user_id
            existing_account.provider_auth_config_id = attempt.provider_auth_config_id
            existing_account.account_name = matching_target.account_name
            existing_account.username = matching_target.username
            existing_account.profile_image_url = matching_target.profile_image_url
            existing_account.account_type = matching_target.account_type
            existing_account.capabilities = matching_target.capabilities
            existing_account.account_metadata = matching_target.metadata
            existing_account.status = SocialAccountStatus.CONNECTED
            existing_account.disconnected_at = None
            existing_account.last_synced_at = now
            saved_accounts.append(existing_account)
            await _invalidate_account_cache(attempt.organization_id, existing_account.id)
            await self.audit.record_organization_event(
                organization_id=attempt.organization_id,
                actor_id=auth_ctx.user.id,
                actor_membership_id=membership.id,
                actor_role_at_event=str(membership.role),
                actor_name_snapshot=auth_ctx.user.full_name,
                actor_email_snapshot=auth_ctx.user.email,
                event_type=OrganizationAuditEventType.SOCIAL_ACCOUNT_RECONNECTED,
                resource_type="social_account",
                resource_id=str(existing_account.id),
                outcome=AuditOutcome.SUCCESS,
                metadata={"platform": str(attempt.platform)},
            )
        else:
            for target in targets:
                dup = await self.repo.get_active_by_target(
                    attempt.organization_id,
                    attempt.platform,
                    target.platform_account_id,
                )
                if dup is not None:
                    attempt.status = ConnectionAttemptStatus.FAILED
                    attempt.sanitized_error_code = "DUPLICATE_ACCOUNT"
                    attempt.completed_at = now
                    await self.db.commit()
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail={
                            "message": f"{target.account_name} is already connected to this organization.",
                            "code": "DUPLICATE_ACCOUNT",
                        },
                    )
                new_account = SocialAccount(
                    organization_id=attempt.organization_id,
                    platform=attempt.platform,
                    provider="composio",
                    provider_user_id=attempt.provider_user_id,
                    provider_auth_config_id=attempt.provider_auth_config_id,
                    connected_account_id=resolved_connected_id,
                    platform_account_id=target.platform_account_id,
                    account_name=target.account_name,
                    username=target.username,
                    profile_image_url=target.profile_image_url,
                    account_type=target.account_type,
                    status=SocialAccountStatus.CONNECTED,
                    connected_by=auth_ctx.user.id,
                    capabilities=target.capabilities,
                    account_metadata=target.metadata,
                    connected_at=now,
                    last_synced_at=now,
                )
                self.db.add(new_account)
                await self.db.flush()
                saved_accounts.append(new_account)
                await self.audit.record_organization_event(
                    organization_id=attempt.organization_id,
                    actor_id=auth_ctx.user.id,
                    actor_membership_id=membership.id,
                    actor_role_at_event=str(membership.role),
                    actor_name_snapshot=auth_ctx.user.full_name,
                    actor_email_snapshot=auth_ctx.user.email,
                    event_type=OrganizationAuditEventType.SOCIAL_ACCOUNT_CONNECTED,
                    resource_type="social_account",
                    resource_id=str(new_account.id),
                    outcome=AuditOutcome.SUCCESS,
                    metadata={
                        "platform": str(attempt.platform),
                        "account_name": new_account.account_name,
                    },
                )

        attempt.status = ConnectionAttemptStatus.COMPLETED
        attempt.completed_at = now
        await self.db.commit()

        if saved_accounts:
            managers = await resolve_social_account_managers(self.db, attempt.organization_id)
            for acc in saved_accounts:
                await notify_safely(
                    self.db,
                    organization_id=attempt.organization_id,
                    recipient_user_ids=managers,
                    actor_user_id=auth_ctx.user.id,
                    event_id=f"social_account:connected:{acc.id}",
                    notification_type=NotificationType.SOCIAL_ACCOUNT_CONNECTED,
                    category=NotificationCategory.SOCIAL_ACCOUNTS,
                    severity=NotificationSeverity.SUCCESS,
                    title="Social account connected",
                    message=f"{acc.account_name} ({str(acc.platform).title()}) is now connected.",
                    resource_type="social_account",
                    resource_id=str(acc.id),
                    commit_and_broadcast=True,
                )

        return ConnectionAttemptResponse(
            id=attempt.id,
            organization_id=attempt.organization_id,
            platform=attempt.platform,
            status=attempt.status,
            sanitized_error_code=None,
            reconnect_account_id=attempt.reconnect_account_id,
            created_at=attempt.created_at,
            expires_at=attempt.expires_at,
            completed_at=attempt.completed_at,
            connected_accounts=[
                _serialize_account(acc, effective_perms=effective, membership=membership)
                for acc in saved_accounts
            ],
        )

    async def sync_account(
        self,
        ctx: OrgContext,
        account_id: uuid.UUID,
    ) -> SocialAccountResponse:
        settings = get_settings()
        await _enforce_rate_limit(
            key=f"rl:social:sync:{ctx.organization.id}:{account_id}",
            max_attempts=settings.SOCIAL_ACCOUNT_SYNC_RATE_LIMIT,
            window_seconds=settings.SOCIAL_ACCOUNT_SYNC_RATE_LIMIT_WINDOW_SECONDS,
            detail="Too many synchronization requests. Please try again later.",
        )

        account = await self.repo.get_account_by_id(
            ctx.organization.id,
            account_id,
            include_assignments=True,
        )
        if account is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Social account not found.",
            )
        effective = await authorize_social_account_access(
            self.db,
            ctx,
            account,
            "social_accounts.sync",
        )
        if account.status == SocialAccountStatus.DISCONNECTED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Disconnected accounts cannot be synchronized. Reconnect the account first.",
            )

        try:
            raw_account = await self.integration.fetch_connected_account(
                account.connected_account_id
            )
            provider_status = str(raw_account.get("status") or "").upper()
            if provider_status in ("EXPIRED", "FAILED", "REVOKED", "INACTIVE"):
                account.status = SocialAccountStatus.RECONNECT_REQUIRED
                await _invalidate_account_cache(ctx.organization.id, account.id)
                await self.db.commit()
                return _serialize_account(account, effective_perms=effective, membership=ctx.membership)

            targets = await self.integration.discover_targets(
                platform=account.platform,
                provider_user_id=account.provider_user_id,
                connected_account_id=account.connected_account_id,
                raw_account=raw_account,
            )
        except IntegrationError as exc:
            if exc.sanitized_code == "PROVIDER_AUTHORIZATION_INVALID":
                account.status = SocialAccountStatus.RECONNECT_REQUIRED
                await _invalidate_account_cache(ctx.organization.id, account.id)
                await self.db.commit()
            _raise_from_integration_error(exc)

        matched = next(
            (t for t in targets if t.platform_account_id == account.platform_account_id),
            targets[0] if targets else None,
        )
        now = datetime.now(timezone.utc)
        if matched is not None:
            account.account_name = matched.account_name
            account.username = matched.username
            account.profile_image_url = matched.profile_image_url
            account.account_type = matched.account_type
            account.capabilities = matched.capabilities
            account.account_metadata = matched.metadata
        account.status = SocialAccountStatus.CONNECTED
        account.last_synced_at = now

        await self.audit.record_organization_event(
            organization_id=ctx.organization.id,
            actor_id=ctx.auth.user.id,
            actor_membership_id=ctx.membership.id,
            actor_role_at_event=str(ctx.membership.role),
            actor_name_snapshot=ctx.auth.user.full_name,
            actor_email_snapshot=ctx.auth.user.email,
            event_type=OrganizationAuditEventType.SOCIAL_ACCOUNT_SYNCED,
            resource_type="social_account",
            resource_id=str(account.id),
            outcome=AuditOutcome.SUCCESS,
            metadata={"platform": str(account.platform)},
        )
        await _invalidate_account_cache(ctx.organization.id, account.id)
        await self.db.commit()

        return _serialize_account(account, effective_perms=effective, membership=ctx.membership)

    async def initiate_reconnect(
        self,
        ctx: OrgContext,
        account_id: uuid.UUID,
    ) -> ConnectAccountResponse:
        account = await self.repo.get_account_by_id(ctx.organization.id, account_id)
        if account is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Social account not found.",
            )
        await authorize_social_account_access(
            self.db,
            ctx,
            account,
            "social_accounts.reconnect",
        )
        return await self.initiate_connection(
            ctx,
            account.platform,
            reconnect_account=account,
        )

    async def disconnect_account(
        self,
        ctx: OrgContext,
        account_id: uuid.UUID,
    ) -> SocialAccountResponse:
        account = await self.repo.get_account_by_id(
            ctx.organization.id,
            account_id,
            include_assignments=True,
        )
        if account is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Social account not found.",
            )
        effective = await authorize_social_account_access(
            self.db,
            ctx,
            account,
            "social_accounts.disconnect",
        )
        if account.status == SocialAccountStatus.DISCONNECTED:
            return _serialize_account(account, effective_perms=effective, membership=ctx.membership)

        shared_count = await self.repo.count_active_by_connected_account_id(
            ctx.organization.id,
            account.connected_account_id,
            exclude_account_id=account.id,
        )
        if shared_count == 0:
            try:
                await self.integration.revoke_connected_account(
                    account.connected_account_id,
                    revoke_on_delete=True,
                )
            except IntegrationError:
                logger.warning(
                    "Provider revocation failed during disconnect for account %s",
                    account.id,
                )

        now = datetime.now(timezone.utc)
        account.status = SocialAccountStatus.DISCONNECTED
        account.disconnected_at = now
        await self.audit.record_organization_event(
            organization_id=ctx.organization.id,
            actor_id=ctx.auth.user.id,
            actor_membership_id=ctx.membership.id,
            actor_role_at_event=str(ctx.membership.role),
            actor_name_snapshot=ctx.auth.user.full_name,
            actor_email_snapshot=ctx.auth.user.email,
            event_type=OrganizationAuditEventType.SOCIAL_ACCOUNT_DISCONNECTED,
            resource_type="social_account",
            resource_id=str(account.id),
            outcome=AuditOutcome.SUCCESS,
            metadata={"platform": str(account.platform), "account_name": account.account_name},
        )
        await _invalidate_account_cache(ctx.organization.id, account.id)
        await self.db.commit()
        managers = await resolve_social_account_managers(
            self.db, ctx.organization.id, social_account_id=account.id
        )
        await notify_safely(
            self.db,
            organization_id=ctx.organization.id,
            recipient_user_ids=managers,
            actor_user_id=ctx.auth.user.id,
            event_id=f"social_account:disconnected:{account.id}:{now.isoformat()}",
            notification_type=NotificationType.SOCIAL_ACCOUNT_DISCONNECTED,
            category=NotificationCategory.SOCIAL_ACCOUNTS,
            severity=NotificationSeverity.WARNING,
            title="Social account disconnected",
            message=f"{account.account_name} was disconnected from the workspace.",
            resource_type="social_account",
            resource_id=str(account.id),
            action_type="RECONNECT_ACCOUNT",
            commit_and_broadcast=True,
        )
        return _serialize_account(account, effective_perms=effective, membership=ctx.membership)

    async def get_account_assignments(
        self,
        ctx: OrgContext,
        account_id: uuid.UUID,
    ) -> AccountAssignmentsResponse:
        account = await self.repo.get_account_by_id(
            ctx.organization.id,
            account_id,
            include_assignments=True,
        )
        if account is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Social account not found.",
            )
        effective = await authorize_social_account_access(
            self.db,
            ctx,
            account,
            "social_accounts.assign",
        )
        assigned_ids = {a.membership_id for a in account.assignments}
        memberships = await self.repo.list_active_org_memberships(ctx.organization.id)
        is_owner = ctx.membership.role == MembershipRole.OWNER

        targets: list[EligibleMemberTarget] = []
        for m in memberships:
            if m.user is None:
                continue
            inherent = m.role == MembershipRole.OWNER
            can_modify = not inherent and (is_owner or m.role == MembershipRole.MEMBER)
            targets.append(
                EligibleMemberTarget(
                    membership_id=m.id,
                    user_id=m.user_id,
                    full_name=m.user.full_name,
                    email=m.user.email,
                    role=str(m.role),
                    member_type=str(m.member_type) if m.member_type else None,
                    assigned=True if inherent else (m.id in assigned_ids),
                    is_inherent=inherent,
                    can_modify=can_modify,
                )
            )
        return AccountAssignmentsResponse(
            account=_serialize_account(account, effective_perms=effective, membership=ctx.membership),
            members=targets,
        )

    async def update_account_assignments(
        self,
        ctx: OrgContext,
        account_id: uuid.UUID,
        membership_ids: list[uuid.UUID],
    ) -> AccountAssignmentsResponse:
        account = await self.repo.get_account_by_id(
            ctx.organization.id,
            account_id,
            include_assignments=True,
        )
        if account is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Social account not found.",
            )
        await authorize_social_account_access(
            self.db,
            ctx,
            account,
            "social_accounts.assign",
        )

        memberships = await self.repo.list_active_org_memberships(ctx.organization.id)
        by_id = {m.id: m for m in memberships}
        requested = set(membership_ids)
        current_assigned = {a.membership_id for a in account.assignments}

        is_owner = ctx.membership.role == MembershipRole.OWNER
        final_ids: set[uuid.UUID] = set()

        for mid in requested:
            target = by_id.get(mid)
            if target is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="All assigned members must belong to the same active organization.",
                )
            if target.role == MembershipRole.OWNER:
                continue
            if not is_owner and target.role != MembershipRole.MEMBER:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Administrators can only assign social accounts to ordinary members.",
                )
            final_ids.add(mid)

        # Preserve Admin assignments if actor is an Admin (cannot change another Admin's assignments)
        if not is_owner:
            for existing_mid in current_assigned:
                existing_m = by_id.get(existing_mid)
                if existing_m is not None and existing_m.role == MembershipRole.ADMIN:
                    final_ids.add(existing_mid)

        added = final_ids - current_assigned
        removed = current_assigned - final_ids

        await self.repo.replace_account_assignments(
            ctx.organization.id,
            account.id,
            final_ids,
            ctx.auth.user.id,
        )

        if added:
            await self.audit.record_organization_event(
                organization_id=ctx.organization.id,
                actor_id=ctx.auth.user.id,
                actor_membership_id=ctx.membership.id,
                actor_role_at_event=str(ctx.membership.role),
                actor_name_snapshot=ctx.auth.user.full_name,
                actor_email_snapshot=ctx.auth.user.email,
                event_type=OrganizationAuditEventType.SOCIAL_ACCOUNT_ACCESS_ASSIGNED,
                resource_type="social_account",
                resource_id=str(account.id),
                outcome=AuditOutcome.SUCCESS,
                metadata={"added_membership_ids": [str(x) for x in sorted(added)]},
            )
        if removed:
            await self.audit.record_organization_event(
                organization_id=ctx.organization.id,
                actor_id=ctx.auth.user.id,
                actor_membership_id=ctx.membership.id,
                actor_role_at_event=str(ctx.membership.role),
                actor_name_snapshot=ctx.auth.user.full_name,
                actor_email_snapshot=ctx.auth.user.email,
                event_type=OrganizationAuditEventType.SOCIAL_ACCOUNT_ACCESS_REVOKED,
                resource_type="social_account",
                resource_id=str(account.id),
                outcome=AuditOutcome.SUCCESS,
                metadata={"removed_membership_ids": [str(x) for x in sorted(removed)]},
            )

        await self.db.commit()
        return await self.get_account_assignments(ctx, account_id)

    async def get_member_social_accounts(
        self,
        ctx: OrgContext,
        membership_id: uuid.UUID,
    ) -> MemberSocialAccountsResponse:
        target = await self.org_repo.get_membership_by_id(ctx.organization.id, membership_id)
        if target is None or target.status != MembershipStatus.ACTIVE or target.user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization member not found.",
            )

        is_owner = ctx.membership.role == MembershipRole.OWNER
        if not is_owner and target.role != MembershipRole.MEMBER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Administrators cannot manage another administrator's or owner's social account assignments.",
            )

        effective = await self.perm_service.get_effective_permissions(ctx.membership, authoritative=True)
        scoped_mid = await self._scoped_membership_filter(ctx, effective)
        accounts, _ = await self.repo.list_accounts(
            ctx.organization.id,
            assigned_membership_id=scoped_mid,
            page=1,
            page_size=100,
        )
        assigned_ids = await self.repo.list_assigned_account_ids_for_membership(
            ctx.organization.id,
            target.id,
        )
        inherent = target.role == MembershipRole.OWNER

        return MemberSocialAccountsResponse(
            membership_id=target.id,
            user_id=target.user_id,
            full_name=target.user.full_name,
            email=target.user.email,
            role=str(target.role),
            member_type=str(target.member_type) if target.member_type else None,
            accounts=[
                MemberSocialAccountItem(
                    account=_serialize_account(acc, effective_perms=effective, membership=ctx.membership),
                    assigned=True if inherent else (acc.id in assigned_ids),
                    is_inherent=inherent,
                    can_modify=not inherent,
                )
                for acc in accounts
            ],
        )

    async def update_member_social_accounts(
        self,
        ctx: OrgContext,
        membership_id: uuid.UUID,
        social_account_ids: list[uuid.UUID],
    ) -> MemberSocialAccountsResponse:
        target = await self.org_repo.get_membership_by_id(ctx.organization.id, membership_id)
        if target is None or target.status != MembershipStatus.ACTIVE or target.user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization member not found.",
            )

        is_owner = ctx.membership.role == MembershipRole.OWNER
        if target.role == MembershipRole.OWNER:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Owner access to social accounts is inherent and cannot be modified.",
            )
        if not is_owner and target.role != MembershipRole.MEMBER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Administrators cannot modify another administrator's social account assignments.",
            )

        effective = await self.perm_service.get_effective_permissions(ctx.membership, authoritative=True)
        scoped_mid = await self._scoped_membership_filter(ctx, effective)
        permitted_accounts, _ = await self.repo.list_accounts(
            ctx.organization.id,
            assigned_membership_id=scoped_mid,
            page=1,
            page_size=200,
        )
        permitted_ids = {a.id for a in permitted_accounts}
        requested = set(social_account_ids)

        if not requested.issubset(permitted_ids):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot assign social accounts outside your authorized organization scope.",
            )

        current_assigned = await self.repo.list_assigned_account_ids_for_membership(
            ctx.organization.id,
            target.id,
        )
        # Preserve any assignments outside an Admin's delegated scope if they already existed
        preserved = current_assigned - permitted_ids
        final_ids = requested | preserved

        added = final_ids - current_assigned
        removed = current_assigned - final_ids

        await self.repo.replace_member_assignments(
            ctx.organization.id,
            target.id,
            final_ids,
            ctx.auth.user.id,
        )

        if added:
            await self.audit.record_organization_event(
                organization_id=ctx.organization.id,
                actor_id=ctx.auth.user.id,
                actor_membership_id=ctx.membership.id,
                actor_role_at_event=str(ctx.membership.role),
                actor_name_snapshot=ctx.auth.user.full_name,
                actor_email_snapshot=ctx.auth.user.email,
                event_type=OrganizationAuditEventType.SOCIAL_ACCOUNT_ACCESS_ASSIGNED,
                resource_type="membership",
                resource_id=str(target.id),
                target_user_id=target.user_id,
                outcome=AuditOutcome.SUCCESS,
                metadata={"added_social_account_ids": [str(x) for x in sorted(added)]},
            )
        if removed:
            await self.audit.record_organization_event(
                organization_id=ctx.organization.id,
                actor_id=ctx.auth.user.id,
                actor_membership_id=ctx.membership.id,
                actor_role_at_event=str(ctx.membership.role),
                actor_name_snapshot=ctx.auth.user.full_name,
                actor_email_snapshot=ctx.auth.user.email,
                event_type=OrganizationAuditEventType.SOCIAL_ACCOUNT_ACCESS_REVOKED,
                resource_type="membership",
                resource_id=str(target.id),
                target_user_id=target.user_id,
                outcome=AuditOutcome.SUCCESS,
                metadata={"removed_social_account_ids": [str(x) for x in sorted(removed)]},
            )

        await self.db.commit()
        return await self.get_member_social_accounts(ctx, membership_id)
