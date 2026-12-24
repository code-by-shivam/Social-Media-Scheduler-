from datetime import UTC, datetime
import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    hash_password,
    normalize_email,
    verify_password,
)
from app.infrastructure.rate_limiter import check_rate_limit, reset_rate_limit
from app.infrastructure.storage import LocalMediaStorageService, ValidatedImage
from app.modules.audit.service import (
    AuditEventType,
    AuditOutcome,
    AuditService,
    OrganizationAuditEventType,
)
from app.modules.notifications.models import (
    NotificationCategory,
    NotificationSeverity,
    NotificationType,
)
from app.modules.notifications.triggers import notify_safely
from app.modules.auth.oauth import (
    GoogleIdentity,
    GoogleOAuthError,
    consume_oauth_state,
    consume_pending_google_registration,
    create_google_authorization_request,
    create_pending_google_registration,
    exchange_code_for_tokens,
    peek_pending_google_registration,
    verify_google_id_token,
)
from app.modules.auth.schemas import (
    ChangePasswordRequest,
    GoogleCompleteRegistrationRequest,
    GooglePendingInfoResponse,
    LoginRequest,
    RegisterRequest,
    SessionResponse,
    TokenResponse,
)
from app.modules.organizations.service import OrganizationService, to_organization_response
from app.modules.sessions.service import (
    InvalidRefreshTokenError,
    RefreshTokenReuseError,
    SessionService,
)
from app.modules.users.models import User
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import UserProfileResponse

_DUMMY_PASSWORD_HASH = hash_password("DummyPasswordForTimingProtection123!")


class GoogleLinkRequiredError(Exception):
    """Raised when a Google login matches an unlinked local email/password account."""


def _to_user_profile(user: User) -> UserProfileResponse:
    google_linked = any(acc.provider == "google" for acc in getattr(user, "oauth_accounts", []))
    return UserProfileResponse(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        avatar_url=user.avatar_url,
        is_active=user.is_active,
        has_password=user.password_hash is not None,
        google_linked=google_linked,
        last_login_at=user.last_login_at,
        created_at=user.created_at,
    )


