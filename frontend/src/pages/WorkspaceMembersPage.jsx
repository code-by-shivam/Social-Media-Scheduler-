import { useState } from "react";
import {
  ChevronLeft,
  ChevronRight,
  Eye,
  KeyRound,
  Loader2,
  Search,
  Share2,
  Shield,
  ShieldOff,
  Trash2,
  UserCheck,
  UserPlus,
  Users,
} from "lucide-react";
import { useParams } from "react-router-dom";
import { toast } from "sonner";
import CreateMemberDrawer from "@/components/members/CreateMemberDrawer";
import PermissionDrawer from "@/components/permissions/PermissionDrawer";
import PermissionGuard from "@/components/permissions/PermissionGuard";
import AssignMemberAccountsDrawer from "@/components/social-accounts/AssignMemberAccountsDrawer";
import ConfirmDialog from "@/components/ui/confirm-dialog";
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import WorkspaceShell from "@/components/workspace/WorkspaceShell";
import { MEMBER_CLASSIFICATION_LABELS, ROLE_LABELS } from "@/constants/organization";
import {
  useOrganization,
  useOrganizationMembersPaginated,
  useRemoveMemberMutation,
  useUpdateMemberStatusMutation,
} from "@/hooks/useOrganizations";
import { useHasPermission, useMyEffectivePermissions } from "@/hooks/usePermissions";
import { getApiErrorMessage } from "@/services/api";

function getInitials(name = "") {
  return (
    name
      .split(" ")
      .filter(Boolean)
      .slice(0, 2)
      .map((p) => p[0]?.toUpperCase())
      .join("") || "?"
  );
}

