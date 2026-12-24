import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, Response, UploadFile, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import FileResponse
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.datastructures import UploadFile as StarletteUploadFile

from app.core.config import get_settings
from app.core.security import get_client_ip, get_user_agent
from app.db.session import get_db
from app.infrastructure.storage import ValidatedImage, validate_logo_upload
from app.modules.auth.dependencies import AuthContext, get_current_auth
from app.modules.auth.schemas import MessageResponse
from app.modules.organizations.dependencies import (
    OrgContext,
    get_active_membership,
    require_owner,
)
from app.modules.organizations.models import MemberClassification, MembershipRole, MembershipStatus
from app.modules.organizations.schemas import (
    MemberProvisionRequest,
    MembershipResponse,
    MembershipStatusUpdateRequest,
    MembershipUpdateRequest,
    OrganizationCreateRequest,
    OrganizationResponse,
    OrganizationUpdateRequest,
    PaginatedMembersResponse,
)
from app.modules.organizations.service import (
    OrganizationService,
    to_membership_response,
    to_organization_response,
)
from app.modules.permissions.dependencies import require_permission

org_router = APIRouter(prefix="/organizations", tags=["Organizations"])


async def _parse_org_create_request(
    request: Request,
) -> tuple[OrganizationCreateRequest, ValidatedImage | None]:
    content_type = request.headers.get("content-type", "").lower()
    media_type = content_type.split(";", 1)[0].strip()
    if media_type == "multipart/form-data":
        form = await request.form()
        raw_payload = {
            "name": form.get("name"),
            "organization_type": form.get("organization_type"),
            "industry": form.get("industry") or None,
            "description": form.get("description") or None,
            "website_url": form.get("website_url") or None,
            "timezone": form.get("timezone"),
        }
        logo_file = form.get("logo")
        validated_logo = (
            await validate_logo_upload(logo_file)
            if isinstance(logo_file, StarletteUploadFile) and logo_file.filename
            else None
        )
    elif not media_type or media_type == "application/json" or media_type.endswith("+json"):
        try:
            raw_payload = await request.json()
        except (ValueError, UnicodeDecodeError) as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Malformed or empty JSON request body.",
            ) from exc
        if not isinstance(raw_payload, dict):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="JSON request body must be an object.",
            )
        validated_logo = None
    else:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unsupported Content-Type. Expected application/json or multipart/form-data.",
        )

    try:
        payload = OrganizationCreateRequest.model_validate(raw_payload)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=jsonable_encoder(exc.errors(), custom_encoder={Exception: str}),
        ) from exc
    return payload, validated_logo


@org_router.post(
    "",
    response_model=OrganizationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new organization",
)
async def create_organization(
    request: Request,
    auth: AuthContext = Depends(get_current_auth),
    db: AsyncSession = Depends(get_db),
) -> OrganizationResponse:
    """Create a new organization and automatically assign the creator as Owner."""
    payload, validated_logo = await _parse_org_create_request(request)
    service = OrganizationService(db)
    return await service.create_organization(
        auth.user,
        payload,
        validated_logo=validated_logo,
    )


@org_router.get(
    "",
    response_model=list[OrganizationResponse],
    summary="List organizations for the current user",
)
async def list_organizations(
    auth: AuthContext = Depends(get_current_auth),
    db: AsyncSession = Depends(get_db),
) -> list[OrganizationResponse]:
    """List all organizations where the current user holds an active membership."""
    service = OrganizationService(db)
    return await service.list_user_organizations(auth.user)


@org_router.get(
    "/{organization_id}",
    response_model=OrganizationResponse,
    summary="Get organization details",
)
async def get_organization(
    ctx: OrgContext = Depends(get_active_membership),
) -> OrganizationResponse:
    """Retrieve organization details for an active member."""
    return to_organization_response(ctx.organization, ctx.membership)


@org_router.patch(
    "/{organization_id}",
    response_model=OrganizationResponse,
    summary="Update organization settings",
)
async def update_organization(
    payload: OrganizationUpdateRequest,
    ctx: OrgContext = Depends(require_permission("organization.update", authoritative=True)),
    db: AsyncSession = Depends(get_db),
) -> OrganizationResponse:
    """Update organization settings (Owner or delegated Admin; archiving is Owner only)."""
    service = OrganizationService(db)
    return await service.update_organization(ctx, payload)


@org_router.post(
    "/{organization_id}/logo",
    response_model=OrganizationResponse,
    summary="Upload or replace organization logo",
)
async def upload_organization_logo(
    logo: UploadFile = File(...),
    ctx: OrgContext = Depends(require_permission("organization.update", authoritative=True)),
    db: AsyncSession = Depends(get_db),
) -> OrganizationResponse:
    """Upload or replace the organization's logo."""
    validated = await validate_logo_upload(logo)
    service = OrganizationService(db)
    return await service.upload_organization_logo(ctx, validated)


