from urllib.parse import quote
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.datastructures import UploadFile as StarletteUploadFile

from app.core.config import get_settings
from app.core.security import get_client_ip, get_user_agent
from app.db.session import get_db
from app.infrastructure.storage import ValidatedImage, validate_logo_upload
from app.modules.auth.dependencies import (
    AuthContext,
    get_current_auth,
    validate_csrf_origin,
)
from app.modules.auth.oauth import GoogleOAuthError
from app.modules.auth.schemas import (
    AuthProvidersResponse,
    ChangePasswordRequest,
    GoogleCompleteRegistrationRequest,
    GoogleLinkResponse,
    GooglePendingInfoResponse,
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    SessionResponse,
    TokenResponse,
)
from app.modules.auth.service import AuthService, GoogleLinkRequiredError, _to_user_profile
from app.modules.users.schemas import UserProfileResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _set_refresh_cookie(response: Response, raw_refresh_token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=settings.AUTH_COOKIE_NAME,
        value=raw_refresh_token,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        path=settings.AUTH_COOKIE_PATH,
        domain=settings.AUTH_COOKIE_DOMAIN or None,
        secure=settings.AUTH_COOKIE_SECURE,
        httponly=True,
        samesite=settings.AUTH_COOKIE_SAMESITE,
    )


def _clear_refresh_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=settings.AUTH_COOKIE_NAME,
        path=settings.AUTH_COOKIE_PATH,
        domain=settings.AUTH_COOKIE_DOMAIN or None,
        secure=settings.AUTH_COOKIE_SECURE,
        httponly=True,
        samesite=settings.AUTH_COOKIE_SAMESITE,
    )


def _set_oauth_bind_cookie(response: Response, bind_token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=settings.OAUTH_BIND_COOKIE_NAME,
        value=bind_token,
        max_age=settings.OAUTH_STATE_TTL_SECONDS,
        path=settings.AUTH_COOKIE_PATH,
        domain=settings.AUTH_COOKIE_DOMAIN or None,
        secure=settings.AUTH_COOKIE_SECURE,
        httponly=True,
        samesite="lax",
    )


def _clear_oauth_bind_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=settings.OAUTH_BIND_COOKIE_NAME,
        path=settings.AUTH_COOKIE_PATH,
        domain=settings.AUTH_COOKIE_DOMAIN or None,
        secure=settings.AUTH_COOKIE_SECURE,
        httponly=True,
        samesite="lax",
    )


def _set_oauth_pending_cookie(response: Response, pending_token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=settings.OAUTH_PENDING_COOKIE_NAME,
        value=pending_token,
        max_age=settings.OAUTH_PENDING_REGISTRATION_TTL_SECONDS,
        path=settings.AUTH_COOKIE_PATH,
        domain=settings.AUTH_COOKIE_DOMAIN or None,
        secure=settings.AUTH_COOKIE_SECURE,
        httponly=True,
        samesite="lax",
    )


def _clear_oauth_pending_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=settings.OAUTH_PENDING_COOKIE_NAME,
        path=settings.AUTH_COOKIE_PATH,
        domain=settings.AUTH_COOKIE_DOMAIN or None,
        secure=settings.AUTH_COOKIE_SECURE,
        httponly=True,
        samesite="lax",
    )


