from fastapi import APIRouter

from app.api.v1.endpoints import health
from app.modules.analytics.router import analytics_router, reports_router
from app.modules.audit.router import audit_router
from app.modules.auth.router import router as auth_router
from app.modules.calendar.router import calendar_router
from app.modules.campaigns.router import campaigns_router
from app.modules.notifications.router import notifications_router
from app.modules.notifications.ws_router import ws_notifications_router
from app.modules.organizations.router import org_router
from app.modules.permissions.router import org_permissions_router, permissions_router
from app.modules.posts.router import posts_router
from app.modules.publishing.router import publishing_router
from app.modules.publishing.ws_router import ws_publishing_router
from app.modules.social_accounts.router import (
    composio_callback_router,
    member_social_accounts_router,
    social_accounts_router,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth_router)
api_router.include_router(org_router)
api_router.include_router(permissions_router)
api_router.include_router(org_permissions_router)
api_router.include_router(audit_router)
api_router.include_router(social_accounts_router)
api_router.include_router(member_social_accounts_router)
api_router.include_router(composio_callback_router)
api_router.include_router(posts_router)
api_router.include_router(publishing_router)
api_router.include_router(calendar_router)
api_router.include_router(campaigns_router)
api_router.include_router(analytics_router)
api_router.include_router(reports_router)
api_router.include_router(notifications_router)
api_router.include_router(ws_publishing_router)
api_router.include_router(ws_notifications_router)
