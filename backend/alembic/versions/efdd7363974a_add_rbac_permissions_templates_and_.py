"""add_rbac_permissions_templates_and_audit_extensions

Revision ID: efdd7363974a
Revises: 28a2c08ffbb3
Create Date: 2026-12-19 09:08:51.865356

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'efdd7363974a'
down_revision: Union[str, Sequence[str], None] = '28a2c08ffbb3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema without losing existing data."""
    membership_role_enum = postgresql.ENUM(
        'OWNER', 'ADMIN', 'MEMBER',
        name='membership_role_enum',
        create_type=False,
    )
    member_classification_enum = postgresql.ENUM(
        'CONTENT_CREATOR', 'MARKETING_TEAM', 'BUSINESS_USER',
        name='member_classification_enum',
        create_type=False,
    )

    op.create_table(
        'permission_templates',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('name', sa.String(length=120), nullable=False),
        sa.Column('slug', sa.String(length=64), nullable=False),
        sa.Column('applicable_role', membership_role_enum, nullable=False),
        sa.Column('applicable_member_type', member_classification_enum, nullable=True),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('is_system', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_permission_templates')),
        sa.UniqueConstraint('name', name=op.f('uq_permission_templates_name')),
    )
    op.create_index(op.f('ix_permission_templates_slug'), 'permission_templates', ['slug'], unique=True)

    op.create_table(
        'permissions',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('permission_key', sa.String(length=120), nullable=False),
        sa.Column('display_name', sa.String(length=120), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('category', sa.String(length=64), nullable=False),
        sa.Column('applicable_roles', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('is_delegable', sa.Boolean(), nullable=False),
        sa.Column('is_owner_only', sa.Boolean(), nullable=False),
        sa.Column('is_future', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_permissions')),
    )
    op.create_index(op.f('ix_permissions_category'), 'permissions', ['category'], unique=False)
    op.create_index(op.f('ix_permissions_permission_key'), 'permissions', ['permission_key'], unique=True)

    op.create_table(
        'template_permissions',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('template_id', sa.UUID(), nullable=False),
        sa.Column('permission_id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['permission_id'], ['permissions.id'], name=op.f('fk_template_permissions_permission_id_permissions'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['template_id'], ['permission_templates.id'], name=op.f('fk_template_permissions_template_id_permission_templates'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_template_permissions')),
        sa.UniqueConstraint('template_id', 'permission_id', name='uq_template_permissions_template_permission'),
    )
    op.create_index(op.f('ix_template_permissions_permission_id'), 'template_permissions', ['permission_id'], unique=False)
    op.create_index(op.f('ix_template_permissions_template_id'), 'template_permissions', ['template_id'], unique=False)

    op.create_table(
        'membership_permissions',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('membership_id', sa.UUID(), nullable=False),
        sa.Column('permission_id', sa.UUID(), nullable=False),
        sa.Column('granted_by', sa.UUID(), nullable=True),
        sa.Column('granted_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['granted_by'], ['users.id'], name=op.f('fk_membership_permissions_granted_by_users'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['membership_id'], ['memberships.id'], name=op.f('fk_membership_permissions_membership_id_memberships'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['permission_id'], ['permissions.id'], name=op.f('fk_membership_permissions_permission_id_permissions'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_membership_permissions')),
        sa.UniqueConstraint('membership_id', 'permission_id', name='uq_membership_permissions_membership_permission'),
    )
    op.create_index('ix_membership_permissions_membership_id', 'membership_permissions', ['membership_id'], unique=False)
    op.create_index(op.f('ix_membership_permissions_permission_id'), 'membership_permissions', ['permission_id'], unique=False)

    op.add_column('invitations', sa.Column('template_id', sa.UUID(), nullable=True))
    op.add_column('invitations', sa.Column('initial_permissions', postgresql.JSONB(astext_type=sa.Text()), server_default='[]', nullable=False))
    op.create_foreign_key(op.f('fk_invitations_template_id_permission_templates'), 'invitations', 'permission_templates', ['template_id'], ['id'], ondelete='SET NULL')

    # Preserve existing audit data by renaming actor_id -> actor_user_id and event_type -> action
    op.drop_index(op.f('ix_organization_audit_events_actor_id'), table_name='organization_audit_events')
    op.drop_index(op.f('ix_organization_audit_events_event_type'), table_name='organization_audit_events')
    op.drop_constraint(op.f('fk_organization_audit_events_actor_id_users'), 'organization_audit_events', type_='foreignkey')

    op.alter_column('organization_audit_events', 'actor_id', new_column_name='actor_user_id')
    op.alter_column('organization_audit_events', 'event_type', new_column_name='action')

    op.add_column('organization_audit_events', sa.Column('actor_membership_id', sa.UUID(), nullable=True))
    op.add_column('organization_audit_events', sa.Column('actor_role_at_event', sa.String(length=32), nullable=True))
    op.add_column('organization_audit_events', sa.Column('actor_name_snapshot', sa.String(length=255), nullable=True))
    op.add_column('organization_audit_events', sa.Column('actor_email_snapshot', sa.String(length=255), nullable=True))
    op.add_column('organization_audit_events', sa.Column('target_user_id', sa.UUID(), nullable=True))
    op.add_column('organization_audit_events', sa.Column('outcome', sa.String(length=32), server_default=sa.text("'success'"), nullable=False))
    op.add_column('organization_audit_events', sa.Column('old_values', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False))
    op.add_column('organization_audit_events', sa.Column('new_values', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False))
    op.add_column('organization_audit_events', sa.Column('request_id', sa.String(length=64), nullable=True))

    op.create_foreign_key(op.f('fk_organization_audit_events_actor_user_id_users'), 'organization_audit_events', 'users', ['actor_user_id'], ['id'], ondelete='SET NULL')
    op.create_foreign_key(op.f('fk_organization_audit_events_actor_membership_id_memberships'), 'organization_audit_events', 'memberships', ['actor_membership_id'], ['id'], ondelete='SET NULL')
    op.create_foreign_key(op.f('fk_organization_audit_events_target_user_id_users'), 'organization_audit_events', 'users', ['target_user_id'], ['id'], ondelete='SET NULL')

    op.create_index('ix_org_audit_org_action', 'organization_audit_events', ['organization_id', 'action'], unique=False)
    op.create_index('ix_org_audit_org_actor', 'organization_audit_events', ['organization_id', 'actor_user_id'], unique=False)
    op.create_index('ix_org_audit_org_created', 'organization_audit_events', ['organization_id', 'created_at'], unique=False)
    op.create_index(op.f('ix_organization_audit_events_action'), 'organization_audit_events', ['action'], unique=False)
    op.create_index(op.f('ix_organization_audit_events_actor_membership_id'), 'organization_audit_events', ['actor_membership_id'], unique=False)
    op.create_index(op.f('ix_organization_audit_events_actor_user_id'), 'organization_audit_events', ['actor_user_id'], unique=False)
    op.create_index(op.f('ix_organization_audit_events_request_id'), 'organization_audit_events', ['request_id'], unique=False)
    op.create_index(op.f('ix_organization_audit_events_target_user_id'), 'organization_audit_events', ['target_user_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_organization_audit_events_target_user_id'), table_name='organization_audit_events')
    op.drop_index(op.f('ix_organization_audit_events_request_id'), table_name='organization_audit_events')
    op.drop_index(op.f('ix_organization_audit_events_actor_user_id'), table_name='organization_audit_events')
    op.drop_index(op.f('ix_organization_audit_events_actor_membership_id'), table_name='organization_audit_events')
    op.drop_index(op.f('ix_organization_audit_events_action'), table_name='organization_audit_events')
    op.drop_index('ix_org_audit_org_created', table_name='organization_audit_events')
    op.drop_index('ix_org_audit_org_actor', table_name='organization_audit_events')
    op.drop_index('ix_org_audit_org_action', table_name='organization_audit_events')

    op.drop_constraint(op.f('fk_organization_audit_events_target_user_id_users'), 'organization_audit_events', type_='foreignkey')
    op.drop_constraint(op.f('fk_organization_audit_events_actor_membership_id_memberships'), 'organization_audit_events', type_='foreignkey')
    op.drop_constraint(op.f('fk_organization_audit_events_actor_user_id_users'), 'organization_audit_events', type_='foreignkey')

    op.drop_column('organization_audit_events', 'request_id')
    op.drop_column('organization_audit_events', 'new_values')
    op.drop_column('organization_audit_events', 'old_values')
    op.drop_column('organization_audit_events', 'outcome')
    op.drop_column('organization_audit_events', 'target_user_id')
    op.drop_column('organization_audit_events', 'actor_email_snapshot')
    op.drop_column('organization_audit_events', 'actor_name_snapshot')
    op.drop_column('organization_audit_events', 'actor_role_at_event')
    op.drop_column('organization_audit_events', 'actor_membership_id')

    op.alter_column('organization_audit_events', 'action', new_column_name='event_type')
    op.alter_column('organization_audit_events', 'actor_user_id', new_column_name='actor_id')

    op.create_foreign_key(op.f('fk_organization_audit_events_actor_id_users'), 'organization_audit_events', 'users', ['actor_id'], ['id'], ondelete='SET NULL')
    op.create_index(op.f('ix_organization_audit_events_event_type'), 'organization_audit_events', ['event_type'], unique=False)
    op.create_index(op.f('ix_organization_audit_events_actor_id'), 'organization_audit_events', ['actor_id'], unique=False)

    op.drop_constraint(op.f('fk_invitations_template_id_permission_templates'), 'invitations', type_='foreignkey')
    op.drop_column('invitations', 'initial_permissions')
    op.drop_column('invitations', 'template_id')

    op.drop_index(op.f('ix_membership_permissions_permission_id'), table_name='membership_permissions')
    op.drop_index('ix_membership_permissions_membership_id', table_name='membership_permissions')
    op.drop_table('membership_permissions')

    op.drop_index(op.f('ix_template_permissions_template_id'), table_name='template_permissions')
    op.drop_index(op.f('ix_template_permissions_permission_id'), table_name='template_permissions')
    op.drop_table('template_permissions')

    op.drop_index(op.f('ix_permissions_permission_key'), table_name='permissions')
    op.drop_index(op.f('ix_permissions_category'), table_name='permissions')
    op.drop_table('permissions')

    op.drop_index(op.f('ix_permission_templates_slug'), table_name='permission_templates')
    op.drop_table('permission_templates')
