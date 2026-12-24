import { useQuery } from "@tanstack/react-query";
import { auditService } from "@/services/auditService";
import { useAuthStore } from "@/stores/authStore";

export function useOrganizationAuditLogs(organizationId, params = {}, enabled = true) {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  return useQuery({
    queryKey: ["organization", organizationId, "audit-logs", "org", params],
    queryFn: () => auditService.listAuditLogs(organizationId, params),
    enabled: Boolean(isAuthenticated && organizationId && enabled),
    retry: false,
  });
}

export function useMyAuditLogs(organizationId, params = {}, enabled = true) {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  return useQuery({
    queryKey: ["organization", organizationId, "audit-logs", "me", params],
    queryFn: () => auditService.listMyAuditLogs(organizationId, params),
    enabled: Boolean(isAuthenticated && organizationId && enabled),
    retry: false,
  });
}
