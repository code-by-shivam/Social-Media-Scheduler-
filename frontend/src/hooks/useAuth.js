import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { refreshAccessToken } from "@/services/api";
import { authService } from "@/services/authService";
import { useAuthStore } from "@/stores/authStore";
import { useWorkspaceStore } from "@/stores/workspaceStore";

export function useAuthProviders() {
  return useQuery({
    queryKey: ["auth", "providers"],
    queryFn: authService.getProviders,
    staleTime: 5 * 60 * 1000,
    retry: false,
  });
}

export function useCurrentUser() {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  return useQuery({
    queryKey: ["auth", "me"],
    queryFn: authService.getMe,
    enabled: isAuthenticated,
    staleTime: 60 * 1000,
  });
}

export function useSessionRestore() {
  const isInitialized = useAuthStore((state) => state.isInitialized);
  return useQuery({
    queryKey: ["auth", "restore"],
    queryFn: async () => {
      try {
        await refreshAccessToken();
        return true;
      } catch {
        return false;
      }
    },
    enabled: !isInitialized,
    retry: false,
    staleTime: Infinity,
  });
}

export function useLoginMutation() {
  const queryClient = useQueryClient();
  const setAuth = useAuthStore((state) => state.setAuth);

  return useMutation({
    mutationFn: authService.login,
    onSuccess: (data) => {
      setAuth(data.access_token, data.user);
      queryClient.setQueryData(["auth", "me"], data.user);
    },
  });
}

export function useRegisterMutation() {
  const queryClient = useQueryClient();
  const setAuth = useAuthStore((state) => state.setAuth);
  const setSelectedOrganizationId = useWorkspaceStore((state) => state.setSelectedOrganizationId);

  return useMutation({
    mutationFn: authService.register,
    onSuccess: (data) => {
      setAuth(data.access_token, data.user);
      queryClient.setQueryData(["auth", "me"], data.user);
      if (data.organization?.id) {
        setSelectedOrganizationId(data.organization.id);
      }
      queryClient.invalidateQueries({ queryKey: ["organizations"] });
    },
  });
}

export function useGoogleCompleteRegistrationMutation() {
  const queryClient = useQueryClient();
  const setAuth = useAuthStore((state) => state.setAuth);
  const setSelectedOrganizationId = useWorkspaceStore((state) => state.setSelectedOrganizationId);

  return useMutation({
    mutationFn: authService.completeGoogleRegistration,
    onSuccess: (data) => {
      setAuth(data.access_token, data.user);
      queryClient.setQueryData(["auth", "me"], data.user);
      if (data.organization?.id) {
        setSelectedOrganizationId(data.organization.id);
      }
      queryClient.invalidateQueries({ queryKey: ["organizations"] });
    },
  });
}

export function useLogoutMutation() {
  const queryClient = useQueryClient();
  const clearAuth = useAuthStore((state) => state.clearAuth);
  const clearWorkspace = useWorkspaceStore((state) => state.clearWorkspace);

  return useMutation({
    mutationFn: authService.logout,
    onSettled: () => {
      clearAuth();
      clearWorkspace();
      queryClient.removeQueries({ queryKey: ["auth"] });
      queryClient.removeQueries({ queryKey: ["organizations"] });
      queryClient.removeQueries({ queryKey: ["organization"] });
      queryClient.clear();
    },
  });
}
