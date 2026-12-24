import {
  Activity,
  AlertTriangle,
  Building2,
  CheckCircle2,
  KeyRound,
  ShieldOff,
  UserPlus,
} from "lucide-react";
import { Link } from "react-router-dom";
import EmptyState from "@/components/dashboard/EmptyState";
import { PanelSkeleton } from "@/components/dashboard/LoadingSkeleton";
import { useMyAuditLogs, useOrganizationAuditLogs } from "@/hooks/useAuditLogs";
import { useHasPermission } from "@/hooks/usePermissions";

const ACTION_CONFIG = {
  ORGANIZATION_CREATED: { label: "Organization created", icon: Building2, tone: "text-brand" },
  ORGANIZATION_UPDATED: { label: "Organization updated", icon: Building2, tone: "text-brand" },
  ADMIN_CREATED: { label: "Admin provisioned", icon: UserPlus, tone: "text-success" },
  MEMBER_CREATED: { label: "Member provisioned", icon: UserPlus, tone: "text-success" },
  MEMBER_SUSPENDED: { label: "Member suspended", icon: ShieldOff, tone: "text-warning" },
  MEMBER_REACTIVATED: { label: "Member reactivated", icon: CheckCircle2, tone: "text-success" },
  MEMBER_REMOVED: { label: "Member removed", icon: ShieldOff, tone: "text-destructive" },
  PERMISSIONS_ASSIGNED: { label: "Permissions assigned", icon: KeyRound, tone: "text-brand" },
  PERMISSIONS_UPDATED: { label: "Permissions updated", icon: KeyRound, tone: "text-brand" },
  PERMISSIONS_REVOKED: { label: "Permissions revoked", icon: KeyRound, tone: "text-warning" },
  PERMISSION_DENIED: { label: "Permission denied", icon: AlertTriangle, tone: "text-destructive" },
};

export default function RecentActivityPanel({ organizationId }) {
  const { allowed: canViewOrgLogs } = useHasPermission(organizationId, "audit.members.view");
  const { allowed: canViewSelfLogs } = useHasPermission(organizationId, "audit.self.view");

  const { data: orgLogs, isLoading: orgLoading } = useOrganizationAuditLogs(
    organizationId,
    { page: 1, page_size: 6 },
    Boolean(organizationId && canViewOrgLogs)
  );
  const { data: selfLogs, isLoading: selfLoading } = useMyAuditLogs(
    organizationId,
    { page: 1, page_size: 6 },
    Boolean(organizationId && !canViewOrgLogs && canViewSelfLogs)
  );

  const isLoading = canViewOrgLogs ? orgLoading : selfLoading;
  const items = (canViewOrgLogs ? orgLogs?.items : selfLogs?.items) || [];

  if (isLoading) {
    return (
      <div className="lg:col-span-4">
        <PanelSkeleton rows={4} />
      </div>
    );
  }

  return (
    <article className="flex flex-col gap-4 rounded-lg border border-border bg-card p-5 text-card-foreground shadow-2xs lg:col-span-4">
      <header className="flex items-center justify-between gap-2">
        <div>
          <h2 className="text-[15px] font-semibold text-card-foreground">
            Recent Activity
          </h2>
          <p className="text-xs text-muted-foreground">
            Chronological workspace events
          </p>
        </div>
        {canViewOrgLogs && (
          <Link
            to={`/workspace/${organizationId}/audit-logs`}
            className="text-xs font-medium text-brand hover:underline"
          >
            View all
          </Link>
        )}
      </header>

      {items.length > 0 ? (
        <ul className="divide-y divide-border">
          {items.map((item) => {
            const cfg = ACTION_CONFIG[item.action] || {
              label: item.action.replaceAll("_", " ").toLowerCase(),
              icon: Activity,
              tone: "text-muted-foreground",
            };
            const Icon = cfg.icon;
            return (
              <li key={item.id} className="flex items-start gap-3 py-2.5">
                <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-muted">
                  <Icon className={`h-3.5 w-3.5 ${cfg.tone}`} />
                </div>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-xs font-medium capitalize text-card-foreground">
                    {cfg.label}
                  </p>
                  <p className="truncate text-[11px] text-muted-foreground">
                    {item.actor_name || "System"} ·{" "}
                    {new Date(item.created_at).toLocaleDateString()}
                  </p>
                </div>
              </li>
            );
          })}
        </ul>
      ) : (
        <EmptyState
          icon={Activity}
          title="No recent activity"
          description="Workspace provisioning, permission updates, and publishing events will appear here."
          minHeightClass="min-h-[180px]"
        />
      )}
    </article>
  );
}
