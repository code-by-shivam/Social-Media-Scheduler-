import { organizationService } from "@/services/organizationService";
import { useWorkspaceStore } from "@/stores/workspaceStore";

export async function resolvePostAuthDestination() {
  const { selectedOrganizationId, setSelectedOrganizationId } =
    useWorkspaceStore.getState();

  try {
    const orgs = await organizationService.listOrganizations();
    if (selectedOrganizationId && orgs.some((o) => o.id === selectedOrganizationId)) {
      return `/workspace/${selectedOrganizationId}`;
    }
    if (orgs.length === 1) {
      setSelectedOrganizationId(orgs[0].id);
      return `/workspace/${orgs[0].id}`;
    }
    if (orgs.length === 0) {
      return "/workspaces/new";
    }
    return "/workspaces";
  } catch {
    return "/workspaces";
  }
}
