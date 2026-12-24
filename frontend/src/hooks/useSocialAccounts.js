import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  disconnectSocialAccount,
  getAccountAssignments,
  getMemberSocialAccounts,
  getSocialAccountDetail,
  getSocialAccountsSummary,
  initiateConnectAccount,
  listSocialAccounts,
  listSupportedPlatforms,
  reconnectSocialAccount,
  syncSocialAccount,
  updateAccountAssignments,
  updateMemberSocialAccounts,
} from "@/services/socialAccountService";

export function useSocialAccounts(organizationId, params = {}, enabled = true) {
  return useQuery({
    queryKey: ["social-accounts", organizationId, params],
    queryFn: () => listSocialAccounts(organizationId, params),
    enabled: Boolean(organizationId && enabled),
  });
}

export function useSocialAccountsSummary(organizationId, enabled = true) {
  return useQuery({
    queryKey: ["social-accounts-summary", organizationId],
    queryFn: () => getSocialAccountsSummary(organizationId),
    enabled: Boolean(organizationId && enabled),
  });
}

export function useSupportedPlatforms(organizationId, enabled = true) {
  return useQuery({
    queryKey: ["social-platforms", organizationId],
    queryFn: () => listSupportedPlatforms(organizationId),
    enabled: Boolean(organizationId && enabled),
  });
}

export function useSocialAccountDetail(organizationId, accountId, enabled = true) {
  return useQuery({
    queryKey: ["social-account-detail", organizationId, accountId],
    queryFn: () => getSocialAccountDetail(organizationId, accountId),
    enabled: Boolean(organizationId && accountId && enabled),
  });
}

export function useAccountAssignments(organizationId, accountId, enabled = true) {
  return useQuery({
    queryKey: ["social-account-assignments", organizationId, accountId],
    queryFn: () => getAccountAssignments(organizationId, accountId),
    enabled: Boolean(organizationId && accountId && enabled),
  });
}

export function useMemberSocialAccounts(organizationId, membershipId, enabled = true) {
  return useQuery({
    queryKey: ["member-social-accounts", organizationId, membershipId],
    queryFn: () => getMemberSocialAccounts(organizationId, membershipId),
    enabled: Boolean(organizationId && membershipId && enabled),
  });
}

function invalidateSocialQueries(queryClient, organizationId, accountId = null) {
  queryClient.invalidateQueries({ queryKey: ["social-accounts", organizationId] });
  queryClient.invalidateQueries({ queryKey: ["social-accounts-summary", organizationId] });
  queryClient.invalidateQueries({ queryKey: ["social-platforms", organizationId] });
  queryClient.invalidateQueries({ queryKey: ["audit-logs", organizationId] });
  if (accountId) {
    queryClient.invalidateQueries({ queryKey: ["social-account-detail", organizationId, accountId] });
    queryClient.invalidateQueries({
      queryKey: ["social-account-assignments", organizationId, accountId],
    });
  }
}

export function useInitiateConnectMutation(organizationId) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (platform) => initiateConnectAccount(organizationId, platform),
    onSuccess: () => invalidateSocialQueries(queryClient, organizationId),
  });
}

export function useSyncSocialAccountMutation(organizationId) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (accountId) => syncSocialAccount(organizationId, accountId),
    onSuccess: (_data, accountId) => invalidateSocialQueries(queryClient, organizationId, accountId),
  });
}

export function useReconnectSocialAccountMutation(organizationId) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (accountId) => reconnectSocialAccount(organizationId, accountId),
    onSuccess: (_data, accountId) => invalidateSocialQueries(queryClient, organizationId, accountId),
  });
}

export function useDisconnectSocialAccountMutation(organizationId) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (accountId) => disconnectSocialAccount(organizationId, accountId),
    onSuccess: (_data, accountId) => invalidateSocialQueries(queryClient, organizationId, accountId),
  });
}

export function useUpdateAccountAssignmentsMutation(organizationId, accountId) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (membershipIds) =>
      updateAccountAssignments(organizationId, accountId, membershipIds),
    onSuccess: () => {
      invalidateSocialQueries(queryClient, organizationId, accountId);
      queryClient.invalidateQueries({ queryKey: ["member-social-accounts", organizationId] });
    },
  });
}

export function useUpdateMemberSocialAccountsMutation(organizationId, membershipId) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (socialAccountIds) =>
      updateMemberSocialAccounts(organizationId, membershipId, socialAccountIds),
    onSuccess: () => {
      invalidateSocialQueries(queryClient, organizationId);
      queryClient.invalidateQueries({
        queryKey: ["member-social-accounts", organizationId, membershipId],
      });
      queryClient.invalidateQueries({ queryKey: ["social-account-assignments", organizationId] });
    },
  });
}
