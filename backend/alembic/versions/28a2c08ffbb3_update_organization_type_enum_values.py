"""update organization type enum values

Revision ID: 28a2c08ffbb3
Revises: 9acc5d8e96bd
Create Date: 2026-12-18 21:56:39.686092

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '28a2c08ffbb3'
down_revision: Union[str, Sequence[str], None] = '9acc5d8e96bd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema safely without losing existing organization rows."""
    op.execute(
        "CREATE TYPE organization_type_enum_new AS ENUM "
        "('INDIVIDUAL', 'MARKETING_AGENCY', 'BUSINESS_COMPANY', 'OTHER')"
    )
    op.execute(
        """
        ALTER TABLE organizations
        ALTER COLUMN organization_type
        TYPE organization_type_enum_new
        USING (
            CASE organization_type::text
                WHEN 'CONTENT_CREATOR' THEN 'INDIVIDUAL'
                WHEN 'MARKETING_TEAM' THEN 'MARKETING_AGENCY'
                WHEN 'BUSINESS_USER' THEN 'BUSINESS_COMPANY'
                ELSE 'OTHER'
            END
        )::organization_type_enum_new
        """
    )
    op.execute("DROP TYPE organization_type_enum")
    op.execute("ALTER TYPE organization_type_enum_new RENAME TO organization_type_enum")


def downgrade() -> None:
    """Revert organization_type_enum safely."""
    op.execute(
        "CREATE TYPE organization_type_enum_old AS ENUM "
        "('CONTENT_CREATOR', 'MARKETING_TEAM', 'BUSINESS_USER')"
    )
    op.execute(
        """
        ALTER TABLE organizations
        ALTER COLUMN organization_type
        TYPE organization_type_enum_old
        USING (
            CASE organization_type::text
                WHEN 'INDIVIDUAL' THEN 'CONTENT_CREATOR'
                WHEN 'MARKETING_AGENCY' THEN 'MARKETING_TEAM'
                WHEN 'BUSINESS_COMPANY' THEN 'BUSINESS_USER'
                ELSE 'BUSINESS_USER'
            END
        )::organization_type_enum_old
        """
    )
    op.execute("DROP TYPE organization_type_enum")
    op.execute("ALTER TYPE organization_type_enum_old RENAME TO organization_type_enum")
