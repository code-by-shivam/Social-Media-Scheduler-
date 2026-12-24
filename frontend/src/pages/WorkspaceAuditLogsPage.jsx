import { useState } from "react";
import {
  ChevronLeft,
  ChevronRight,
  Download,
  Eye,
  FileText,
  Loader2,
  Search,
} from "lucide-react";
import { useParams } from "react-router-dom";
import { toast } from "sonner";
import PermissionGuard from "@/components/permissions/PermissionGuard";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import WorkspaceShell from "@/components/workspace/WorkspaceShell";
import { ROLE_LABELS } from "@/constants/organization";
import { useMyAuditLogs, useOrganizationAuditLogs } from "@/hooks/useAuditLogs";
import { useOrganization, useOrganizationMembers } from "@/hooks/useOrganizations";
import { useHasPermission } from "@/hooks/usePermissions";
import { getApiErrorMessage } from "@/services/api";
import { auditService } from "@/services/auditService";

const ACTION_LABELS = {
  ORGANIZATION_CREATED: "Organization Created",
  ORGANIZATION_UPDATED: "Organization Updated",
  ORGANIZATION_ARCHIVED: "Organization Archived",
  ADMIN_CREATED: "Admin Created",
  MEMBER_CREATED: "Member Created",
  MEMBER_JOINED: "Member Joined",
  MEMBER_UPDATED: "Member Updated",
  MEMBER_SUSPENDED: "Member Suspended",
  MEMBER_REACTIVATED: "Member Reactivated",
  MEMBER_REMOVED: "Member Removed",
  PERMISSIONS_ASSIGNED: "Permissions Assigned",
  PERMISSIONS_UPDATED: "Permissions Updated",
  PERMISSIONS_REVOKED: "Permissions Revoked",
  PERMISSION_DENIED: "Permission Denied",
  UNAUTHORIZED_ACCESS_ATTEMPT: "Unauthorized Access Attempt",
};

function formatActionLabel(action) {
  return ACTION_LABELS[action] || action.replaceAll("_", " ");
}

function OutcomeBadge({ outcome }) {
  const styles =
    outcome === "success"
      ? "bg-emerald-50 text-emerald-700"
      : outcome === "denied" || outcome === "blocked"
        ? "bg-red-50 text-red-700"
        : "bg-amber-50 text-amber-700";
  return (
    <span className={`rounded px-2 py-0.5 text-xs font-medium capitalize ${styles}`}>
      {outcome}
    </span>
  );
}