class AuthService:
    """Orchestrates authentication, registration, OAuth, sessions, and audit logging."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.settings = get_settings()
        self.users = UserRepository(db)
        self.sessions = SessionService(db)
        self.audit = AuditService(db)

    async def _enforce_rate_limit(
        self,
        *,
        key: str,
        max_attempts: int,
        window_seconds: int,
        ip_address: str | None,
        user_agent: str | None,
        action: str,
        user_id: uuid.UUID | None = None,
    ) -> None:
        result = await check_rate_limit(key, max_attempts, window_seconds)
        if not result.allowed:
            await self.audit.record_event(
                event_type=AuditEventType.RATE_LIMIT_EXCEEDED,
                outcome=AuditOutcome.BLOCKED,
                user_id=user_id,
                ip_address=ip_address,
                user_agent=user_agent,
                metadata={"action": action, "retry_after": result.retry_after},
            )
            await self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please try again later.",
                headers={"Retry-After": str(result.retry_after)},
            )

    async def register(
        self,
        payload: RegisterRequest,
        *,
        ip_address: str | None,
        user_agent: str | None,
    ) -> tuple[TokenResponse, str]:
        await self._enforce_rate_limit(
            key=f"rl:register:ip:{ip_address or 'unknown'}",
            max_attempts=self.settings.REGISTER_MAX_ATTEMPTS,
            window_seconds=self.settings.REGISTER_RATE_LIMIT_WINDOW_SECONDS,
            ip_address=ip_address,
            user_agent=user_agent,
            action="register",
        )

        normalized_email = normalize_email(str(payload.email))
        existing = await self.users.get_by_email(normalized_email)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        user = await self.users.create(
            full_name=payload.full_name,
            email=normalized_email,
            password_hash=hash_password(payload.password),
        )
        user.last_login_at = datetime.now(UTC)

        session, raw_refresh_token = await self.sessions.create_session(
            user_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        await self.audit.record_event(
            event_type=AuditEventType.USER_REGISTERED,
            outcome=AuditOutcome.SUCCESS,
            user_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={"session_id": str(session.id)},
        )
        await self.db.commit()

        loaded_user = await self.users.get_by_id(user.id, include_oauth=True)
        access_token, expires_in = create_access_token(user.id, session.id, self.settings)
        return (
            TokenResponse(
                access_token=access_token,
                expires_in=expires_in,
                user=_to_user_profile(loaded_user or user),
                organization=None,
            ),
            raw_refresh_token,
        )

    async def login(
        self,
        payload: LoginRequest,
        *,
        ip_address: str | None,
        user_agent: str | None,
    ) -> tuple[TokenResponse, str]:
        normalized_email = normalize_email(str(payload.email))
        ip_key = ip_address or "unknown"
        acct_rate_key = f"rl:login:acct:{normalized_email}:{ip_key}"

        await self._enforce_rate_limit(
            key=f"rl:login:ip:{ip_key}",
            max_attempts=self.settings.LOGIN_IP_MAX_ATTEMPTS,
            window_seconds=self.settings.LOGIN_IP_RATE_LIMIT_WINDOW_SECONDS,
            ip_address=ip_address,
            user_agent=user_agent,
            action="login_ip",
        )
        await self._enforce_rate_limit(
            key=acct_rate_key,
            max_attempts=self.settings.LOGIN_MAX_ATTEMPTS,
            window_seconds=self.settings.LOGIN_RATE_LIMIT_WINDOW_SECONDS,
            ip_address=ip_address,
            user_agent=user_agent,
            action="login_account",
        )

        user = await self.users.get_by_email(normalized_email, include_oauth=True)
        if user is None or user.password_hash is None:
            verify_password(payload.password, _DUMMY_PASSWORD_HASH)
            await self.audit.record_event(
                event_type=AuditEventType.LOGIN_FAILED,
                outcome=AuditOutcome.FAILURE,
                user_id=user.id if user else None,
                ip_address=ip_address,
                user_agent=user_agent,
                metadata={"reason": "invalid_credentials"},
            )
            await self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )

        if not verify_password(payload.password, user.password_hash):
            await self.audit.record_event(
                event_type=AuditEventType.LOGIN_FAILED,
                outcome=AuditOutcome.FAILURE,
                user_id=user.id,
                ip_address=ip_address,
                user_agent=user_agent,
                metadata={"reason": "invalid_credentials"},
            )
            await self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )

        if not user.is_active:
            await self.audit.record_event(
                event_type=AuditEventType.LOGIN_FAILED,
                outcome=AuditOutcome.FAILURE,
                user_id=user.id,
                ip_address=ip_address,
                user_agent=user_agent,
                metadata={"reason": "account_inactive"},
            )
            await self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This account is inactive.",
            )

        await reset_rate_limit(acct_rate_key)
        await self.users.update_last_login(user)

        session, raw_refresh_token = await self.sessions.create_session(
            user_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        await self.audit.record_event(
            event_type=AuditEventType.LOGIN_SUCCESS,
            outcome=AuditOutcome.SUCCESS,
            user_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={"session_id": str(session.id)},
        )
        await self.db.commit()

        access_token, expires_in = create_access_token(user.id, session.id, self.settings)
        return (
            TokenResponse(
                access_token=access_token,
                expires_in=expires_in,
                user=_to_user_profile(user),
            ),
            raw_refresh_token,
        )

    async def refresh(
        self,
        raw_refresh_token: str | None,
        *,
        ip_address: str | None,
        user_agent: str | None,
    ) -> tuple[TokenResponse, str]:
        ip_key = ip_address or "unknown"
        if not raw_refresh_token:
            await self._enforce_rate_limit(
                key=f"rl:refresh:invalid:ip:{ip_key}",
                max_attempts=self.settings.REFRESH_INVALID_MAX_ATTEMPTS,
                window_seconds=self.settings.REFRESH_INVALID_RATE_LIMIT_WINDOW_SECONDS,
                ip_address=ip_address,
                user_agent=user_agent,
                action="refresh_missing",
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token missing.",
            )

        session_prefix = raw_refresh_token.split(".", 1)[0]
        await self._enforce_rate_limit(
            key=f"rl:refresh:sess:{session_prefix}",
            max_attempts=self.settings.REFRESH_MAX_ATTEMPTS,
            window_seconds=self.settings.REFRESH_RATE_LIMIT_WINDOW_SECONDS,
            ip_address=ip_address,
            user_agent=user_agent,
            action="refresh_session",
        )

        try:
            session, new_raw_refresh_token = await self.sessions.rotate_refresh_token(
                raw_refresh_token=raw_refresh_token,
                ip_address=ip_address,
                user_agent=user_agent,
            )
        except RefreshTokenReuseError as exc:
            await self.audit.record_event(
                event_type=AuditEventType.REFRESH_TOKEN_REUSE_DETECTED,
                outcome=AuditOutcome.FAILURE,
                user_id=exc.user_id,
                ip_address=ip_address,
                user_agent=user_agent,
                metadata={
                    "session_id": str(exc.session_id),
                    "token_family_id": str(exc.token_family_id),
                },
            )
            await self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session invalidated due to token reuse.",
            ) from exc
        except InvalidRefreshTokenError as exc:
            await self._enforce_rate_limit(
                key=f"rl:refresh:invalid:ip:{ip_key}",
                max_attempts=self.settings.REFRESH_INVALID_MAX_ATTEMPTS,
                window_seconds=self.settings.REFRESH_INVALID_RATE_LIMIT_WINDOW_SECONDS,
                ip_address=ip_address,
                user_agent=user_agent,
                action="refresh_invalid",
            )
            await self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token.",
            ) from exc

        user = await self.users.get_by_id(session.user_id, include_oauth=True)
        if user is None or not user.is_active:
            await self.sessions.revoke_session(session.id)
            await self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account is inactive or unavailable.",
            )

        await self.audit.record_event(
            event_type=AuditEventType.TOKEN_REFRESHED,
            outcome=AuditOutcome.SUCCESS,
            user_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={"session_id": str(session.id)},
        )
        await self.db.commit()

        access_token, expires_in = create_access_token(user.id, session.id, self.settings)
        return (
            TokenResponse(
                access_token=access_token,
                expires_in=expires_in,
                user=_to_user_profile(user),
            ),
            new_raw_refresh_token,
        )

    async def logout(
        self,
        *,
        raw_refresh_token: str | None,
        current_session_id: uuid.UUID | None,
        current_user_id: uuid.UUID | None,
        ip_address: str | None,
        user_agent: str | None,
    ) -> None:
        target_session_id = current_session_id
        target_user_id = current_user_id

        if target_session_id is None and raw_refresh_token:
            try:
                parsed_id = uuid.UUID(raw_refresh_token.split(".", 1)[0])
                session = await self.sessions.repo.get_by_id(parsed_id)
                if session is not None:
                    target_session_id = session.id
                    target_user_id = session.user_id
            except ValueError:
                target_session_id = None

        if target_session_id is not None:
            await self.sessions.revoke_session(target_session_id)
            await self.audit.record_event(
                event_type=AuditEventType.LOGOUT,
                outcome=AuditOutcome.SUCCESS,
                user_id=target_user_id,
                ip_address=ip_address,
                user_agent=user_agent,
                metadata={"session_id": str(target_session_id)},
            )
            await self.db.commit()

    async def logout_all(
        self,
        *,
        user: User,
        ip_address: str | None,
        user_agent: str | None,
    ) -> int:
        revoked_ids = await self.sessions.revoke_all_user_sessions(user.id)
        await self.audit.record_event(
            event_type=AuditEventType.LOGOUT_ALL,
            outcome=AuditOutcome.SUCCESS,
            user_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={"revoked_count": len(revoked_ids)},
        )
        await self.db.commit()
        return len(revoked_ids)

    async def list_sessions(
        self,
        *,
        user_id: uuid.UUID,
        current_session_id: uuid.UUID,
    ) -> list[SessionResponse]:
        sessions = await self.sessions.list_active_sessions(user_id)
        return [
            SessionResponse(
                id=s.id,
                user_agent=s.user_agent,
                ip_address=s.ip_address,
                created_at=s.created_at,
                last_used_at=s.last_used_at,
                expires_at=s.expires_at,
                is_current=(s.id == current_session_id),
            )
            for s in sessions
        ]

    async def revoke_user_session(
        self,
        *,
        user: User,
        target_session_id: uuid.UUID,
        ip_address: str | None,
        user_agent: str | None,
    ) -> None:
        session = await self.sessions.repo.get_by_id(target_session_id)
        if session is None or session.user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found.",
            )
        await self.sessions.revoke_session(target_session_id)
        await self.audit.record_event(
            event_type=AuditEventType.SESSION_REVOKED,
            outcome=AuditOutcome.SUCCESS,
            user_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={"revoked_session_id": str(target_session_id)},
        )
        await self.db.commit()

    async def change_password(
        self,
        *,
        user: User,
        current_session_id: uuid.UUID,
        payload: ChangePasswordRequest,
        ip_address: str | None,
        user_agent: str | None,
    ) -> None:
        if user.password_hash is not None:
            if not payload.current_password or not verify_password(
                payload.current_password, user.password_hash
            ):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Current password is incorrect.",
                )

        await self.users.update_password(user, hash_password(payload.new_password))
        revoked_ids = await self.sessions.revoke_all_user_sessions(
            user.id,
            exclude_session_id=current_session_id,
        )
        await self.audit.record_event(
            event_type=AuditEventType.PASSWORD_CHANGED,
            outcome=AuditOutcome.SUCCESS,
            user_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={"revoked_other_sessions": len(revoked_ids)},
        )
        await notify_safely(
            self.db,
            organization_id=None,
            recipient_user_ids=[user.id],
            actor_user_id=user.id,
            event_id=f"security:password_changed:{user.id}:{current_session_id}",
            notification_type=NotificationType.PASSWORD_CHANGED,
            category=NotificationCategory.SECURITY,
            severity=NotificationSeverity.INFO,
            title="Password changed",
            message="Your account password was changed and other active sessions were signed out.",
            resource_type="account",
            resource_id=str(user.id),
            skip_org_membership_check=True,
            commit_and_broadcast=False,
        )
        await self.db.commit()

    async def initiate_google_oauth(
        self,
        *,
        mode: str = "login",
        user_id: uuid.UUID | None = None,
        ip_address: str | None,
        user_agent: str | None,
    ) -> tuple[str, str]:
        await self._enforce_rate_limit(
            key=f"rl:oauth:ip:{ip_address or 'unknown'}",
            max_attempts=self.settings.OAUTH_INIT_MAX_ATTEMPTS,
            window_seconds=self.settings.OAUTH_INIT_RATE_LIMIT_WINDOW_SECONDS,
            ip_address=ip_address,
            user_agent=user_agent,
            action="oauth_init",
            user_id=user_id,
        )
        try:
            return await create_google_authorization_request(mode=mode, user_id=user_id)
        except GoogleOAuthError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(exc),
            ) from exc

    async def handle_google_callback(
        self,
        *,
        code: str | None,
        state: str | None,
        bind_token: str | None,
        oauth_error: str | None,
        ip_address: str | None,
        user_agent: str | None,
    ) -> tuple[str, str | None]:
        """Process Google OIDC callback and return (mode, raw_refresh_token_or_none)."""
        if oauth_error or not code or not state:
            await self.audit.record_event(
                event_type=AuditEventType.GOOGLE_LOGIN_FAILED,
                outcome=AuditOutcome.FAILURE,
                ip_address=ip_address,
                user_agent=user_agent,
                metadata={"reason": oauth_error or "missing_code_or_state"},
            )
            await self.db.commit()
            raise GoogleOAuthError("Google authentication was cancelled or failed.")

        try:
            tx = await consume_oauth_state(state, bind_token)
            token_data = await exchange_code_for_tokens(code, tx.code_verifier)
            identity: GoogleIdentity = await verify_google_id_token(
                token_data["id_token"], tx.nonce
            )
        except GoogleOAuthError as exc:
            await self.audit.record_event(
                event_type=AuditEventType.GOOGLE_LOGIN_FAILED,
                outcome=AuditOutcome.FAILURE,
                ip_address=ip_address,
                user_agent=user_agent,
                metadata={"reason": str(exc)},
            )
            await self.db.commit()
            raise

        if tx.mode == "link":
            if tx.user_id is None:
                raise GoogleOAuthError("Missing authenticated user for Google account linking.")
            user = await self.users.get_by_id(tx.user_id, include_oauth=True)
            if user is None or not user.is_active:
                raise GoogleOAuthError("User account is unavailable for linking.")

            existing_oauth = await self.users.get_oauth_account("google", identity.sub)
            if existing_oauth is not None and existing_oauth.user_id != user.id:
                raise GoogleOAuthError("This Google account is already linked to another user.")

            user_google = await self.users.get_user_oauth_account(user.id, "google")
            if user_google is not None and user_google.provider_account_id != identity.sub:
                raise GoogleOAuthError("A different Google account is already linked.")

            if existing_oauth is None:
                await self.users.create_oauth_account(
                    user_id=user.id,
                    provider="google",
                    provider_account_id=identity.sub,
                )
            if not user.avatar_url and identity.avatar_url:
                user.avatar_url = identity.avatar_url

            await self.audit.record_event(
                event_type=AuditEventType.GOOGLE_ACCOUNT_LINKED,
                outcome=AuditOutcome.SUCCESS,
                user_id=user.id,
                ip_address=ip_address,
                user_agent=user_agent,
            )
            await self.db.commit()
            return "link", None

        # Standard login / registration flow
        oauth_account = await self.users.get_oauth_account("google", identity.sub)
        if oauth_account is not None:
            user = oauth_account.user
            if not user.is_active:
                await self.audit.record_event(
                    event_type=AuditEventType.GOOGLE_LOGIN_FAILED,
                    outcome=AuditOutcome.FAILURE,
                    user_id=user.id,
                    ip_address=ip_address,
                    user_agent=user_agent,
                    metadata={"reason": "account_inactive"},
                )
                await self.db.commit()
                raise GoogleOAuthError("This account is inactive.")
            await self.users.update_last_login(user)
        else:
            existing_user = await self.users.get_by_email(identity.email)
            if existing_user is not None:
                await self.audit.record_event(
                    event_type=AuditEventType.GOOGLE_LOGIN_FAILED,
                    outcome=AuditOutcome.FAILURE,
                    user_id=existing_user.id,
                    ip_address=ip_address,
                    user_agent=user_agent,
                    metadata={"reason": "email_exists_link_required"},
                )
                await self.db.commit()
                raise GoogleLinkRequiredError(
                    "An account with this email already exists. Sign in with your password to link Google."
                )

            pending_token = await create_pending_google_registration(identity)
            return "pending", pending_token

        session, raw_refresh_token = await self.sessions.create_session(
            user_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        await self.audit.record_event(
            event_type=AuditEventType.GOOGLE_LOGIN_SUCCESS,
            outcome=AuditOutcome.SUCCESS,
            user_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={"session_id": str(session.id)},
        )
        await self.db.commit()
        return "login", raw_refresh_token

    async def get_pending_google_registration(
        self, pending_token: str | None
    ) -> GooglePendingInfoResponse:
        try:
            identity = await peek_pending_google_registration(pending_token)
        except GoogleOAuthError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc
        return GooglePendingInfoResponse(
            email=identity.email,
            full_name=identity.full_name,
            avatar_url=identity.avatar_url,
        )

    async def complete_google_registration(
        self,
        pending_token: str | None,
        payload: GoogleCompleteRegistrationRequest,
        *,
        ip_address: str | None,
        user_agent: str | None,
        validated_logo: ValidatedImage | None = None,
    ) -> tuple[TokenResponse, str]:
        try:
            identity = await consume_pending_google_registration(pending_token)
        except GoogleOAuthError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

        existing_oauth = await self.users.get_oauth_account("google", identity.sub)
        if existing_oauth is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This Google account is already registered. Please sign in.",
            )

        existing_user = await self.users.get_by_email(identity.email)
        if existing_user is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists. Sign in with your password to link Google.",
            )

        org_service = OrganizationService(self.db)
        user = await self.users.create(
            full_name=identity.full_name,
            email=identity.email,
            password_hash=None,
            avatar_url=identity.avatar_url,
        )
        user.last_login_at = datetime.now(UTC)
        await self.users.create_oauth_account(
            user_id=user.id,
            provider="google",
            provider_account_id=identity.sub,
        )

        org, membership = await org_service.create_organization_in_tx(
            user=user,
            name=payload.organization_name,
            organization_type=payload.organization_type,
            industry=payload.industry,
            description=None,
            website_url=None,
            timezone=payload.timezone,
            validated_logo=validated_logo,
        )

        session, raw_refresh_token = await self.sessions.create_session(
            user_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        await self.audit.record_event(
            event_type=AuditEventType.GOOGLE_LOGIN_SUCCESS,
            outcome=AuditOutcome.SUCCESS,
            user_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={"session_id": str(session.id), "organization_id": str(org.id)},
        )
        await self.db.commit()
        await self.db.refresh(org)
        await self.db.refresh(membership)

        loaded_user = await self.users.get_by_id(user.id, include_oauth=True)
        access_token, expires_in = create_access_token(user.id, session.id, self.settings)
        return (
            TokenResponse(
                access_token=access_token,
                expires_in=expires_in,
                user=_to_user_profile(loaded_user or user),
                organization=to_organization_response(org, membership),
            ),
            raw_refresh_token,
        )
