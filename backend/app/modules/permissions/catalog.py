from dataclasses import dataclass
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.organizations.models import MemberClassification, Membership, MembershipRole
from app.modules.permissions.models import (
    MembershipPermission,
    Permission,
    PermissionTemplate,
    TemplatePermission,
)


@dataclass(frozen=True, slots=True)
class PermissionSpec:
    """Immutable definition for a platform permission in the catalog."""

    key: str
    display_name: str
    category: str
    description: str
    applicable_roles: tuple[str, ...]
    is_delegable: bool = True
    is_owner_only: bool = False
    is_future: bool = False


@dataclass(frozen=True, slots=True)
class TemplateSpec:
    """Immutable definition for a default permission template."""

    slug: str
    name: str
    applicable_role: MembershipRole
    applicable_member_type: MemberClassification | None
    description: str
    permission_keys: tuple[str, ...]


PERMISSION_CATALOG: tuple[PermissionSpec, ...] = (
    # Team Management
    PermissionSpec(
        key="members.view",
        display_name="View Members",
        category="Team Management",
        description="View organization member profiles, roles, classifications, and status.",
        applicable_roles=("OWNER", "ADMIN"),
    ),
    PermissionSpec(
        key="members.create",
        display_name="Create Users",
        category="Team Management",
        description="Provision new user accounts or add existing users directly to the organization.",
        applicable_roles=("OWNER", "ADMIN"),
    ),
    PermissionSpec(
        key="members.update",
        display_name="Update Members",
        category="Team Management",
        description="Update member classification and profile metadata within authority.",
        applicable_roles=("OWNER", "ADMIN"),
    ),
    PermissionSpec(
        key="members.suspend",
        display_name="Suspend & Reactivate Members",
        category="Team Management",
        description="Suspend active members or reactivate suspended members within authority.",
        applicable_roles=("OWNER", "ADMIN"),
    ),
    PermissionSpec(
        key="members.remove",
        display_name="Remove Members",
        category="Team Management",
        description="Remove members from the organization without deleting global accounts.",
        applicable_roles=("OWNER", "ADMIN"),
    ),
    PermissionSpec(
        key="members.permissions.manage",
        display_name="Manage Member Permissions",
        category="Team Management",
        description="Delegate and customize granular permissions for ordinary members.",
        applicable_roles=("OWNER", "ADMIN"),
    ),
    # Workspace Management
    PermissionSpec(
        key="organization.view",
        display_name="View Organization",
        category="Workspace Management",
        description="View organization profile, workspace details, and logo.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
    ),
    PermissionSpec(
        key="organization.update",
        display_name="Manage Workspace Settings",
        category="Workspace Management",
        description="Modify organization profile details, logo, and timezone (archiving remains Owner only).",
        applicable_roles=("OWNER", "ADMIN"),
        is_delegable=True,
        is_owner_only=False,
    ),
    # Social Account Management
    PermissionSpec(
        key="social_accounts.view",
        display_name="View Social Accounts",
        category="Social Accounts",
        description="View connected social media accounts and channel status.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="social_accounts.connect",
        display_name="Connect Social Accounts",
        category="Social Accounts",
        description="Connect new social media accounts to the organization workspace.",
        applicable_roles=("OWNER", "ADMIN"),
        is_future=False,
    ),
    PermissionSpec(
        key="social_accounts.disconnect",
        display_name="Disconnect Social Accounts",
        category="Social Accounts",
        description="Disconnect existing social media accounts from the workspace.",
        applicable_roles=("OWNER", "ADMIN"),
        is_future=False,
    ),
    PermissionSpec(
        key="social_accounts.reconnect",
        display_name="Reconnect Social Accounts",
        category="Social Accounts",
        description="Re-authorize and reconnect social media accounts requiring attention.",
        applicable_roles=("OWNER", "ADMIN"),
        is_future=False,
    ),
    PermissionSpec(
        key="social_accounts.sync",
        display_name="Synchronize Social Accounts",
        category="Social Accounts",
        description="Synchronize account profile metadata and capabilities from providers.",
        applicable_roles=("OWNER", "ADMIN"),
        is_future=False,
    ),
    PermissionSpec(
        key="social_accounts.assign",
        display_name="Assign Social Accounts",
        category="Social Accounts",
        description="Assign permitted social media accounts to organization members.",
        applicable_roles=("OWNER", "ADMIN"),
        is_future=False,
    ),
    PermissionSpec(
        key="social_accounts.manage",
        display_name="Manage Social Accounts",
        category="Social Accounts",
        description="Configure social account settings and channel defaults.",
        applicable_roles=("OWNER", "ADMIN"),
        is_future=False,
    ),
    # Content Management
    PermissionSpec(
        key="posts.view",
        display_name="View Posts",
        category="Content Management",
        description="View drafts, scheduled posts, approval queues, and published posts.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="posts.create",
        display_name="Create Posts",
        category="Content Management",
        description="Create new social media post drafts.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="posts.edit",
        display_name="Edit Posts",
        category="Content Management",
        description="Edit permitted post drafts and pending content.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="posts.delete",
        display_name="Delete Posts",
        category="Content Management",
        description="Delete permitted post drafts and unscheduled content.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    # Publishing and Scheduling
    PermissionSpec(
        key="posts.schedule",
        display_name="Schedule Posts",
        category="Publishing and Scheduling",
        description="Schedule approved or permitted posts for future publishing.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="posts.reschedule",
        display_name="Reschedule Scheduled Posts",
        category="Publishing and Scheduling",
        description="Reschedule eligible scheduled posts to a new publication time.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="posts.cancel",
        display_name="Cancel Scheduled Posts",
        category="Publishing and Scheduling",
        description="Cancel scheduled posts before publication.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="posts.retry",
        display_name="Retry Failed Publications",
        category="Publishing and Scheduling",
        description="Manually retry eligible failed publishing targets.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="posts.recurring",
        display_name="Manage Recurring Posts",
        category="Publishing and Scheduling",
        description="Create, edit, pause, resume, and cancel recurring post rules.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="publishing.history.view",
        display_name="View Publishing History",
        category="Publishing and Scheduling",
        description="View publishing queue, target attempt details, and publishing history.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="posts.publish",
        display_name="Publish Posts Directly",
        category="Publishing and Scheduling",
        description="Publish posts directly without requiring approval.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    # Approval Workflow
    PermissionSpec(
        key="posts.submit_for_approval",
        display_name="Submit Posts for Approval",
        category="Approval Workflow",
        description="Submit draft posts into the organization approval workflow.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="posts.approve",
        display_name="Approve Posts",
        category="Approval Workflow",
        description="Approve submitted posts for scheduling and publication.",
        applicable_roles=("OWNER", "ADMIN"),
        is_future=False,
    ),
    PermissionSpec(
        key="posts.reject",
        display_name="Reject Posts",
        category="Approval Workflow",
        description="Reject submitted posts with feedback for revision.",
        applicable_roles=("OWNER", "ADMIN"),
        is_future=False,
    ),
    # Campaign Management
    PermissionSpec(
        key="campaigns.view",
        display_name="View Campaigns",
        category="Campaign Management",
        description="View marketing campaigns and associated content plans.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="campaigns.create",
        display_name="Create Campaigns",
        category="Campaign Management",
        description="Create new marketing campaigns.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="campaigns.edit",
        display_name="Edit Campaigns",
        category="Campaign Management",
        description="Edit existing marketing campaigns.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="campaigns.delete",
        display_name="Delete Campaigns",
        category="Campaign Management",
        description="Delete marketing campaigns.",
        applicable_roles=("OWNER", "ADMIN"),
        is_future=False,
    ),
    PermissionSpec(
        key="campaigns.archive",
        display_name="Archive Campaigns",
        category="Campaign Management",
        description="Archive completed or inactive campaigns into read-only mode.",
        applicable_roles=("OWNER", "ADMIN"),
        is_future=False,
    ),
    PermissionSpec(
        key="campaigns.assign_members",
        display_name="Assign Campaign Members",
        category="Campaign Management",
        description="Assign and remove organization members on campaigns.",
        applicable_roles=("OWNER", "ADMIN"),
        is_future=False,
    ),
    PermissionSpec(
        key="campaigns.manage_accounts",
        display_name="Manage Campaign Accounts",
        category="Campaign Management",
        description="Configure target social accounts for campaigns.",
        applicable_roles=("OWNER", "ADMIN"),
        is_future=False,
    ),
    PermissionSpec(
        key="campaigns.manage_posts",
        display_name="Manage Campaign Posts",
        category="Campaign Management",
        description="Associate and remove posts within campaigns.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="campaigns.pause",
        display_name="Pause Campaigns",
        category="Campaign Management",
        description="Pause active campaigns to hold pending publications.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="campaigns.resume",
        display_name="Resume Campaigns",
        category="Campaign Management",
        description="Resume paused campaigns and resolve missed publications.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    # Analytics
    PermissionSpec(
        key="analytics.read",
        display_name="Access Analytics",
        category="Analytics",
        description="Access the Analytics module and view permitted analytics summaries.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="analytics.organization.read",
        display_name="View Organization Analytics",
        category="Analytics",
        description="View organization-wide overview analytics across all workspace channels.",
        applicable_roles=("OWNER", "ADMIN"),
        is_future=False,
    ),
    PermissionSpec(
        key="analytics.platform.read",
        display_name="View Platform Analytics",
        category="Analytics",
        description="View analytics broken down by supported social media platforms.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="analytics.account.read",
        display_name="View Account Analytics",
        category="Analytics",
        description="View individual social account performance, audience growth, and sync status.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="analytics.post.read",
        display_name="View Post Analytics",
        category="Analytics",
        description="View post-level and publishing-target engagement metrics.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="analytics.campaign.read",
        display_name="View Campaign Analytics",
        category="Analytics",
        description="View campaign-level performance, completion rate, and platform contributions.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="analytics.publishing.read",
        display_name="View Publishing Analytics",
        category="Analytics",
        description="View publishing success, failures, retries, and scheduling delay metrics.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="analytics.compare",
        display_name="Compare Performance",
        category="Analytics",
        description="Compare performance across platforms, accounts, campaigns, and periods.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="analytics.refresh",
        display_name="Refresh Analytics",
        category="Analytics",
        description="Trigger manual analytics synchronization for authorized accounts.",
        applicable_roles=("OWNER", "ADMIN"),
        is_future=False,
    ),
    # Reports
    PermissionSpec(
        key="reports.read",
        display_name="Access & View Reports",
        category="Reports",
        description="Access the Reports module and view permitted report history and details.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="reports.organization.read",
        display_name="View Organization-wide Reports",
        category="Reports",
        description="Generate and view organization-wide reports across all workspace accounts.",
        applicable_roles=("OWNER", "ADMIN"),
        is_future=False,
    ),
    PermissionSpec(
        key="reports.create",
        display_name="Generate Reports",
        category="Reports",
        description="Configure and generate new analytics and performance reports.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="reports.download.pdf",
        display_name="Download PDF",
        category="Reports",
        description="Download generated reports in PDF format.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="reports.download.csv",
        display_name="Download CSV",
        category="Reports",
        description="Download generated reports in CSV format.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="reports.download.excel",
        display_name="Download Excel",
        category="Reports",
        description="Download generated reports in Excel (.xlsx) format.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="reports.retry",
        display_name="Retry Report Generation",
        category="Reports",
        description="Retry failed report generation jobs.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="reports.delete",
        display_name="Delete Reports",
        category="Reports",
        description="Delete generated analytics reports (Members can delete their own reports only).",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    # Media Library
    PermissionSpec(
        key="media.view",
        display_name="View Media Library",
        category="Media Library",
        description="Browse and preview organization media assets.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="media.upload",
        display_name="Upload Media",
        category="Media Library",
        description="Upload images and media assets to the organization library.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    PermissionSpec(
        key="media.delete",
        display_name="Delete Media",
        category="Media Library",
        description="Remove media assets from the organization library.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=False,
    ),
    # Notifications (Upcoming)
    PermissionSpec(
        key="notifications.view",
        display_name="View Notifications",
        category="Notifications",
        description="View workspace alerts and workflow notifications.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=True,
    ),
    PermissionSpec(
        key="notifications.manage",
        display_name="Manage Notifications",
        category="Notifications",
        description="Configure notification preferences and alert rules.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
        is_future=True,
    ),
    # Audit Logs
    PermissionSpec(
        key="audit.members.view",
        display_name="View Member Audit Logs",
        category="Audit Logs",
        description="View organization audit logs for ordinary member activities.",
        applicable_roles=("OWNER", "ADMIN"),
    ),
    PermissionSpec(
        key="audit.members.export",
        display_name="Export Member Audit Logs",
        category="Audit Logs",
        description="Export permitted member audit logs as CSV.",
        applicable_roles=("OWNER", "ADMIN"),
    ),
    PermissionSpec(
        key="audit.self.view",
        display_name="View Own Activity History",
        category="Audit Logs",
        description="View your own organization activity history.",
        applicable_roles=("OWNER", "ADMIN", "MEMBER"),
    ),
)

PERMISSION_SPEC_BY_KEY: dict[str, PermissionSpec] = {
    spec.key: spec for spec in PERMISSION_CATALOG
}

ALL_PERMISSION_KEYS: frozenset[str] = frozenset(PERMISSION_SPEC_BY_KEY.keys())

DEFAULT_TEMPLATES: tuple[TemplateSpec, ...] = (
    TemplateSpec(
        slug="admin",
        name="Administrator Default",
        applicable_role=MembershipRole.ADMIN,
        applicable_member_type=None,
        description=(
            "Standard operational administration: member management, content and campaign "
            "oversight, and member audit visibility. Permission delegation, social account "
            "disconnection, and direct publishing remain disabled unless explicitly granted."
        ),
        permission_keys=(
            "organization.view",
            "members.view",
            "members.create",
            "members.update",
            "members.suspend",
            "members.remove",
            "social_accounts.view",
            "social_accounts.connect",
            "social_accounts.sync",
            "social_accounts.reconnect",
            "social_accounts.assign",
            "social_accounts.manage",
            "posts.view",
            "posts.create",
            "posts.edit",
            "posts.delete",
            "posts.schedule",
            "posts.reschedule",
            "posts.cancel",
            "posts.retry",
            "posts.recurring",
            "publishing.history.view",
            "posts.submit_for_approval",
            "posts.approve",
            "posts.reject",
            "campaigns.view",
            "campaigns.create",
            "campaigns.edit",
            "campaigns.delete",
            "campaigns.archive",
            "campaigns.assign_members",
            "campaigns.manage_accounts",
            "campaigns.manage_posts",
            "campaigns.pause",
            "campaigns.resume",
            "media.view",
            "media.upload",
            "media.delete",
            "analytics.read",
            "analytics.organization.read",
            "analytics.platform.read",
            "analytics.account.read",
            "analytics.post.read",
            "analytics.campaign.read",
            "analytics.publishing.read",
            "analytics.compare",
            "analytics.refresh",
            "reports.read",
            "reports.organization.read",
            "reports.create",
            "reports.download.pdf",
            "reports.download.csv",
            "reports.download.excel",
            "reports.retry",
            "reports.delete",
            "notifications.view",
            "notifications.manage",
            "audit.members.view",
            "audit.members.export",
            "audit.self.view",
        ),
    ),
    TemplateSpec(
        slug="content_creator",
        name="Content Creator Default",
        applicable_role=MembershipRole.MEMBER,
        applicable_member_type=MemberClassification.CONTENT_CREATOR,
        description=(
            "Create and edit posts, upload media, submit posts for approval, and view "
            "analytics. Direct publishing is disabled by default."
        ),
        permission_keys=(
            "organization.view",
            "social_accounts.view",
            "posts.view",
            "posts.create",
            "posts.edit",
            "posts.submit_for_approval",
            "media.view",
            "media.upload",
            "analytics.read",
            "analytics.account.read",
            "analytics.post.read",
            "notifications.view",
            "audit.self.view",
        ),
    ),
    TemplateSpec(
        slug="marketing_team",
        name="Marketing Team Default",
        applicable_role=MembershipRole.MEMBER,
        applicable_member_type=MemberClassification.MARKETING_TEAM,
        description=(
            "Manage campaigns, create and schedule permitted posts, submit content for "
            "approval, view analytics, and generate reports."
        ),
        permission_keys=(
            "organization.view",
            "social_accounts.view",
            "campaigns.view",
            "campaigns.create",
            "campaigns.edit",
            "campaigns.manage_posts",
            "posts.view",
            "posts.create",
            "posts.edit",
            "posts.schedule",
            "posts.reschedule",
            "posts.recurring",
            "publishing.history.view",
            "posts.submit_for_approval",
            "media.view",
            "media.upload",
            "analytics.read",
            "analytics.platform.read",
            "analytics.account.read",
            "analytics.post.read",
            "analytics.campaign.read",
            "analytics.publishing.read",
            "analytics.compare",
            "reports.read",
            "reports.create",
            "reports.download.pdf",
            "reports.download.csv",
            "reports.download.excel",
            "reports.retry",
            "notifications.view",
            "audit.self.view",
        ),
    ),
    TemplateSpec(
        slug="business_user",
        name="Business User Default",
        applicable_role=MembershipRole.MEMBER,
        applicable_member_type=MemberClassification.BUSINESS_USER,
        description=(
            "Read-only visibility into posts, campaigns, analytics, and report exports."
        ),
        permission_keys=(
            "organization.view",
            "social_accounts.view",
            "posts.view",
            "publishing.history.view",
            "campaigns.view",
            "analytics.read",
            "analytics.platform.read",
            "analytics.account.read",
            "analytics.campaign.read",
            "reports.read",
            "reports.download.pdf",
            "reports.download.csv",
            "reports.download.excel",
            "notifications.view",
            "audit.self.view",
        ),
    ),
)

LEGACY_ADMIN_BASELINE_KEYS: tuple[str, ...] = (
    "organization.view",
    "members.view",
    "members.create",
    "members.suspend",
    "members.remove",
    "audit.self.view",
)

LEGACY_MEMBER_BASELINE_KEYS: tuple[str, ...] = (
    "organization.view",
    "audit.self.view",
)


async def seed_permissions_and_templates(db: AsyncSession) -> dict[str, Permission]:
    """Idempotently seed all catalog permissions and default permission templates."""
    existing_perms = {
        p.permission_key: p
        for p in (await db.execute(select(Permission))).scalars().all()
    }

    for spec in PERMISSION_CATALOG:
        perm = existing_perms.get(spec.key)
        if perm is None:
            perm = Permission(
                permission_key=spec.key,
                display_name=spec.display_name,
                description=spec.description,
                category=spec.category,
                applicable_roles=list(spec.applicable_roles),
                is_active=True,
                is_delegable=spec.is_delegable,
                is_owner_only=spec.is_owner_only,
                is_future=spec.is_future,
            )
            db.add(perm)
            existing_perms[spec.key] = perm
        else:
            perm.display_name = spec.display_name
            perm.description = spec.description
            perm.category = spec.category
            perm.applicable_roles = list(spec.applicable_roles)
            perm.is_delegable = spec.is_delegable
            perm.is_owner_only = spec.is_owner_only
            perm.is_future = spec.is_future

    await db.flush()

    # Remove deprecated invitation permission if it still exists
    deprecated_keys = set(existing_perms.keys()) - ALL_PERMISSION_KEYS
    if deprecated_keys:
        from sqlalchemy import delete as sa_delete
        await db.execute(
            sa_delete(Permission).where(Permission.permission_key.in_(list(deprecated_keys)))
        )
        for k in deprecated_keys:
            existing_perms.pop(k, None)
        await db.flush()

    existing_templates = {
        t.slug: t
        for t in (await db.execute(select(PermissionTemplate))).scalars().all()
    }

    for tmpl_spec in DEFAULT_TEMPLATES:
        tmpl = existing_templates.get(tmpl_spec.slug)
        if tmpl is None:
            tmpl = PermissionTemplate(
                name=tmpl_spec.name,
                slug=tmpl_spec.slug,
                applicable_role=tmpl_spec.applicable_role,
                applicable_member_type=tmpl_spec.applicable_member_type,
                description=tmpl_spec.description,
                is_system=True,
            )
            db.add(tmpl)
            await db.flush()
            existing_templates[tmpl_spec.slug] = tmpl

            for key in tmpl_spec.permission_keys:
                perm = existing_perms[key]
                db.add(
                    TemplatePermission(
                        template_id=tmpl.id,
                        permission_id=perm.id,
                    )
                )
        else:
            # Ensure template metadata stays current without overwriting custom admin edits
            # if someone customized template permissions, only add missing mappings on first seed
            existing_tp_ids = set(
                (
                    await db.execute(
                        select(TemplatePermission.permission_id).where(
                            TemplatePermission.template_id == tmpl.id
                        )
                    )
                )
                .scalars()
                .all()
            )
            if tmpl.is_system or not existing_tp_ids:
                for key in tmpl_spec.permission_keys:
                    perm = existing_perms.get(key)
                    if perm is not None and perm.id not in existing_tp_ids:
                        db.add(
                            TemplatePermission(
                                template_id=tmpl.id,
                                permission_id=perm.id,
                            )
                        )
                        existing_tp_ids.add(perm.id)

    await db.flush()
    return existing_perms


async def backfill_existing_memberships(
    db: AsyncSession,
    perms_by_key: dict[str, Permission] | None = None,
) -> int:
    """Safely backfill existing memberships using a least-privilege policy.

    - OWNER: inherent authority within their own organization (no explicit rows needed).
    - ADMIN: receives only legacy baseline operational permissions (no elevated delegation/publish).
    - MEMBER: receives only minimal organization view and self-audit permissions.
    Existing memberships that already have any explicit permissions are left untouched.
    """
    if perms_by_key is None:
        perms_by_key = {
            p.permission_key: p
            for p in (await db.execute(select(Permission))).scalars().all()
        }

    memberships = (
        await db.execute(
            select(Membership).where(Membership.role != MembershipRole.OWNER)
        )
    ).scalars().all()

    if not memberships:
        return 0

    existing_membership_ids = set(
        (
            await db.execute(
                select(MembershipPermission.membership_id).distinct()
            )
        )
        .scalars()
        .all()
    )

    granted_count = 0
    for membership in memberships:
        if membership.id in existing_membership_ids:
            continue
        keys = (
            LEGACY_ADMIN_BASELINE_KEYS
            if membership.role == MembershipRole.ADMIN
            else LEGACY_MEMBER_BASELINE_KEYS
        )
        for key in keys:
            perm = perms_by_key.get(key)
            if perm is not None and perm.is_active:
                db.add(
                    MembershipPermission(
                        membership_id=membership.id,
                        permission_id=perm.id,
                        granted_by=None,
                    )
                )
                granted_count += 1

    await db.flush()
    return granted_count


async def sanitize_violating_membership_permissions(db: AsyncSession) -> int:
    """Remove existing MembershipPermission rows that violate role restrictions without touching valid custom permissions."""
    rows = (
        await db.execute(
            select(MembershipPermission, Membership, Permission)
            .join(Membership, Membership.id == MembershipPermission.membership_id)
            .join(Permission, Permission.id == MembershipPermission.permission_id)
        )
    ).all()

    removed = 0
    for mp, membership, perm in rows:
        spec = PERMISSION_SPEC_BY_KEY.get(perm.permission_key)
        if spec is None or membership.role.value not in spec.applicable_roles or not spec.is_delegable:
            await db.delete(mp)
            removed += 1

    if removed:
        await db.flush()
    return removed
