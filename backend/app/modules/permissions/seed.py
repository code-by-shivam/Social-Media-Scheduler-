import asyncio
import sys

from app.db.session import AsyncSessionLocal, dispose_database_engine
from app.modules.audit.models import AuthAuditLog, OrganizationAuditEvent  # noqa: F401
from app.modules.organizations.models import Membership, Organization  # noqa: F401
from app.modules.permissions.catalog import (
    backfill_existing_memberships,
    seed_permissions_and_templates,
)
from app.modules.sessions.models import UserSession  # noqa: F401
from app.modules.users.models import OAuthAccount, User  # noqa: F401


async def run_seed() -> None:
    async with AsyncSessionLocal() as db:
        perms = await seed_permissions_and_templates(db)
        backfilled = await backfill_existing_memberships(db, perms)
        await db.commit()
        print(f"Seeded {len(perms)} permissions and backfilled {backfilled} membership permissions.")
    await dispose_database_engine()


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(run_seed())
