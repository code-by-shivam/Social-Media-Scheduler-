import { useMemo } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { permissionService } from "@/services/permissionService";
import { useAuthStore } from "@/stores/authStore";

export function usePermissionCatalog(enabled = true) {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  return useQuery({
    queryKey: ["permissions", "catalog"],
    queryFn: permissionService.getCatalog,
    enabled: Boolean(isAuthenticated && enabled),
    staleTime: 5 * 60 * 1000,
  });
}

export function usePermissionTemplates(params = {}, enabled = true) {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  return useQuery({
    queryKey: ["permissions", "templates", params],
    queryFn: () => permissionService.listTemplates(params),
    enabled: Boolean(isAuthenticated && enabled),
    staleTime: 5 * 60 * 1000,
  });
}

export function useMyEffectivePermissions(organizationId) {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  return useQuery({
    queryKey: ["organization", organizationId, "permissions", "me"],
    queryFn: () => permissionService.getMyEffectivePermissions(organizationId),
    enabled: Boolean(isAuthenticated && organizationId),
    staleTime: 30 * 1000,
    retry: false,
  });
}

export function useHasPermission(organizationId, permissionKey) {
  const { data, isLoading } = useMyEffectivePermissions(organizationId);
  const allowed = useMemo(() => {
    if (!data) return false;
    if (data.is_owner) return true;
    return Array.isArray(data.permissions) && data.permissions.includes(permissionKey);
  }, [data, permissionKey]);
  return { allowed, isLoading, data };
}

export function useHasPermissions(organizationId, permissionKeys = [], { requireAll = true } = {}) {
  const { data, isLoading } = useMyEffectivePermissions(organizationId);
  const allowed = useMemo(() => {
    if (!data) return false;
    if (data.is_owner) return true;
    const permSet = new Set(data.permissions || []);
    if (requireAll) {
      return permissionKeys.every((key) => permSet.has(key));
    }
    return permissionKeys.some((key) => permSet.has(key));
  }, [data, permissionKeys, requireAll]);
  return { allowed, isLoading, data };
}

export function useIsOwner(organizationId) {
  const { data, isLoading } = useMyEffectivePermissions(organizationId);
  return { isOwner: Boolean(data?.is_owner || data?.role === "OWNER"), isLoading };
}

export function useMemberPermissions(organizationId, membershipId, enabled = true) {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  return useQuery({
    queryKey: ["organization", organizationId, "member-permissions", membershipId],
    queryFn: () => permissionService.getMemberPermissions(organizationId, membershipId),
    enabled: Boolean(isAuthenticated && organizationId && membershipId && enabled),
    retry: false,
  });
}

export function useUpdateMemberPermissionsMutation(organizationId) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ membershipId, payload }) =>
      permissionService.updateMemberPermissions(organizationId, membershipId, payload),
    onSuccess: (_data, variables) => {
      queryClient.invalidateQueries({
        queryKey: ["organization", organizationId, "members"],
      });
      queryClient.invalidateQueries({
        queryKey: [
          "organization",
          organizationId,
          "member-permissions",
          variables.membershipId,
        ],
      });
      queryClient.invalidateQueries({
        queryKey: ["organization", organizationId, "permissions", "me"],
      });
      queryClient.invalidateQueries({
        queryKey: ["organization", organizationId, "audit-logs"],
      });
    },
  });
}
