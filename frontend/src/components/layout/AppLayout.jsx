import { useEffect } from "react";
import { Loader2 } from "lucide-react";
import { Link } from "react-router-dom";
import AppHeader from "@/components/layout/AppHeader";
import AppSidebar from "@/components/layout/AppSidebar";
import { useCurrentUser } from "@/hooks/useAuth";
import { useNotificationRealtime } from "@/hooks/useNotifications";
import { useOrganization, useOrganizations } from "@/hooks/useOrganizations";
import { useMyEffectivePermissions } from "@/hooks/usePermissions";
import { getApiErrorMessage } from "@/services/api";
import { useWorkspaceStore } from "@/stores/workspaceStore";

export default function AppLayout({ organizationId = null, children }) {
  const { data: user } = useCurrentUser();
  const { isLoading: orgsLoading } = useOrganizations();
  const {
    data: currentOrg,
    isLoading: orgLoading,
    isError: orgError,
    error: orgErrorObj,
  } = useOrganization(organizationId);
  const { data: myPermissions } = useMyEffectivePermissions(organizationId);
  const setSelectedOrganizationId = useWorkspaceStore((state) => state.setSelectedOrganizationId);
  useNotificationRealtime(organizationId);

  useEffect(() => {
    if (organizationId) {
      setSelectedOrganizationId(organizationId);
    }
  }, [organizationId, setSelectedOrganizationId]);

  return (
    <div className="flex min-h-screen w-full overflow-x-clip bg-background text-foreground">
      <AppSidebar organizationId={organizationId} currentOrg={currentOrg} />

      <div className="flex min-w-0 flex-1 flex-col">
        <AppHeader organizationId={organizationId} currentOrg={currentOrg} />

        <main className="mx-auto flex w-full max-w-[1440px] flex-1 flex-col px-4 py-6 sm:px-6">
          {organizationId && orgLoading && !orgsLoading ? (
            <div className="flex items-center gap-2.5 text-sm text-muted-foreground">
              <Loader2 className="h-4 w-4 animate-spin text-brand" />
              <span>Loading workspace...</span>
            </div>
          ) : organizationId && orgError ? (
            <div className="rounded-xl border border-destructive/30 bg-card p-6 shadow-xs">
              <h1 className="font-heading text-lg font-semibold text-card-foreground">
                Workspace access unavailable
              </h1>
              <p className="mt-1 text-sm text-muted-foreground">
                {getApiErrorMessage(
                  orgErrorObj,
                  "Your membership may have been suspended or removed, or this organization does not exist."
                )}
              </p>
              <Link
                to="/workspaces"
                className="mt-4 inline-flex items-center rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary-hover"
              >
                View Your Workspaces
              </Link>
            </div>
          ) : typeof children === "function" ? (
            children({ organization: currentOrg, user, permissions: myPermissions })
          ) : (
            children
          )}
        </main>
      </div>
    </div>
  );
}