export default function WorkspaceMembersPage() {
  const { organizationId } = useParams();
  const { data: organization } = useOrganization(organizationId);
  const { data: myPerms } = useMyEffectivePermissions(organizationId);
  const { allowed: canViewMembers } = useHasPermission(organizationId, "members.view");
  const { allowed: canCreateUsers } = useHasPermission(organizationId, "members.create");
  const { allowed: canSuspend } = useHasPermission(organizationId, "members.suspend");
  const { allowed: canRemove } = useHasPermission(organizationId, "members.remove");
  const { allowed: canManagePerms } = useHasPermission(
    organizationId,
    "members.permissions.manage"
  );
  const { allowed: canAssignSocialAccounts } = useHasPermission(
    organizationId,
    "social_accounts.assign"
  );

  const [search, setSearch] = useState("");
  const [roleFilter, setRoleFilter] = useState("");
  const [memberTypeFilter, setMemberTypeFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [page, setPage] = useState(1);

  const [permDrawerMemberId, setPermDrawerMemberId] = useState(null);
  const [assignSocialMemberId, setAssignSocialMemberId] = useState(null);
  const [createDrawerOpen, setCreateDrawerOpen] = useState(false);
  const [detailMember, setDetailMember] = useState(null);
  const [confirmAction, setConfirmAction] = useState(null);

  const { data: membersData, isLoading } = useOrganizationMembersPaginated(
    organizationId,
    {
      search: search.trim() || undefined,
      role: roleFilter || undefined,
      member_type: memberTypeFilter || undefined,
      status: statusFilter || undefined,
      page,
      page_size: 10,
    },
    Boolean(organization && canViewMembers)
  );

  const updateStatusMutation = useUpdateMemberStatusMutation(organizationId);
  const removeMutation = useRemoveMemberMutation(organizationId);

  const members = membersData?.items || [];
  const summary = membersData?.summary || {
    total_members: 0,
    administrators: 0,
    active_members: 0,
    suspended_members: 0,
  };
  const totalPages = membersData?.total_pages || 1;
  const totalCount = membersData?.total || 0;

  const isOwner = myPerms?.is_owner || organization?.current_role === "OWNER";

  const handleConfirmAction = async () => {
    if (!confirmAction) return;
    try {
      if (confirmAction.type === "SUSPEND") {
        await updateStatusMutation.mutateAsync({
          membershipId: confirmAction.member.id,
          status: "SUSPENDED",
        });
        toast.success("Member suspended.");
      } else if (confirmAction.type === "REACTIVATE") {
        await updateStatusMutation.mutateAsync({
          membershipId: confirmAction.member.id,
          status: "ACTIVE",
        });
        toast.success("Member reactivated.");
      } else if (confirmAction.type === "REMOVE") {
        await removeMutation.mutateAsync(confirmAction.member.id);
        toast.success("Member removed from organization.");
      }
      setConfirmAction(null);
    } catch (err) {
      setConfirmAction(null);
      toast.error(getApiErrorMessage(err, "Unable to complete member action."));
    }
  };

  return (
    <WorkspaceShell organizationId={organizationId}>
      {({ organization: org, user }) => {
        if (!org) return null;

        return (
          <PermissionGuard
            organizationId={organizationId}
            permission="members.view"
            showForbiddenBanner
          >
            <div className="space-y-6">
              {/* Page Header */}
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <h1 className="font-heading text-xl font-semibold text-foreground">Team Members</h1>
                  <p className="mt-1 text-sm text-muted-foreground">
                    Manage workspace members, roles, classifications, and granular permissions.
                  </p>
                </div>
                {canCreateUsers && (
                  <button
                    type="button"
                    onClick={() => setCreateDrawerOpen(true)}
                    className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground shadow-xs hover:bg-primary-hover"
                  >
                    <UserPlus className="h-4 w-4" />
                    <span>Create User</span>
                  </button>
                )}
              </div>

              {/* Summary Cards */}
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <div className="rounded-xl border border-border bg-card p-4 text-card-foreground shadow-2xs">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium text-muted-foreground">Total Members</span>
                    <Users className="h-4 w-4 text-brand" />
                  </div>
                  <p className="mt-2 text-2xl font-bold text-foreground">{summary.total_members}</p>
                </div>
                <div className="rounded-xl border border-border bg-card p-4 text-card-foreground shadow-2xs">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium text-muted-foreground">Administrators</span>
                    <Shield className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
                  </div>
                  <p className="mt-2 text-2xl font-bold text-foreground">
                    {summary.administrators}
                  </p>
                </div>
                <div className="rounded-xl border border-border bg-card p-4 text-card-foreground shadow-2xs">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium text-muted-foreground">Active Members</span>
                    <UserCheck className="h-4 w-4 text-success" />
                  </div>
                  <p className="mt-2 text-2xl font-bold text-foreground">
                    {summary.active_members}
                  </p>
                </div>
                <div className="rounded-xl border border-border bg-card p-4 text-card-foreground shadow-2xs">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium text-muted-foreground">Suspended Members</span>
                    <ShieldOff className="h-4 w-4 text-warning" />
                  </div>
                  <p className="mt-2 text-2xl font-bold text-foreground">
                    {summary.suspended_members}
                  </p>
                </div>
              </div>

              {/* Search and Filters */}
              <div className="grid grid-cols-1 gap-3 rounded-xl border border-border bg-card p-4 text-card-foreground shadow-2xs sm:grid-cols-2 lg:grid-cols-4">
                <div className="relative">
                  <Search className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-muted-foreground" />
                  <input
                    type="search"
                    aria-label="Search members"
                    value={search}
                    onChange={(e) => {
                      setSearch(e.target.value);
                      setPage(1);
                    }}
                    placeholder="Search name or email..."
                    className="w-full rounded-lg border border-input bg-input-bg py-2 pr-3 pl-9 text-sm text-foreground placeholder:text-muted-foreground focus:border-ring focus:outline-2 focus:outline-ring"
                  />
                </div>

                <select
                  aria-label="Filter by role"
                  value={roleFilter}
                  onChange={(e) => {
                    setRoleFilter(e.target.value);
                    setPage(1);
                  }}
                  className="rounded-lg border border-input bg-input-bg px-3 py-2 text-sm text-foreground focus:border-ring focus:outline-2 focus:outline-ring"
                >
                  <option value="">All Roles</option>
                  {isOwner && <option value="OWNER">Owner</option>}
                  {isOwner && <option value="ADMIN">Admin</option>}
                  <option value="MEMBER">Member</option>
                </select>

                <select
                  aria-label="Filter by classification"
                  value={memberTypeFilter}
                  onChange={(e) => {
                    setMemberTypeFilter(e.target.value);
                    setPage(1);
                  }}
                  className="rounded-lg border border-input bg-input-bg px-3 py-2 text-sm text-foreground focus:border-ring focus:outline-2 focus:outline-ring"
                >
                  <option value="">All Classifications</option>
                  <option value="CONTENT_CREATOR">Content Creator</option>
                  <option value="MARKETING_TEAM">Marketing Team</option>
                  <option value="BUSINESS_USER">Business User</option>
                </select>

                <select
                  aria-label="Filter by status"
                  value={statusFilter}
                  onChange={(e) => {
                    setStatusFilter(e.target.value);
                    setPage(1);
                  }}
                  className="rounded-lg border border-input bg-input-bg px-3 py-2 text-sm text-foreground focus:border-ring focus:outline-2 focus:outline-ring"
                >
                  <option value="">All Statuses</option>
                  <option value="ACTIVE">Active</option>
                  <option value="SUSPENDED">Suspended</option>
                  <option value="REMOVED">Removed</option>
                </select>
              </div>

              {/* Member Table */}
              {isLoading ? (
                <div className="flex items-center gap-2 text-sm text-muted-foreground">
                  <Loader2 className="h-4 w-4 animate-spin text-brand" />
                  <span>Loading team members...</span>
                </div>
              ) : members.length === 0 ? (
                <div className="rounded-xl border border-border bg-card p-8 text-center text-sm text-muted-foreground">
                  No members match the current filters.
                </div>
              ) : (
                <div className="overflow-x-auto rounded-xl border border-border bg-card text-card-foreground shadow-xs">
                  <table className="w-full text-left text-sm">
                    <thead className="border-b border-border bg-muted/60 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                      <tr>
                        <th className="px-4 py-3">Member</th>
                        <th className="px-4 py-3">Role</th>
                        <th className="px-4 py-3">Classification</th>
                        <th className="px-4 py-3">Status</th>
                        <th className="px-4 py-3">Joined</th>
                        <th className="px-4 py-3 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border">
                      {members.map((member) => (
                          <tr key={member.id} className="hover:bg-muted/40">
                            <td className="px-4 py-3">
                              <div className="flex items-center gap-3">
                                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-muted text-xs font-semibold text-foreground">
                                  {getInitials(member.full_name)}
                                </div>
                                <div>
                                  <p className="font-medium text-foreground">{member.full_name}</p>
                                  <p className="text-xs text-muted-foreground">{member.email}</p>
                                </div>
                              </div>
                            </td>
                            <td className="px-4 py-3">
                              <span
                                className={`rounded px-2 py-0.5 text-xs font-semibold ${
                                  member.role === "OWNER"
                                    ? "bg-accent text-brand"
                                    : member.role === "ADMIN"
                                      ? "bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300"
                                      : "bg-secondary text-secondary-foreground"
                                }`}
                              >
                                {ROLE_LABELS[member.role] || member.role}
                              </span>
                            </td>
                            <td className="px-4 py-3">
                              {member.member_type ? (
                                <span className="rounded-full border border-border bg-muted/60 px-2.5 py-0.5 text-xs font-medium text-foreground">
                                  {MEMBER_CLASSIFICATION_LABELS[member.member_type]}
                                </span>
                              ) : (
                                <span className="text-xs text-muted-foreground">—</span>
                              )}
                            </td>
                            <td className="px-4 py-3">
                              <span
                                className={`rounded px-2 py-0.5 text-xs font-medium ${
                                  member.status === "ACTIVE"
                                    ? "bg-success-bg text-success-foreground"
                                    : member.status === "SUSPENDED"
                                      ? "bg-warning-bg text-warning-foreground"
                                      : "bg-muted text-muted-foreground"
                                }`}
                              >
                                {member.status}
                              </span>
                            </td>
                            <td className="px-4 py-3 text-xs text-muted-foreground">
                              {member.joined_at
                                ? new Date(member.joined_at).toLocaleDateString()
                                : "—"}
                            </td>
                            <td className="px-4 py-3 text-right">
                              <button
                                type="button"
                                onClick={() => setDetailMember(member)}
                                className="inline-flex items-center gap-1 rounded-md border border-border bg-card px-2.5 py-1 text-xs font-medium text-foreground hover:bg-muted"
                              >
                                <Eye className="h-3.5 w-3.5" />
                                <span>View</span>
                              </button>
                            </td>
                          </tr>
                      ))}
                    </tbody>
                  </table>

                  {/* Pagination */}
                  <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border bg-muted/50 px-4 py-3 text-xs text-muted-foreground">
                    <span>
                      Showing {members.length} of {totalCount} members (Page {page} of {totalPages})
                    </span>
                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        disabled={page <= 1}
                        onClick={() => setPage((p) => Math.max(1, p - 1))}
                        className="inline-flex items-center gap-1 rounded border border-border bg-card px-2.5 py-1 font-medium text-foreground hover:bg-muted disabled:opacity-50"
                      >
                        <ChevronLeft className="h-3.5 w-3.5" />
                        <span>Prev</span>
                      </button>
                      <button
                        type="button"
                        disabled={page >= totalPages}
                        onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                        className="inline-flex items-center gap-1 rounded border border-border bg-card px-2.5 py-1 font-medium text-foreground hover:bg-muted disabled:opacity-50"
                      >
                        <span>Next</span>
                        <ChevronRight className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* Create User Drawer */}
            <CreateMemberDrawer
              organizationId={organizationId}
              open={createDrawerOpen}
              onOpenChange={setCreateDrawerOpen}
            />

            {/* Permission Management Drawer */}
            <PermissionDrawer
              organizationId={organizationId}
              membershipId={permDrawerMemberId}
              open={Boolean(permDrawerMemberId)}
              onOpenChange={(open) => {
                if (!open) setPermDrawerMemberId(null);
              }}
            />

            {/* View Details Sheet */}
            <Sheet
              open={Boolean(detailMember)}
              onOpenChange={(open) => {
                if (!open) setDetailMember(null);
              }}
            >
              <SheetContent onClose={() => setDetailMember(null)}>
                <SheetHeader>
                  <SheetTitle>Member Details</SheetTitle>
                  <SheetDescription>Organization membership profile and status.</SheetDescription>
                </SheetHeader>
                {detailMember && (
                  <div className="space-y-4 px-6 py-5 text-sm">
                    <div className="flex items-center gap-3">
                      <div className="flex h-12 w-12 items-center justify-center rounded-full bg-primary text-sm font-semibold text-primary-foreground">
                        {getInitials(detailMember.full_name)}
                      </div>
                      <div>
                        <p className="font-semibold text-foreground">{detailMember.full_name}</p>
                        <p className="text-xs text-muted-foreground">{detailMember.email}</p>
                      </div>
                    </div>
                    <dl className="grid grid-cols-2 gap-3 rounded-xl border border-border bg-muted/50 p-4 text-xs">
                      <div>
                        <dt className="text-muted-foreground">Authorization Role</dt>
                        <dd className="mt-1 font-semibold text-foreground">
                          {ROLE_LABELS[detailMember.role] || detailMember.role}
                        </dd>
                      </div>
                      <div>
                        <dt className="text-muted-foreground">Classification</dt>
                        <dd className="mt-1 font-semibold text-foreground">
                          {detailMember.member_type
                            ? MEMBER_CLASSIFICATION_LABELS[detailMember.member_type]
                            : "None"}
                        </dd>
                      </div>
                      <div>
                        <dt className="text-muted-foreground">Status</dt>
                        <dd className="mt-1 font-semibold text-foreground">{detailMember.status}</dd>
                      </div>
                      <div>
                        <dt className="text-muted-foreground">Effective Permissions</dt>
                        <dd className="mt-1 font-semibold text-foreground">
                          {detailMember.permission_count ?? 0}
                        </dd>
                      </div>
                    </dl>

                    {(() => {
                      const isSelf = detailMember.user_id === user?.id;
                      const isOwnerTarget = detailMember.role === "OWNER";
                      const withinHierarchy =
                        !isSelf &&
                        !isOwnerTarget &&
                        (isOwner || detailMember.role === "MEMBER");
                      const canEditPerms =
                        withinHierarchy &&
                        detailMember.status !== "REMOVED" &&
                        (isOwner || canManagePerms);
                      const canToggleStatus =
                        withinHierarchy && detailMember.status !== "REMOVED" && canSuspend;
                      const canDeleteMember =
                        withinHierarchy && detailMember.status !== "REMOVED" && canRemove;
                      const canAssignSocial =
                        canAssignSocialAccounts &&
                        detailMember.role !== "OWNER" &&
                        (isOwner || detailMember.role === "MEMBER") &&
                        detailMember.status === "ACTIVE";

                      if (
                        !(canEditPerms || isOwnerTarget) &&
                        !canAssignSocial &&
                        !canToggleStatus &&
                        !canDeleteMember
                      ) {
                        return null;
                      }

                      return (
                        <div className="space-y-2.5 border-t border-border pt-4">
                          <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                            Member Actions
                          </p>
                          <div className="flex flex-wrap gap-2">
                            {(canEditPerms || isOwnerTarget) && (
                              <button
                                type="button"
                                onClick={() => {
                                  const id = detailMember.id;
                                  setDetailMember(null);
                                  setPermDrawerMemberId(id);
                                }}
                                className="inline-flex items-center gap-1.5 rounded-lg border border-brand/30 bg-accent px-3 py-2 text-xs font-medium text-brand hover:bg-accent/80"
                              >
                                <KeyRound className="h-3.5 w-3.5" />
                                <span>Permissions</span>
                              </button>
                            )}

                            {canAssignSocial && (
                              <button
                                type="button"
                                onClick={() => {
                                  const id = detailMember.id;
                                  setDetailMember(null);
                                  setAssignSocialMemberId(id);
                                }}
                                className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-card px-3 py-2 text-xs font-medium text-foreground hover:bg-muted"
                              >
                                <Share2 className="h-3.5 w-3.5" />
                                <span>Assign Social Accounts</span>
                              </button>
                            )}

                            {canToggleStatus &&
                              (detailMember.status === "ACTIVE" ? (
                                <button
                                  type="button"
                                  onClick={() => {
                                    const target = detailMember;
                                    setDetailMember(null);
                                    setConfirmAction({ type: "SUSPEND", member: target });
                                  }}
                                  className="inline-flex items-center gap-1.5 rounded-lg border border-warning/30 bg-warning-bg px-3 py-2 text-xs font-medium text-warning-foreground hover:opacity-90"
                                >
                                  <ShieldOff className="h-3.5 w-3.5" />
                                  <span>Suspend</span>
                                </button>
                              ) : (
                                <button
                                  type="button"
                                  onClick={() => {
                                    const target = detailMember;
                                    setDetailMember(null);
                                    setConfirmAction({ type: "REACTIVATE", member: target });
                                  }}
                                  className="inline-flex items-center gap-1.5 rounded-lg border border-success/30 bg-success-bg px-3 py-2 text-xs font-medium text-success-foreground hover:opacity-90"
                                >
                                  <UserCheck className="h-3.5 w-3.5" />
                                  <span>Reactivate</span>
                                </button>
                              ))}

                            {canDeleteMember && (
                              <button
                                type="button"
                                onClick={() => {
                                  const target = detailMember;
                                  setDetailMember(null);
                                  setConfirmAction({ type: "REMOVE", member: target });
                                }}
                                className="inline-flex items-center gap-1.5 rounded-lg border border-destructive/30 bg-destructive-bg px-3 py-2 text-xs font-medium text-destructive-foreground hover:opacity-90"
                              >
                                <Trash2 className="h-3.5 w-3.5" />
                                <span>Remove</span>
                              </button>
                            )}
                          </div>
                        </div>
                      );
                    })()}
                  </div>
                )}
              </SheetContent>
            </Sheet>

            {/* Sensitive Action Confirmation */}
            <ConfirmDialog
              open={Boolean(confirmAction)}
              variant={confirmAction?.type === "REMOVE" ? "danger" : "warning"}
              title={
                confirmAction?.type === "SUSPEND"
                  ? "Suspend Member"
                  : confirmAction?.type === "REACTIVATE"
                    ? "Reactivate Member"
                    : "Remove Member"
              }
              description={
                confirmAction?.type === "SUSPEND"
                  ? `Suspend ${confirmAction?.member?.full_name}? They will immediately lose access to this workspace.`
                  : confirmAction?.type === "REACTIVATE"
                    ? `Reactivate ${confirmAction?.member?.full_name}'s membership in this workspace?`
                    : `Remove ${confirmAction?.member?.full_name} from this organization? Their global account will remain intact.`
              }
              confirmLabel={
                confirmAction?.type === "SUSPEND"
                  ? "Suspend"
                  : confirmAction?.type === "REACTIVATE"
                    ? "Reactivate"
                    : "Remove"
              }
              isPending={updateStatusMutation.isPending || removeMutation.isPending}
              onConfirm={handleConfirmAction}
              onCancel={() => setConfirmAction(null)}
            />

            <AssignMemberAccountsDrawer
              open={Boolean(assignSocialMemberId)}
              onOpenChange={(open) => !open && setAssignSocialMemberId(null)}
              organizationId={organizationId}
              membershipId={assignSocialMemberId}
            />
          </PermissionGuard>
        );
      }}
    </WorkspaceShell>
  );
}
