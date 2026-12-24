import { Building2, Loader2, Plus } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import OrganizationLogoAvatar from "@/components/common/OrganizationLogoAvatar";
import WorkspaceShell from "@/components/workspace/WorkspaceShell";
import { ORGANIZATION_TYPE_LABELS, ROLE_LABELS } from "@/constants/organization";
import { useOrganizations } from "@/hooks/useOrganizations";
import { useWorkspaceStore } from "@/stores/workspaceStore";

export default function WorkspacesPage() {
  const navigate = useNavigate();
  const { data: organizations = [], isLoading } = useOrganizations();
  const setSelectedOrganizationId = useWorkspaceStore((state) => state.setSelectedOrganizationId);

  const handleOpen = (orgId) => {
    setSelectedOrganizationId(orgId);
    navigate(`/workspace/${orgId}`);
  };

  const canCreateWorkspace =
    !isLoading &&
    (organizations.length === 0 || organizations.some((org) => org.current_role === "OWNER"));

  return (
    <WorkspaceShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="font-heading text-2xl font-semibold tracking-tight text-foreground">
              Workspaces
            </h1>
            <p className="mt-1 text-sm text-muted-foreground">
              {canCreateWorkspace
                ? "Select an organization workspace or create a new one."
                : "Select an organization workspace to continue."}
            </p>
          </div>
          {canCreateWorkspace && (
            <Link
              to="/workspaces/new"
              className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-primary-foreground shadow-xs transition-colors hover:bg-primary-hover"
            >
              <Plus className="h-4 w-4" />
              <span>Create Workspace</span>
            </Link>
          )}
        </div>

        {isLoading ? (
          <div className="flex items-center gap-2.5 text-sm text-muted-foreground">
            <Loader2 className="h-4 w-4 animate-spin text-brand" />
            <span>Loading workspaces...</span>
          </div>
        ) : organizations.length === 0 ? (
          <div className="rounded-xl border border-border bg-card p-8 text-center text-card-foreground shadow-xs">
            <Building2 className="mx-auto h-10 w-10 text-muted-foreground" />
            <h2 className="font-heading mt-3 text-lg font-semibold text-card-foreground">
              No active workspaces
            </h2>
            <p className="mt-1 text-sm text-muted-foreground">
              Create a new organization as an Owner or ask an organization administrator to add you.
            </p>
            <Link
              to="/workspaces/new"
              className="mt-4 inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary-hover"
            >
              <Plus className="h-4 w-4" />
              <span>Create Organization</span>
            </Link>
          </div>
        ) : (
          <div className="divide-y divide-border overflow-hidden rounded-xl border border-border bg-card text-card-foreground shadow-xs">
            {organizations.map((org) => (
              <div
                key={org.id}
                className="flex flex-col justify-between gap-4 p-4 transition-colors hover:bg-muted/50 sm:flex-row sm:items-center sm:px-5"
              >
                <div className="flex min-w-0 items-center gap-3.5">
                  <OrganizationLogoAvatar organization={org} className="h-10 w-10 rounded-lg" />
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <h2 className="truncate text-base font-semibold text-card-foreground">
                        {org.name}
                      </h2>
                      <span className="shrink-0 rounded bg-accent px-2 py-0.5 text-xs font-semibold text-accent-foreground">
                        {ROLE_LABELS[org.current_role] || org.current_role}
                      </span>
                      {org.status === "ARCHIVED" && (
                        <span className="shrink-0 rounded bg-warning-bg px-2 py-0.5 text-xs font-semibold text-warning-foreground">
                          Archived
                        </span>
                      )}
                    </div>
                    <p className="mt-0.5 truncate text-xs text-muted-foreground">
                      {ORGANIZATION_TYPE_LABELS[org.organization_type] || org.organization_type}
                      {org.industry ? ` · ${org.industry}` : ""} · {org.timezone}
                    </p>
                  </div>
                </div>

                <button
                  type="button"
                  onClick={() => handleOpen(org.id)}
                  className="shrink-0 rounded-lg border border-border bg-card px-4 py-2 text-sm font-medium text-foreground transition-colors hover:bg-muted"
                >
                  Open Workspace
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </WorkspaceShell>
  );
}
