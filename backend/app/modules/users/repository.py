from datetime import UTC, datetime
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.users.models import OAuthAccount, User


class UserRepository:
    """Database operations for users and linked OAuth accounts."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, user_id: uuid.UUID, include_oauth: bool = False) -> User | None:
        stmt = select(User).where(User.id == user_id)
        if include_oauth:
            stmt = stmt.options(selectinload(User.oauth_accounts))
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str, include_oauth: bool = False) -> User | None:
        stmt = select(User).where(User.email == email)
        if include_oauth:
            stmt = stmt.options(selectinload(User.oauth_accounts))
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def create(
        self,
        full_name: str,
        email: str,
        password_hash: str | None = None,
        avatar_url: str | None = None,
    ) -> User:
        user = User(
            full_name=full_name,
            email=email,
            password_hash=password_hash,
            avatar_url=avatar_url,
            is_active=True,
        )
        self.db.add(user)
        await self.db.flush()
        return user

    async def update_last_login(self, user: User) -> None:
        user.last_login_at = datetime.now(UTC)
        await self.db.flush()

    async def update_password(self, user: User, new_password_hash: str) -> None:
        user.password_hash = new_password_hash
        await self.db.flush()

    async def get_oauth_account(self, provider: str, provider_account_id: str) -> OAuthAccount | None:
        stmt = (
            select(OAuthAccount)
            .where(
                OAuthAccount.provider == provider,
                OAuthAccount.provider_account_id == provider_account_id,
            )
            .options(selectinload(OAuthAccount.user))
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_oauth_account(self, user_id: uuid.UUID, provider: str) -> OAuthAccount | None:
        stmt = select(OAuthAccount).where(
            OAuthAccount.user_id == user_id,
            OAuthAccount.provider == provider,
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def create_oauth_account(
        self,
        user_id: uuid.UUID,
        provider: str,
        provider_account_id: str,
    ) -> OAuthAccount:
        account = OAuthAccount(
            user_id=user_id,
            provider=provider,
            provider_account_id=provider_account_id,
        )
        self.db.add(account)
        await self.db.flush()
        return account