export default function WorkspaceAuditLogsPage() {
  const { organizationId } = useParams();
  const { data: organization } = useOrganization(organizationId);
  const { allowed: canViewOrgLogs } = useHasPermission(organizationId, "audit.members.view");
  const { allowed: canExportLogs } = useHasPermission(organizationId, "audit.members.export");
  const { allowed: canViewSelfLogs } = useHasPermission(organizationId, "audit.self.view");
  const { allowed: canViewMembers } = useHasPermission(organizationId, "members.view");

  const [search, setSearch] = useState("");
  const [actorFilter, setActorFilter] = useState("");
  const [actionFilter, setActionFilter] = useState("");
  const [resourceFilter, setResourceFilter] = useState("");
  const [outcomeFilter, setOutcomeFilter] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [page, setPage] = useState(1);
  const [selectedLog, setSelectedLog] = useState(null);
  const [isExporting, setIsExporting] = useState(false);

  const queryParams = {
    search: search.trim() || undefined,
    actor_user_id: canViewOrgLogs ? actorFilter || undefined : undefined,
    action: actionFilter || undefined,
    resource_type: resourceFilter || undefined,
    outcome: outcomeFilter || undefined,
    date_from: dateFrom ? new Date(dateFrom).toISOString() : undefined,
    date_to: dateTo ? new Date(`${dateTo}T23:59:59`).toISOString() : undefined,
    page,
    page_size: 15,
  };

  const { data: orgLogsData, isLoading: orgLogsLoading } = useOrganizationAuditLogs(
    organizationId,
    queryParams,
    Boolean(organization && canViewOrgLogs)
  );
  const { data: selfLogsData, isLoading: selfLogsLoading } = useMyAuditLogs(
    organizationId,
    queryParams,
    Boolean(organization && !canViewOrgLogs && canViewSelfLogs)
  );
  const { data: members = [] } = useOrganizationMembers(
    organizationId,
    Boolean(organization && canViewOrgLogs && canViewMembers)
  );

  const activeData = canViewOrgLogs ? orgLogsData : selfLogsData;
  const isLoading = canViewOrgLogs ? orgLogsLoading : selfLogsLoading;
  const items = activeData?.items || [];
  const totalPages = activeData?.total_pages || 1;
  const totalCount = activeData?.total || 0;

  const handleExportCsv = async () => {
    setIsExporting(true);
    try {
      const blob = await auditService.exportAuditLogsCsv(organizationId, queryParams);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `audit-logs-${organizationId}.csv`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      toast.success("Audit logs exported.");
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Unable to export audit logs."));
    } finally {
      setIsExporting(false);
    }
  };

  const handleViewDetails = async (log) => {
    setSelectedLog(log);
    if (canViewOrgLogs) {
      try {
        const fresh = await auditService.getAuditLogDetail(organizationId, log.id);
        setSelectedLog(fresh);
      } catch {
        // Keep row data if detail fetch is restricted
      }
    }
  };

  const renderPermissionDiff = (log) => {
    const oldPerms = Array.isArray(log?.old_values?.permissions)
      ? log.old_values.permissions
      : [];
    const newPerms = Array.isArray(log?.new_values?.permissions)
      ? log.new_values.permissions
      : [];
    const oldSet = new Set(oldPerms);
    const newSet = new Set(newPerms);
    const added = newPerms.filter((p) => !oldSet.has(p));
    const removed = oldPerms.filter((p) => !newSet.has(p));

    if (added.length === 0 && removed.length === 0) return null;

    return (
      <div className="space-y-3 rounded-xl border border-border bg-muted/50 p-4">
        <p className="text-xs font-semibold uppercase tracking-wider text-foreground">
          Permission Changes
        </p>
        {added.length > 0 && (
          <div>
            <p className="text-xs font-medium text-success-foreground">Added ({added.length})</p>
            <div className="mt-1.5 flex flex-wrap gap-1.5">
              {added.map((k) => (
                <span
                  key={k}
                  className="rounded bg-success-bg px-2 py-0.5 font-mono text-[11px] text-success-foreground"
                >
                  + {k}
                </span>
              ))}
            </div>
          </div>
        )}
        {removed.length > 0 && (
          <div>
            <p className="text-xs font-medium text-destructive-foreground">Removed ({removed.length})</p>
            <div className="mt-1.5 flex flex-wrap gap-1.5">
              {removed.map((k) => (
                <span
                  key={k}
                  className="rounded bg-destructive-bg px-2 py-0.5 font-mono text-[11px] text-destructive-foreground"
                >
                  - {k}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>
    );
  };

  return (
    <WorkspaceShell organizationId={organizationId}>
      {({ organization: org }) => {
        if (!org) return null;

        return (
          <PermissionGuard
            organizationId={organizationId}
            permissions={["audit.members.view", "audit.self.view"]}
            requireAll={false}
            showForbiddenBanner
          >
            <div className="space-y-6">
              {/* Header */}
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <h1 className="font-heading text-xl font-semibold text-foreground">
                    {canViewOrgLogs ? "Audit Logs" : "Activity History"}
                  </h1>
                  <p className="mt-1 text-sm text-muted-foreground">
                    {canViewOrgLogs
                      ? "Immutable, organization-scoped security and administrative activity trail."
                      : "Your permitted activity history within this workspace."}
                  </p>
                </div>
                {canExportLogs && (
                  <button
                    type="button"
                    onClick={handleExportCsv}
                    disabled={isExporting}
                    className="inline-flex items-center gap-2 rounded-lg border border-border bg-card px-3.5 py-2 text-xs font-medium text-foreground shadow-xs hover:bg-muted disabled:opacity-60"
                  >
                    {isExporting ? (
                      <Loader2 className="h-4 w-4 animate-spin" />
                    ) : (
                      <Download className="h-4 w-4" />
                    )}
                    <span>Export CSV</span>
                  </button>
                )}
              </div>

              {/* Filters */}
              <div className="grid grid-cols-1 gap-3 rounded-xl border border-border bg-card p-4 text-card-foreground shadow-2xs sm:grid-cols-2 lg:grid-cols-6">
                <div className="relative lg:col-span-2">
                  <Search className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-muted-foreground" />
                  <input
                    type="search"
                    aria-label="Search audit logs"
                    value={search}
                    onChange={(e) => {
                      setSearch(e.target.value);
                      setPage(1);
                    }}
                    placeholder="Search action, actor, resource..."
                    className="w-full rounded-lg border border-input bg-input-bg py-2 pr-3 pl-9 text-sm text-foreground placeholder:text-muted-foreground focus:border-ring focus:outline-2 focus:outline-ring"
                  />
                </div>

                {canViewOrgLogs && (
                  <select
                    aria-label="Filter by actor"
                    value={actorFilter}
                    onChange={(e) => {
                      setActorFilter(e.target.value);
                      setPage(1);
                    }}
                    className="rounded-lg border border-input bg-input-bg px-3 py-2 text-sm text-foreground focus:border-ring focus:outline-2 focus:outline-ring"
                  >
                    <option value="">All Actors</option>
                    {members.map((m) => (
                      <option key={m.user_id} value={m.user_id}>
                        {m.full_name}
                      </option>
                    ))}
                  </select>
                )}

                <select
                  aria-label="Filter by action"
                  value={actionFilter}
                  onChange={(e) => {
                    setActionFilter(e.target.value);
                    setPage(1);
                  }}
                  className="rounded-lg border border-input bg-input-bg px-3 py-2 text-sm text-foreground focus:border-ring focus:outline-2 focus:outline-ring"
                >
                  <option value="">All Actions</option>
                  {Object.entries(ACTION_LABELS).map(([key, label]) => (
                    <option key={key} value={key}>
                      {label}
                    </option>
                  ))}
                </select>

                <select
                  aria-label="Filter by resource type"
                  value={resourceFilter}
                  onChange={(e) => {
                    setResourceFilter(e.target.value);
                    setPage(1);
                  }}
                  className="rounded-lg border border-input bg-input-bg px-3 py-2 text-sm text-foreground focus:border-ring focus:outline-2 focus:outline-ring"
                >
                  <option value="">All Resources</option>
                  <option value="organization">Organization</option>
                  <option value="membership">Membership</option>
                  <option value="membership_permissions">Permissions</option>
                  <option value="invitation">Invitation</option>
                  <option value="endpoint">Endpoint</option>
                </select>

                <select
                  aria-label="Filter by outcome"
                  value={outcomeFilter}
                  onChange={(e) => {
                    setOutcomeFilter(e.target.value);
                    setPage(1);
                  }}
                  className="rounded-lg border border-input bg-input-bg px-3 py-2 text-sm text-foreground focus:border-ring focus:outline-2 focus:outline-ring"
                >
                  <option value="">All Outcomes</option>
                  <option value="success">Success</option>
                  <option value="denied">Denied</option>
                  <option value="failure">Failure</option>
                  <option value="blocked">Blocked</option>
                </select>

                <div className="flex items-center gap-2 lg:col-span-2">
                  <input
                    type="date"
                    aria-label="From date"
                    value={dateFrom}
                    onChange={(e) => {
                      setDateFrom(e.target.value);
                      setPage(1);
                    }}
                    className="w-full rounded-lg border border-input bg-input-bg px-2.5 py-1.5 text-xs text-foreground"
                  />
                  <span className="text-xs text-muted-foreground">to</span>
                  <input
                    type="date"
                    aria-label="To date"
                    value={dateTo}
                    onChange={(e) => {
                      setDateTo(e.target.value);
                      setPage(1);
                    }}
                    className="w-full rounded-lg border border-input bg-input-bg px-2.5 py-1.5 text-xs text-foreground"
                  />
                </div>
              </div>

              {/* Table */}
              {isLoading ? (
                <div className="flex items-center gap-2 text-sm text-muted-foreground">
                  <Loader2 className="h-4 w-4 animate-spin text-brand" />
                  <span>Loading audit logs...</span>
                </div>
              ) : items.length === 0 ? (
                <div className="rounded-xl border border-border bg-card p-8 text-center text-sm text-muted-foreground">
                  <FileText className="mx-auto mb-2 h-6 w-6 text-muted-foreground" />
                  No audit events match the selected filters.
                </div>
              ) : (
                <div className="overflow-x-auto rounded-xl border border-border bg-card text-card-foreground shadow-xs">
                  <table className="w-full text-left text-sm">
                    <thead className="border-b border-border bg-muted/60 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                      <tr>
                        <th className="px-4 py-3">Timestamp</th>
                        <th className="px-4 py-3">Actor</th>
                        <th className="px-4 py-3">Role</th>
                        <th className="px-4 py-3">Action</th>
                        <th className="px-4 py-3">Target Resource</th>
                        <th className="px-4 py-3">Outcome</th>
                        <th className="px-4 py-3 text-right">Details</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border">
                      {items.map((log) => (
                        <tr key={log.id} className="hover:bg-muted/40">
                          <td className="px-4 py-3 text-xs whitespace-nowrap text-muted-foreground">
                            {new Date(log.created_at).toLocaleString()}
                          </td>
                          <td className="px-4 py-3">
                            <p className="text-xs font-medium text-foreground">
                              {log.actor_name || "System"}
                            </p>
                            {log.actor_email && (
                              <p className="text-[11px] text-muted-foreground">{log.actor_email}</p>
                            )}
                          </td>
                          <td className="px-4 py-3">
                            {log.actor_role_at_event ? (
                              <span className="rounded bg-secondary px-2 py-0.5 text-[11px] font-semibold text-secondary-foreground">
                                {ROLE_LABELS[log.actor_role_at_event] || log.actor_role_at_event}
                              </span>
                            ) : (
                              <span className="text-xs text-muted-foreground">—</span>
                            )}
                          </td>
                          <td className="px-4 py-3 text-xs font-medium text-foreground">
                            {formatActionLabel(log.action)}
                          </td>
                          <td className="px-4 py-3 text-xs text-muted-foreground">
                            <span className="font-mono">{log.resource_type}</span>
                          </td>
                          <td className="px-4 py-3">
                            <OutcomeBadge outcome={log.outcome} />
                          </td>
                          <td className="px-4 py-3 text-right">
                            <button
                              type="button"
                              onClick={() => handleViewDetails(log)}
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
                      Showing {items.length} of {totalCount} events (Page {page} of {totalPages})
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

            {/* Audit Detail Sheet */}
            <Sheet
              open={Boolean(selectedLog)}
              onOpenChange={(open) => {
                if (!open) setSelectedLog(null);
              }}
            >
              <SheetContent onClose={() => setSelectedLog(null)}>
                <SheetHeader>
                  <SheetTitle>Audit Event Details</SheetTitle>
                  <SheetDescription>
                    {selectedLog ? formatActionLabel(selectedLog.action) : ""}
                  </SheetDescription>
                </SheetHeader>
                {selectedLog && (
                  <div className="flex-1 space-y-5 overflow-y-auto px-6 py-5 text-xs">
                    <dl className="grid grid-cols-2 gap-3 rounded-xl border border-border bg-muted/50 p-4">
                      <div>
                        <dt className="text-muted-foreground">Event Action</dt>
                        <dd className="mt-1 font-semibold text-foreground">
                          {formatActionLabel(selectedLog.action)}
                        </dd>
                      </div>
                      <div>
                        <dt className="text-muted-foreground">Outcome</dt>
                        <dd className="mt-1">
                          <OutcomeBadge outcome={selectedLog.outcome} />
                        </dd>
                      </div>
                      <div>
                        <dt className="text-muted-foreground">Actor</dt>
                        <dd className="mt-1 font-medium text-foreground">
                          {selectedLog.actor_name || "System"}
                          {selectedLog.actor_email ? ` (${selectedLog.actor_email})` : ""}
                        </dd>
                      </div>
                      <div>
                        <dt className="text-muted-foreground">Role at Event</dt>
                        <dd className="mt-1 font-medium text-foreground">
                          {selectedLog.actor_role_at_event || "—"}
                        </dd>
                      </div>
                      <div>
                        <dt className="text-muted-foreground">Affected Resource</dt>
                        <dd className="mt-1 font-mono text-foreground">
                          {selectedLog.resource_type}
                          {selectedLog.resource_id ? `:${selectedLog.resource_id}` : ""}
                        </dd>
                      </div>
                      <div>
                        <dt className="text-muted-foreground">Timestamp</dt>
                        <dd className="mt-1 text-foreground">
                          {new Date(selectedLog.created_at).toLocaleString()}
                        </dd>
                      </div>
                      {selectedLog.request_id && (
                        <div className="col-span-2">
                          <dt className="text-muted-foreground">Request ID</dt>
                          <dd className="mt-1 font-mono text-foreground">{selectedLog.request_id}</dd>
                        </div>
                      )}
                    </dl>

                    {renderPermissionDiff(selectedLog)}

                    {selectedLog.old_values && Object.keys(selectedLog.old_values).length > 0 && (
                      <div>
                        <p className="mb-1.5 font-semibold text-foreground">Previous Values</p>
                        <pre className="overflow-x-auto rounded-lg border border-border bg-muted/50 p-3 font-mono text-[11px] text-foreground">
                          {JSON.stringify(selectedLog.old_values, null, 2)}
                        </pre>
                      </div>
                    )}

                    {selectedLog.new_values && Object.keys(selectedLog.new_values).length > 0 && (
                      <div>
                        <p className="mb-1.5 font-semibold text-foreground">New Values</p>
                        <pre className="overflow-x-auto rounded-lg border border-border bg-muted/50 p-3 font-mono text-[11px] text-foreground">
                          {JSON.stringify(selectedLog.new_values, null, 2)}
                        </pre>
                      </div>
                    )}

                    {selectedLog.metadata && Object.keys(selectedLog.metadata).length > 0 && (
                      <div>
                        <p className="mb-1.5 font-semibold text-foreground">Metadata</p>
                        <pre className="overflow-x-auto rounded-lg border border-border bg-muted/50 p-3 font-mono text-[11px] text-foreground">
                          {JSON.stringify(selectedLog.metadata, null, 2)}
                        </pre>
                      </div>
                    )}
                  </div>
                )}
              </SheetContent>
            </Sheet>
          </PermissionGuard>
        );
      }}
    </WorkspaceShell>
  );
}
