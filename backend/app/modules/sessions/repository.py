from datetime import datetime
import uuid

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.sessions.models import UserSession


class SessionRepository:
    """Database operations for user authentication sessions."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(
        self,
        *,
        session_id: uuid.UUID,
        user_id: uuid.UUID,
        refresh_token_hash: str,
        token_family_id: uuid.UUID,
        user_agent: str | None,
        ip_address: str | None,
        expires_at: datetime,
    ) -> UserSession:
        session = UserSession(
            id=session_id,
            user_id=user_id,
            refresh_token_hash=refresh_token_hash,
            token_family_id=token_family_id,
            user_agent=user_agent,
            ip_address=ip_address,
            expires_at=expires_at,
        )
        self.db.add(session)
        await self.db.flush()
        return session

    async def get_by_id(self, session_id: uuid.UUID, for_update: bool = False) -> UserSession | None:
        stmt = select(UserSession).where(UserSession.id == session_id)
        if for_update:
            stmt = stmt.with_for_update()
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_active_for_user(self, user_id: uuid.UUID, now: datetime) -> list[UserSession]:
        stmt = (
            select(UserSession)
            .where(
                UserSession.user_id == user_id,
                UserSession.revoked_at.is_(None),
                UserSession.expires_at > now,
            )
            .order_by(UserSession.last_used_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def list_family_session_ids(self, token_family_id: uuid.UUID) -> list[uuid.UUID]:
        stmt = select(UserSession.id).where(UserSession.token_family_id == token_family_id)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def list_active_session_ids_for_user(self, user_id: uuid.UUID) -> list[uuid.UUID]:
        stmt = select(UserSession.id).where(
            UserSession.user_id == user_id,
            UserSession.revoked_at.is_(None),
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def revoke_session(self, session_id: uuid.UUID, now: datetime) -> None:
        stmt = (
            update(UserSession)
            .where(UserSession.id == session_id, UserSession.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        await self.db.execute(stmt)

    async def revoke_family(self, token_family_id: uuid.UUID, now: datetime) -> None:
        stmt = (
            update(UserSession)
            .where(UserSession.token_family_id == token_family_id, UserSession.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        await self.db.execute(stmt)

    async def revoke_all_for_user(
        self,
        user_id: uuid.UUID,
        now: datetime,
        exclude_session_id: uuid.UUID | None = None,
    ) -> None:
        stmt = (
            update(UserSession)
            .where(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        if exclude_session_id is not None:
            stmt = stmt.where(UserSession.id != exclude_session_id)
        await self.db.execute(stmt)
