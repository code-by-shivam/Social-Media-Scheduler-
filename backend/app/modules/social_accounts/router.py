from urllib.parse import urlencode
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import get_db
from app.modules.auth.dependencies import AuthContext, get_current_auth
from app.modules.organizations.dependencies import OrgContext, require_active_organization
from app.modules.permissions.dependencies import require_permission
from app.modules.social_accounts.models import SocialAccountStatus, SocialPlatform
from app.modules.social_accounts.schemas import (
    AccountAssignmentsResponse,
    AccountAssignmentsUpdateRequest,
    ConnectAccountRequest,
    ConnectAccountResponse,
    ConnectionAttemptResponse,
    MemberSocialAccountsResponse,
    MemberSocialAccountsUpdateRequest,
    PlatformListResponse,
    SocialAccountDetailResponse,
    SocialAccountListResponse,
    SocialAccountResponse,
    SocialAccountSummaryResponse,
)
from app.modules.social_accounts.service import SocialAccountService

social_accounts_router = APIRouter(
    prefix="/organizations/{organization_id}/social-accounts",
    tags=["Social Accounts"],
)

member_social_accounts_router = APIRouter(
    prefix="/organizations/{organization_id}/members/{membership_id}/social-accounts",
    tags=["Social Accounts"],
)

composio_callback_router = APIRouter(
    prefix="/integrations/composio",
    tags=["Integrations"],
)


@social_accounts_router.get(
    "",
    response_model=SocialAccountListResponse,
    summary="List authorized social accounts in the organization",
)
async def list_social_accounts(
    search: str | None = Query(default=None, max_length=120),
    platform: SocialPlatform | None = Query(default=None),
    status_filter: SocialAccountStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    ctx: OrgContext = Depends(require_permission("social_accounts.view")),
    db: AsyncSession = Depends(get_db),
) -> SocialAccountListResponse:
    service = SocialAccountService(db)
    return await service.list_accounts(
        ctx,
        search=search,
        platform=platform,
        status_filter=status_filter,
        page=page,
        page_size=page_size,
    )


@social_accounts_router.get(
    "/summary",
    response_model=SocialAccountSummaryResponse,
    summary="Get KPI summary counts for authorized social accounts",
)
async def get_social_accounts_summary(
    ctx: OrgContext = Depends(require_permission("social_accounts.view")),
    db: AsyncSession = Depends(get_db),
) -> SocialAccountSummaryResponse:
    service = SocialAccountService(db)
    return await service.get_summary(ctx)


@social_accounts_router.get(
    "/platforms",
    response_model=PlatformListResponse,
    summary="List supported platforms and configuration availability",
)
async def list_supported_platforms(
    ctx: OrgContext = Depends(require_permission("social_accounts.view")),
    db: AsyncSession = Depends(get_db),
) -> PlatformListResponse:
    service = SocialAccountService(db)
    return await service.list_platforms(ctx)


@social_accounts_router.post(
    "/connect",
    response_model=ConnectAccountResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Initiate a Composio OAuth connection attempt",
)
async def initiate_social_account_connection(
    payload: ConnectAccountRequest,
    ctx: OrgContext = Depends(require_permission("social_accounts.connect", authoritative=True)),
    _active: OrgContext = Depends(require_active_organization),
    db: AsyncSession = Depends(get_db),
) -> ConnectAccountResponse:
    service = SocialAccountService(db)
    return await service.initiate_connection(ctx, payload.platform)


@social_accounts_router.get(
    "/connection-attempts/{attempt_id}",
    response_model=ConnectionAttemptResponse,
    summary="Get status of an OAuth connection attempt",
)
async def get_connection_attempt_status(
    attempt_id: uuid.UUID,
    ctx: OrgContext = Depends(require_permission("social_accounts.view")),
    db: AsyncSession = Depends(get_db),
) -> ConnectionAttemptResponse:
    service = SocialAccountService(db)
    return await service.get_connection_attempt(ctx, attempt_id)


@social_accounts_router.get(
    "/{account_id}",
    response_model=SocialAccountDetailResponse,
    summary="Get social account details, capabilities, and activity",
)
async def get_social_account_detail(
    account_id: uuid.UUID,
    ctx: OrgContext = Depends(require_permission("social_accounts.view")),
    db: AsyncSession = Depends(get_db),
) -> SocialAccountDetailResponse:
    service = SocialAccountService(db)
    return await service.get_account_detail(ctx, account_id)


@social_accounts_router.post(
    "/{account_id}/sync",
    response_model=SocialAccountResponse,
    summary="Synchronize social account metadata and capabilities",
)
async def sync_social_account(
    account_id: uuid.UUID,
    ctx: OrgContext = Depends(require_permission("social_accounts.sync", authoritative=True)),
    _active: OrgContext = Depends(require_active_organization),
    db: AsyncSession = Depends(get_db),
) -> SocialAccountResponse:
    service = SocialAccountService(db)
    return await service.sync_account(ctx, account_id)


