import asyncio
import json
import logging
import uuid

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect, status
from sqlalchemy import select

from app.core.security import decode_access_token
from app.db.session import AsyncSessionLocal
from app.infrastructure.redis import create_redis_client
from app.core.config import get_settings
from app.modules.organizations.models import Membership, MembershipRole, MembershipStatus
from app.modules.permissions.service import get_effective_permissions
from app.modules.publishing.events import org_publishing_channel

logger = logging.getLogger(__name__)

ws_publishing_router = APIRouter(tags=["Publishing WebSocket"])


@ws_publishing_router.websocket("/ws/publishing")
async def publishing_websocket(
    websocket: WebSocket,
    organization_id: uuid.UUID = Query(...),
    token: str = Query(...),
    job_id: uuid.UUID | None = Query(default=None),
):
    """Authenticated organization-scoped WebSocket for real-time publishing updates."""
    settings = get_settings()
    origin = websocket.headers.get("origin")
    if origin and origin.rstrip("/") not in settings.csrf_allowed_origins:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    try:
        payload = decode_access_token(token)
        user_id = uuid.UUID(str(payload["sub"]))
    except Exception:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    async with AsyncSessionLocal() as db:
        membership = (
            await db.execute(
                select(Membership).where(
                    Membership.organization_id == organization_id,
                    Membership.user_id == user_id,
                    Membership.status == MembershipStatus.ACTIVE,
                )
            )
        ).scalar_one_or_none()
        if membership is None:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return

        if membership.role != MembershipRole.OWNER:
            perms = await get_effective_permissions(db, membership)
            if "publishing.history.view" not in perms and "posts.view" not in perms:
                await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
                return

    await websocket.accept()
    settings = get_settings()
    pubsub_redis = create_redis_client(settings.REDIS_URL)
    pubsub = pubsub_redis.pubsub()
    channel = org_publishing_channel(organization_id)
    await pubsub.subscribe(channel)

    async def _forward_redis():
        try:
            while True:
                msg = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
                if msg and msg.get("data"):
                    raw = msg["data"]
                    if job_id is not None:
                        try:
                            parsed = json.loads(raw)
                            if parsed.get("job_id") != str(job_id):
                                continue
                        except Exception:
                            pass
                    await websocket.send_text(raw)
                await asyncio.sleep(0.05)
        except asyncio.CancelledError:
            return
        except Exception:
            return

    forward_task = asyncio.create_task(_forward_redis())
    try:
        while True:
            data = await websocket.receive_text()
            if len(data) > 4096:
                await websocket.close(code=status.WS_1009_MESSAGE_TOO_BIG)
                break
            if data.strip().lower() == "ping":
                await websocket.send_text(json.dumps({"event_type": "pong"}))
    except WebSocketDisconnect:
        pass
    finally:
        forward_task.cancel()
        try:
            await pubsub.unsubscribe(channel)
            await pubsub.aclose()
            await pubsub_redis.aclose()
        except Exception:
            pass
