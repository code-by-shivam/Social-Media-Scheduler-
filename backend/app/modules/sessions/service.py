from datetime import UTC, datetime, timedelta
import logging
import uuid

from redis.exceptions import RedisError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import constant_time_compare, generate_opaque_token, hash_token
from app.infrastructure.redis import get_redis_client
from app.modules.sessions.models import UserSession
from app.modules.sessions.repository import SessionRepository

logger = logging.getLogger(__name__)


class InvalidRefreshTokenError(Exception):
    """Raised when a refresh token is missing, malformed, or expired."""


class RefreshTokenReuseError(Exception):
    """Raised when a previously rotated or revoked refresh token is reused."""

    def __init__(self, user_id: uuid.UUID, session_id: uuid.UUID, token_family_id: uuid.UUID) -> None:
        super().__init__("Refresh token reuse detected.")
        self.user_id = user_id
        self.session_id = session_id
        self.token_family_id = token_family_id


class SessionService:
    """Manages device sessions, refresh token rotation, and Redis validity cache."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = SessionRepository(db)
        self.settings = get_settings()

    @staticmethod
    def _cache_key(session_id: uuid.UUID) -> str:
        return f"session:valid:{session_id}"

    @staticmethod
    def _build_refresh_token(session_id: uuid.UUID) -> str:
        return f"{session_id}.{generate_opaque_token(48)}"

    @staticmethod
    def _parse_session_id(raw_token: str) -> uuid.UUID:
        parts = raw_token.split(".", 1)
        if len(parts) != 2 or not parts[1]:
            raise InvalidRefreshTokenError("Malformed refresh token.")
        try:
            return uuid.UUID(parts[0])
        except ValueError as exc:
            raise InvalidRefreshTokenError("Invalid refresh token identifier.") from exc

    async def _cache_session_active(self, session_id: uuid.UUID) -> None:
        try:
            client = get_redis_client()
            await client.set(
                self._cache_key(session_id),
                "1",
                ex=self.settings.SESSION_CACHE_TTL_SECONDS,
            )
        except RedisError as exc:
            logger.debug("Redis unavailable caching active session %s: %s", session_id, exc)

    async def invalidate_session_cache(self, session_ids: list[uuid.UUID]) -> None:
        if not session_ids:
            return
        ttl = max(self.settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60, 60)
        try:
            client = get_redis_client()
            pipe = client.pipeline()
            for sid in session_ids:
                pipe.set(self._cache_key(sid), "0", ex=ttl)
            await pipe.execute()
        except RedisError as exc:
            logger.warning("Redis unavailable invalidating session cache: %s", exc)

    async def is_session_active(self, session_id: uuid.UUID) -> bool:
        try:
            client = get_redis_client()
            cached = await client.get(self._cache_key(session_id))
            if cached == "1":
                return True
            if cached == "0":
                return False
        except RedisError as exc:
            logger.debug("Redis unavailable reading session cache %s: %s", session_id, exc)

        session = await self.repo.get_by_id(session_id)
        now = datetime.now(UTC)
        is_active = (
            session is not None
            and session.revoked_at is None
            and session.expires_at > now
        )
        if is_active:
            await self._cache_session_active(session_id)
        else:
            await self.invalidate_session_cache([session_id])
        return is_active

    async def create_session(
        self,
        *,
        user_id: uuid.UUID,
        ip_address: str | None,
        user_agent: str | None,
    ) -> tuple[UserSession, str]:
        session_id = uuid.uuid4()
        token_family_id = uuid.uuid4()
        raw_refresh_token = self._build_refresh_token(session_id)
        expires_at = datetime.now(UTC) + timedelta(days=self.settings.REFRESH_TOKEN_EXPIRE_DAYS)

        session = await self.repo.create(
            session_id=session_id,
            user_id=user_id,
            refresh_token_hash=hash_token(raw_refresh_token),
            token_family_id=token_family_id,
            user_agent=user_agent,
            ip_address=ip_address,
            expires_at=expires_at,
        )
        await self._cache_session_active(session_id)
        return session, raw_refresh_token

    async def rotate_refresh_token(
        self,
        *,
        raw_refresh_token: str,
        ip_address: str | None,
        user_agent: str | None,
    ) -> tuple[UserSession, str]:
        session_id = self._parse_session_id(raw_refresh_token)
        session = await self.repo.get_by_id(session_id, for_update=True)
        if session is None:
            raise InvalidRefreshTokenError("Session not found.")

        now = datetime.now(UTC)
        presented_hash = hash_token(raw_refresh_token)

        if session.revoked_at is not None or not constant_time_compare(
            presented_hash, session.refresh_token_hash
        ):
            family_ids = await self.repo.list_family_session_ids(session.token_family_id)
            await self.repo.revoke_family(session.token_family_id, now)
            await self.invalidate_session_cache(family_ids)
            raise RefreshTokenReuseError(
                user_id=session.user_id,
                session_id=session.id,
                token_family_id=session.token_family_id,
            )

        if session.expires_at <= now:
            await self.repo.revoke_session(session.id, now)
            await self.invalidate_session_cache([session.id])
            raise InvalidRefreshTokenError("Refresh token has expired.")

        new_raw_token = self._build_refresh_token(session.id)
        session.refresh_token_hash = hash_token(new_raw_token)
        session.last_used_at = now
        session.expires_at = now + timedelta(days=self.settings.REFRESH_TOKEN_EXPIRE_DAYS)
        if ip_address:
            session.ip_address = ip_address
        if user_agent:
            session.user_agent = user_agent
        await self.db.flush()
        await self._cache_session_active(session.id)
        return session, new_raw_token

    async def revoke_session(self, session_id: uuid.UUID) -> None:
        now = datetime.now(UTC)
        await self.repo.revoke_session(session_id, now)
        await self.invalidate_session_cache([session_id])

    async def revoke_all_user_sessions(
        self,
        user_id: uuid.UUID,
        exclude_session_id: uuid.UUID | None = None,
    ) -> list[uuid.UUID]:
        now = datetime.now(UTC)
        active_ids = await self.repo.list_active_session_ids_for_user(user_id)
        target_ids = [sid for sid in active_ids if sid != exclude_session_id]
        await self.repo.revoke_all_for_user(user_id, now, exclude_session_id=exclude_session_id)
        await self.invalidate_session_cache(target_ids)
        return target_ids

    async def list_active_sessions(self, user_id: uuid.UUID) -> list[UserSession]:
        return await self.repo.list_active_for_user(user_id, datetime.now(UTC))
