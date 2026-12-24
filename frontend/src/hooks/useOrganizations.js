import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import api from "@/services/api";
import { organizationService } from "@/services/organizationService";
import { useAuthStore } from "@/stores/authStore";
import { useWorkspaceStore } from "@/stores/workspaceStore";

export function useAuthenticatedLogoUrl(organizationId, logoPath) {
  const [blobUrl, setBlobUrl] = useState(null);

  useEffect(() => {
    if (!organizationId || !logoPath) {
      setBlobUrl(null);
      return undefined;
    }

    let active = true;
    let createdUrl = null;

    api
      .get(`/organizations/${organizationId}/logo`, {
        params: { v: logoPath },
        responseType: "blob",
      })
      .then((res) => {
        if (!active) return;
        createdUrl = URL.createObjectURL(res.data);
        setBlobUrl(createdUrl);
      })
      .catch(() => {
        if (active) setBlobUrl(null);
      });

    return () => {
      active = false;
      if (createdUrl) {
        URL.revokeObjectURL(createdUrl);
      }
    };
  }, [organizationId, logoPath]);

  return blobUrl;
}

export function useOrganizations() {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  return useQuery({
    queryKey: ["organizations"],
    queryFn: organizationService.listOrganizations,
    enabled: isAuthenticated,
    staleTime: 30 * 1000,
  });
}

export function useOrganization(organizationId) {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  return useQuery({
    queryKey: ["organization", organizationId],
    queryFn: () => organizationService.getOrganization(organizationId),
    enabled: Boolean(isAuthenticated && organizationId),
    retry: false,
  });
}

export function useMyMembership(organizationId) {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  return useQuery({
    queryKey: ["organization", organizationId, "membership"],
    queryFn: () => organizationService.getMyMembership(organizationId),
    enabled: Boolean(isAuthenticated && organizationId),
    retry: false,
  });
}

export function useOrganizationMembers(organizationId, enabled = true) {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  return useQuery({
    queryKey: ["organization", organizationId, "members"],
    queryFn: () => organizationService.listMembers(organizationId),
    enabled: Boolean(isAuthenticated && organizationId && enabled),
    retry: false,
  });
}

export function useOrganizationMembersPaginated(organizationId, params = {}, enabled = true) {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  return useQuery({
    queryKey: ["organization", organizationId, "members", "paginated", params],
    queryFn: () => organizationService.listMembersPaginated(organizationId, params),
    enabled: Boolean(isAuthenticated && organizationId && enabled),
    retry: false,
  });
}

export function useUpdateMemberMutation(organizationId) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ membershipId, payload }) =>
      organizationService.updateMember(organizationId, membershipId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["organization", organizationId, "members"] });
      queryClient.invalidateQueries({ queryKey: ["organization", organizationId, "audit-logs"] });
    },
  });
}

export function useCreateMemberMutation(organizationId) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (payload) => organizationService.createMember(organizationId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["organization", organizationId, "members"] });
      queryClient.invalidateQueries({ queryKey: ["organization", organizationId, "audit-logs"] });
    },
  });
}

export function useCreateOrganizationMutation() {
  const queryClient = useQueryClient();
  const setSelectedOrganizationId = useWorkspaceStore((state) => state.setSelectedOrganizationId);

  return useMutation({
    mutationFn: organizationService.createOrganization,
    onSuccess: (org) => {
      setSelectedOrganizationId(org.id);
      queryClient.setQueryData(["organization", org.id], org);
      queryClient.invalidateQueries({ queryKey: ["organizations"] });
    },
  });
}

export function useUpdateOrganizationMutation(organizationId) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (payload) => organizationService.updateOrganization(organizationId, payload),
    onSuccess: (org) => {
      queryClient.setQueryData(["organization", organizationId], org);
      queryClient.invalidateQueries({ queryKey: ["organizations"] });
    },
  });
}

export function useUploadOrganizationLogoMutation(organizationId) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (file) => organizationService.uploadLogo(organizationId, file),
    onSuccess: (org) => {
      queryClient.setQueryData(["organization", organizationId], org);
      queryClient.invalidateQueries({ queryKey: ["organizations"] });
    },
  });
}

export function useRemoveOrganizationLogoMutation(organizationId) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => organizationService.removeLogo(organizationId),
    onSuccess: (org) => {
      queryClient.setQueryData(["organization", organizationId], org);
      queryClient.invalidateQueries({ queryKey: ["organizations"] });
    },
  });
}

export function useUpdateMemberStatusMutation(organizationId) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ membershipId, status }) =>
      organizationService.updateMemberStatus(organizationId, membershipId, status),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["organization", organizationId, "members"] });
    },
  });
}

export function useRemoveMemberMutation(organizationId) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (membershipId) =>
      organizationService.removeMember(organizationId, membershipId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["organization", organizationId, "members"] });
    },
  });
}