@social_accounts_router.post(
    "/{account_id}/reconnect",
    response_model=ConnectAccountResponse,
    summary="Initiate reconnection flow for an existing social account",
)
async def reconnect_social_account(
    account_id: uuid.UUID,
    ctx: OrgContext = Depends(require_permission("social_accounts.reconnect", authoritative=True)),
    _active: OrgContext = Depends(require_active_organization),
    db: AsyncSession = Depends(get_db),
) -> ConnectAccountResponse:
    service = SocialAccountService(db)
    return await service.initiate_reconnect(ctx, account_id)


@social_accounts_router.post(
    "/{account_id}/disconnect",
    response_model=SocialAccountResponse,
    summary="Disconnect a social account from the organization",
)
async def disconnect_social_account(
    account_id: uuid.UUID,
    ctx: OrgContext = Depends(require_permission("social_accounts.disconnect", authoritative=True)),
    _active: OrgContext = Depends(require_active_organization),
    db: AsyncSession = Depends(get_db),
) -> SocialAccountResponse:
    service = SocialAccountService(db)
    return await service.disconnect_account(ctx, account_id)


@social_accounts_router.get(
    "/{account_id}/assignments",
    response_model=AccountAssignmentsResponse,
    summary="List eligible members and assignment state for a social account",
)
async def get_social_account_assignments(
    account_id: uuid.UUID,
    ctx: OrgContext = Depends(require_permission("social_accounts.assign", authoritative=True)),
    db: AsyncSession = Depends(get_db),
) -> AccountAssignmentsResponse:
    service = SocialAccountService(db)
    return await service.get_account_assignments(ctx, account_id)


@social_accounts_router.put(
    "/{account_id}/assignments",
    response_model=AccountAssignmentsResponse,
    summary="Update member assignments for a social account",
)
async def update_social_account_assignments(
    account_id: uuid.UUID,
    payload: AccountAssignmentsUpdateRequest,
    ctx: OrgContext = Depends(require_permission("social_accounts.assign", authoritative=True)),
    _active: OrgContext = Depends(require_active_organization),
    db: AsyncSession = Depends(get_db),
) -> AccountAssignmentsResponse:
    service = SocialAccountService(db)
    return await service.update_account_assignments(ctx, account_id, payload.membership_ids)


@member_social_accounts_router.get(
    "",
    response_model=MemberSocialAccountsResponse,
    summary="List social accounts and assignment state for a specific member",
)
async def get_member_social_accounts(
    membership_id: uuid.UUID,
    ctx: OrgContext = Depends(require_permission("social_accounts.assign", authoritative=True)),
    db: AsyncSession = Depends(get_db),
) -> MemberSocialAccountsResponse:
    service = SocialAccountService(db)
    return await service.get_member_social_accounts(ctx, membership_id)


@member_social_accounts_router.put(
    "",
    response_model=MemberSocialAccountsResponse,
    summary="Update social account assignments for a specific member",
)
async def update_member_social_accounts(
    membership_id: uuid.UUID,
    payload: MemberSocialAccountsUpdateRequest,
    ctx: OrgContext = Depends(require_permission("social_accounts.assign", authoritative=True)),
    _active: OrgContext = Depends(require_active_organization),
    db: AsyncSession = Depends(get_db),
) -> MemberSocialAccountsResponse:
    service = SocialAccountService(db)
    return await service.update_member_social_accounts(
        ctx,
        membership_id,
        payload.social_account_ids,
    )


@composio_callback_router.get(
    "/callback",
    response_model=ConnectionAttemptResponse,
    summary="Verify and complete Composio OAuth callback",
)
async def composio_oauth_callback(
    request: Request,
    attempt_id: uuid.UUID = Query(...),
    state: str = Query(..., min_length=8),
    session_uri: str | None = Query(default=None),
    connected_account_id: str | None = Query(default=None),
    error: str | None = Query(default=None),
    status_param: str | None = Query(default=None, alias="status"),
    db: AsyncSession = Depends(get_db),
) -> ConnectionAttemptResponse | RedirectResponse:
    auth_header = request.headers.get("authorization")
    if not auth_header:
        # Browser OAuth redirect: forward safe verification parameters to the authenticated SPA route.
        settings = get_settings()
        query_params: dict[str, str] = {
            "attempt_id": str(attempt_id),
            "state": state,
        }
        if session_uri:
            query_params["session_uri"] = session_uri
        if connected_account_id:
            query_params["connected_account_id"] = connected_account_id
        if error:
            query_params["error"] = error
        if status_param:
            query_params["status"] = status_param
        target_url = f"{settings.FRONTEND_PUBLIC_URL.rstrip('/')}/integrations/composio/callback?{urlencode(query_params)}"
        return RedirectResponse(url=target_url, status_code=status.HTTP_302_FOUND)

    from fastapi.security import HTTPAuthorizationCredentials

    parts = auth_header.split(" ", 1)
    if len(parts) != 2:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    creds = HTTPAuthorizationCredentials(scheme=parts[0], credentials=parts[1])
    auth_ctx: AuthContext = await get_current_auth(credentials=creds, db=db)

    service = SocialAccountService(db)
    return await service.handle_callback(
        auth_ctx=auth_ctx,
        attempt_id=attempt_id,
        state=state,
        session_uri=session_uri,
        connected_account_id=connected_account_id,
        error=error,
        status_param=status_param,
    )