@router.get(
    "/providers",
    response_model=AuthProvidersResponse,
    summary="Get enabled authentication providers",
)
def get_auth_providers() -> AuthProvidersResponse:
    """Report which external authentication providers are configured."""
    settings = get_settings()
    return AuthProvidersResponse(google_enabled=settings.google_oauth_enabled)


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new Organization Owner account",
)
async def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Create a new user account and establish an authenticated session."""
    service = AuthService(db)
    token_response, raw_refresh_token = await service.register(
        payload,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    _set_refresh_cookie(response, raw_refresh_token)
    return token_response


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Sign in with email and password",
)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Authenticate with email and password and issue session tokens."""
    service = AuthService(db)
    token_response, raw_refresh_token = await service.login(
        payload,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    _set_refresh_cookie(response, raw_refresh_token)
    return token_response


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Rotate refresh token and issue a new access token",
)
async def refresh_token(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Rotate the HttpOnly refresh token and return a fresh access token."""
    validate_csrf_origin(request)
    settings = get_settings()
    raw_refresh = request.cookies.get(settings.AUTH_COOKIE_NAME)
    service = AuthService(db)
    try:
        token_response, new_raw_refresh = await service.refresh(
            raw_refresh,
            ip_address=get_client_ip(request),
            user_agent=get_user_agent(request),
        )
    except Exception:
        _clear_refresh_cookie(response)
        raise

    _set_refresh_cookie(response, new_raw_refresh)
    return token_response


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Log out from the current session",
)
async def logout(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Revoke the current device session and clear the refresh cookie."""
    validate_csrf_origin(request)
    settings = get_settings()
    raw_refresh = request.cookies.get(settings.AUTH_COOKIE_NAME)
    service = AuthService(db)
    await service.logout(
        raw_refresh_token=raw_refresh,
        current_session_id=None,
        current_user_id=None,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    _clear_refresh_cookie(response)
    return MessageResponse(detail="Logged out successfully.")


@router.post(
    "/logout-all",
    response_model=MessageResponse,
    summary="Log out from all devices",
)
async def logout_all(
    request: Request,
    response: Response,
    auth: AuthContext = Depends(get_current_auth),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Revoke all active sessions for the authenticated user."""
    service = AuthService(db)
    await service.logout_all(
        user=auth.user,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    _clear_refresh_cookie(response)
    return MessageResponse(detail="Logged out from all devices.")


@router.get(
    "/me",
    response_model=UserProfileResponse,
    summary="Get current authenticated user profile",
)
async def get_me(auth: AuthContext = Depends(get_current_auth)) -> UserProfileResponse:
    """Return the authenticated user's profile."""
    return _to_user_profile(auth.user)


@router.get(
    "/google",
    summary="Initiate Google OpenID Connect login",
)
async def google_login(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> RedirectResponse:
    """Redirect the user to Google's OpenID Connect authorization endpoint."""
    service = AuthService(db)
    authorization_url, bind_token = await service.initiate_google_oauth(
        mode="login",
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    redirect = RedirectResponse(url=authorization_url, status_code=status.HTTP_302_FOUND)
    _set_oauth_bind_cookie(redirect, bind_token)
    return redirect


@router.post(
    "/google/link",
    response_model=GoogleLinkResponse,
    summary="Initiate Google account linking for authenticated user",
)
async def google_link(
    request: Request,
    response: Response,
    auth: AuthContext = Depends(get_current_auth),
    db: AsyncSession = Depends(get_db),
) -> GoogleLinkResponse:
    """Create a browser-bound Google OAuth URL to link Google to the current user."""
    service = AuthService(db)
    authorization_url, bind_token = await service.initiate_google_oauth(
        mode="link",
        user_id=auth.user.id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    _set_oauth_bind_cookie(response, bind_token)
    return GoogleLinkResponse(authorization_url=authorization_url)


@router.get(
    "/google/callback",
    summary="Handle Google OpenID Connect callback",
)
async def google_callback(
    request: Request,
    code: str | None = Query(default=None),
    state: str | None = Query(default=None),
    error: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> RedirectResponse:
    """Validate Google OIDC callback, establish session via HttpOnly cookie, and redirect."""
    settings = get_settings()
    frontend_url = settings.FRONTEND_URL.rstrip("/")
    bind_token = request.cookies.get(settings.OAUTH_BIND_COOKIE_NAME)
    service = AuthService(db)

    try:
        mode, raw_refresh_token = await service.handle_google_callback(
            code=code,
            state=state,
            bind_token=bind_token,
            oauth_error=error,
            ip_address=get_client_ip(request),
            user_agent=get_user_agent(request),
        )
    except GoogleLinkRequiredError:
        redirect = RedirectResponse(
            url=f"{frontend_url}/login?error=account_exists_link_required",
            status_code=status.HTTP_302_FOUND,
        )
        _clear_oauth_bind_cookie(redirect)
        return redirect
    except GoogleOAuthError as exc:
        redirect = RedirectResponse(
            url=f"{frontend_url}/login?error={quote(str(exc))}",
            status_code=status.HTTP_302_FOUND,
        )
        _clear_oauth_bind_cookie(redirect)
        return redirect

    if mode == "link":
        redirect = RedirectResponse(
            url=f"{frontend_url}/onboarding?google_linked=true",
            status_code=status.HTTP_302_FOUND,
        )
        _clear_oauth_bind_cookie(redirect)
        return redirect

    if mode == "pending" and raw_refresh_token:
        redirect = RedirectResponse(
            url=f"{frontend_url}/oauth/complete-registration",
            status_code=status.HTTP_302_FOUND,
        )
        _clear_oauth_bind_cookie(redirect)
        _set_oauth_pending_cookie(redirect, raw_refresh_token)
        return redirect

    redirect = RedirectResponse(
        url=f"{frontend_url}/oauth/callback",
        status_code=status.HTTP_302_FOUND,
    )
    _clear_oauth_bind_cookie(redirect)
    if raw_refresh_token:
        _set_refresh_cookie(redirect, raw_refresh_token)
    return redirect


@router.get(
    "/google/pending",
    response_model=GooglePendingInfoResponse,
    summary="Get pending Google OAuth registration details",
)
async def get_google_pending_info(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> GooglePendingInfoResponse:
    """Return non-sensitive Google profile info for completing organization onboarding."""
    response.headers["Cache-Control"] = "no-store"
    settings = get_settings()
    pending_token = request.cookies.get(settings.OAUTH_PENDING_COOKIE_NAME)
    service = AuthService(db)
    return await service.get_pending_google_registration(pending_token)


@router.post(
    "/google/complete-registration",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Complete Google OAuth registration with organization details",
)
async def complete_google_registration(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Atomically create user, OAuth link, organization/membership, and session."""
    validate_csrf_origin(request)
    content_type = request.headers.get("content-type", "")
    if "multipart/form-data" in content_type:
        form = await request.form()
        raw_payload = {
            "organization_name": form.get("organization_name") or None,
            "organization_type": form.get("organization_type") or None,
            "industry": form.get("industry") or None,
            "timezone": form.get("timezone") or None,
        }
        logo_file = form.get("logo")
        validated_logo = (
            await validate_logo_upload(logo_file)
            if isinstance(logo_file, StarletteUploadFile) and logo_file.filename
            else None
        )
    else:
        raw_payload = await request.json()
        validated_logo = None

    try:
        payload = GoogleCompleteRegistrationRequest.model_validate(raw_payload)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=exc.errors(),
        ) from exc

    settings = get_settings()
    pending_token = request.cookies.get(settings.OAUTH_PENDING_COOKIE_NAME)
    service = AuthService(db)
    token_response, raw_refresh_token = await service.complete_google_registration(
        pending_token,
        payload,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        validated_logo=validated_logo,
    )
    _clear_oauth_pending_cookie(response)
    _set_refresh_cookie(response, raw_refresh_token)
    return token_response


@router.get(
    "/sessions",
    response_model=list[SessionResponse],
    summary="List active sessions for the current user",
)
async def list_sessions(
    auth: AuthContext = Depends(get_current_auth),
    db: AsyncSession = Depends(get_db),
) -> list[SessionResponse]:
    """Return all active device sessions belonging to the authenticated user."""
    service = AuthService(db)
    return await service.list_sessions(
        user_id=auth.user.id,
        current_session_id=auth.session_id,
    )


@router.delete(
    "/sessions/{session_id}",
    response_model=MessageResponse,
    summary="Revoke a specific user session",
)
async def revoke_session(
    session_id: uuid.UUID,
    request: Request,
    auth: AuthContext = Depends(get_current_auth),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Revoke an individual session owned by the authenticated user."""
    service = AuthService(db)
    await service.revoke_user_session(
        user=auth.user,
        target_session_id=session_id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    return MessageResponse(detail="Session revoked.")


@router.post(
    "/change-password",
    response_model=MessageResponse,
    summary="Change the authenticated user's password",
)
async def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    auth: AuthContext = Depends(get_current_auth),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Update the user's password and revoke all other active sessions."""
    service = AuthService(db)
    await service.change_password(
        user=auth.user,
        current_session_id=auth.session_id,
        payload=payload,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    return MessageResponse(detail="Password updated successfully.")
