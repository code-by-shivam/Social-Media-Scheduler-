import asyncio
import json
import logging
import uuid

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect, status
from sqlalchemy import select

from app.core.config import get_settings
from app.core.security import decode_access_token
from app.db.session import AsyncSessionLocal
from app.infrastructure.redis import create_redis_client
from app.modules.notifications.events import user_notifications_channel
from app.modules.organizations.models import Membership, MembershipStatus
from app.modules.users.models import User

logger = logging.getLogger(__name__)

ws_notifications_router = APIRouter(tags=["Notifications WebSocket"])


@ws_notifications_router.websocket("/ws/notifications")
async def notifications_websocket(
    websocket: WebSocket,
    token: str = Query(...),
    organization_id: uuid.UUID | None = Query(default=None),
):
    """Authenticated user-scoped WebSocket for real-time notifications."""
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
        user = (
            await db.execute(
                select(User).where(User.id == user_id, User.is_active.is_(True))
            )
        ).scalar_one_or_none()
        if user is None:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return

        if organization_id is not None:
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

    await websocket.accept()
    settings = get_settings()
    pubsub_redis = create_redis_client(settings.REDIS_URL)
    pubsub = pubsub_redis.pubsub()
    channel = user_notifications_channel(user_id)
    await pubsub.subscribe(channel)

    await websocket.send_text(
        json.dumps(
            {
                "event_type": "connection.established",
                "organization_id": str(organization_id) if organization_id else None,
            }
        )
    )

    async def _forward_redis() -> None:
        try:
            while True:
                msg = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
                if msg and msg.get("data"):
                    raw = msg["data"]
                    if isinstance(raw, bytes):
                        raw = raw.decode("utf-8")
                    if organization_id is not None:
                        try:
                            parsed = json.loads(raw)
                            ev_org = parsed.get("organization_id")
                            if ev_org is not None and ev_org != str(organization_id):
                                continue
                        except Exception:
                            pass
                    await websocket.send_text(raw)
                await asyncio.sleep(0.05)
        except asyncio.CancelledError:
            return
        except Exception:
            return

    async def _heartbeat_loop() -> None:
        try:
            interval = max(10, settings.NOTIFICATION_WEBSOCKET_HEARTBEAT_SECONDS)
            while True:
                await asyncio.sleep(interval)
                await websocket.send_text(json.dumps({"event_type": "heartbeat"}))
        except asyncio.CancelledError:
            return
        except Exception:
            return

    forward_task = asyncio.create_task(_forward_redis())
    heartbeat_task = asyncio.create_task(_heartbeat_loop())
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
        heartbeat_task.cancel()
        try:
            await pubsub.unsubscribe(channel)
            await pubsub.aclose()
            await pubsub_redis.aclose()
        except Exception:
            pass