@org_router.delete(
    "/{organization_id}/logo",
    response_model=OrganizationResponse,
    summary="Remove organization logo",
)
async def remove_organization_logo(
    ctx: OrgContext = Depends(require_permission("organization.update", authoritative=True)),
    db: AsyncSession = Depends(get_db),
) -> OrganizationResponse:
    """Remove the organization's logo."""
    service = OrganizationService(db)
    return await service.remove_organization_logo(ctx)


@org_router.get(
    "/{organization_id}/logo",
    summary="Retrieve organization logo",
)
async def get_organization_logo(
    ctx: OrgContext = Depends(get_active_membership),
    db: AsyncSession = Depends(get_db),
) -> FileResponse:
    """Serve the organization's logo only to active members of that organization."""
    service = OrganizationService(db)
    file_path = service.get_organization_logo_path(ctx)
    return FileResponse(
        path=file_path,
        headers={"Cache-Control": "private, max-age=300"},
    )


@org_router.get(
    "/{organization_id}/membership",
    response_model=MembershipResponse,
    summary="Get current user's membership in organization",
)
async def get_my_membership(
    ctx: OrgContext = Depends(get_active_membership),
) -> MembershipResponse:
    """Return the authenticated user's active membership in the organization."""
    return to_membership_response(ctx.membership, user=ctx.auth.user)


@org_router.get(
    "/{organization_id}/members",
    response_model=PaginatedMembersResponse | list[MembershipResponse],
    summary="List organization members",
)
async def list_members(
    search: str | None = Query(default=None, max_length=120),
    role: MembershipRole | None = Query(default=None),
    member_type: MemberClassification | None = Query(default=None),
    member_status: MembershipStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    paginated: bool = Query(default=False),
    ctx: OrgContext = Depends(require_permission("members.view")),
    db: AsyncSession = Depends(get_db),
) -> PaginatedMembersResponse | list[MembershipResponse]:
    """List memberships visible to the actor's authority with optional filtering and pagination."""
    service = OrganizationService(db)
    if paginated:
        return await service.list_members_paginated(
            ctx,
            search=search,
            role_filter=role,
            member_type=member_type,
            status_filter=member_status,
            page=page,
            page_size=page_size,
        )
    return await service.list_members(
        ctx,
        search=search,
        role_filter=role,
        member_type=member_type,
        status_filter=member_status,
    )


@org_router.get(
    "/{organization_id}/members/{membership_id}",
    response_model=MembershipResponse,
    summary="Get organization member details",
)
async def get_member_detail(
    membership_id: uuid.UUID,
    ctx: OrgContext = Depends(require_permission("members.view")),
    db: AsyncSession = Depends(get_db),
) -> MembershipResponse:
    """Retrieve details for a single organization membership within the actor's authority."""
    service = OrganizationService(db)
    return await service.get_member_detail(ctx, membership_id)


@org_router.patch(
    "/{organization_id}/members/{membership_id}",
    response_model=MembershipResponse,
    summary="Update organization member classification",
)
async def update_member(
    membership_id: uuid.UUID,
    payload: MembershipUpdateRequest,
    ctx: OrgContext = Depends(require_permission("members.update", authoritative=True)),
    db: AsyncSession = Depends(get_db),
) -> MembershipResponse:
    """Update member classification within the actor's authority."""
    service = OrganizationService(db)
    return await service.update_member(ctx, membership_id, payload)


@org_router.patch(
    "/{organization_id}/members/{membership_id}/status",
    response_model=MembershipResponse,
    summary="Suspend or reactivate a member",
)
async def update_member_status(
    membership_id: uuid.UUID,
    payload: MembershipStatusUpdateRequest,
    ctx: OrgContext = Depends(require_permission("members.suspend", authoritative=True)),
    db: AsyncSession = Depends(get_db),
) -> MembershipResponse:
    """Suspend or reactivate an organization membership within the actor's authority."""
    service = OrganizationService(db)
    return await service.update_member_status(ctx, membership_id, payload.status)


@org_router.delete(
    "/{organization_id}/members/{membership_id}",
    response_model=MessageResponse,
    summary="Remove a member from the organization",
)
async def remove_member(
    membership_id: uuid.UUID,
    ctx: OrgContext = Depends(require_permission("members.remove", authoritative=True)),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Remove a membership without deleting the global user account."""
    service = OrganizationService(db)
    await service.remove_member(ctx, membership_id)
    return MessageResponse(detail="Member removed from organization.")


@org_router.post(
    "/{organization_id}/members",
    response_model=MembershipResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Directly provision a new or existing user into the organization",
)
async def provision_member(
    payload: MemberProvisionRequest,
    ctx: OrgContext = Depends(require_permission("members.create", authoritative=True)),
    db: AsyncSession = Depends(get_db),
) -> MembershipResponse:
    """Provision a new user (email + password) or add an existing user directly to the organization."""
    service = OrganizationService(db)
    return await service.provision_member(ctx, payload)
