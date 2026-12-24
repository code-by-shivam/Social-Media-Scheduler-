import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { campaignService } from "@/services/campaignService";

export function useCampaigns(orgId, params = {}) {
  return useQuery({
    queryKey: ["campaigns", orgId, params],
    queryFn: () => campaignService.listCampaigns(orgId, params),
    enabled: Boolean(orgId),
  });
}

export function useCampaign(orgId, campaignId) {
  return useQuery({
    queryKey: ["campaign", orgId, campaignId],
    queryFn: () => campaignService.getCampaign(orgId, campaignId),
    enabled: Boolean(orgId && campaignId),
  });
}

export function useCampaignPosts(orgId, campaignId, params = {}) {
  return useQuery({
    queryKey: ["campaign-posts", orgId, campaignId, params],
    queryFn: () => campaignService.listCampaignPosts(orgId, campaignId, params),
    enabled: Boolean(orgId && campaignId),
  });
}

export function useCampaignActivity(orgId, campaignId) {
  return useQuery({
    queryKey: ["campaign-activity", orgId, campaignId],
    queryFn: () => campaignService.listActivity(orgId, campaignId),
    enabled: Boolean(orgId && campaignId),
  });
}

export function useCampaignPendingImpact(orgId, campaignId, enabled = true) {
  return useQuery({
    queryKey: ["campaign-impact", orgId, campaignId],
    queryFn: () => campaignService.getPendingImpact(orgId, campaignId),
    enabled: Boolean(orgId && campaignId && enabled),
  });
}

export function useCampaignMutations(orgId) {
  const qc = useQueryClient();
  const invalidate = () => {
    qc.invalidateQueries({ queryKey: ["campaigns", orgId] });
    qc.invalidateQueries({ queryKey: ["campaign", orgId] });
    qc.invalidateQueries({ queryKey: ["campaign-posts", orgId] });
    qc.invalidateQueries({ queryKey: ["campaign-activity", orgId] });
    qc.invalidateQueries({ queryKey: ["campaign-impact", orgId] });
    qc.invalidateQueries({ queryKey: ["calendar-events", orgId] });
    qc.invalidateQueries({ queryKey: ["publishing-jobs", orgId] });
  };

  return {
    createCampaign: useMutation({
      mutationFn: (payload) => campaignService.createCampaign(orgId, payload),
      onSuccess: invalidate,
    }),
    updateCampaign: useMutation({
      mutationFn: ({ campaignId, payload }) =>
        campaignService.updateCampaign(orgId, campaignId, payload),
      onSuccess: invalidate,
    }),
    pauseCampaign: useMutation({
      mutationFn: (campaignId) => campaignService.pauseCampaign(orgId, campaignId),
      onSuccess: invalidate,
    }),
    resumeCampaign: useMutation({
      mutationFn: ({ campaignId, missedPolicy }) =>
        campaignService.resumeCampaign(orgId, campaignId, missedPolicy),
      onSuccess: invalidate,
    }),
    archiveCampaign: useMutation({
      mutationFn: (campaignId) => campaignService.archiveCampaign(orgId, campaignId),
      onSuccess: invalidate,
    }),
    assignMembers: useMutation({
      mutationFn: ({ campaignId, membershipIds }) =>
        campaignService.assignMembers(orgId, campaignId, membershipIds),
      onSuccess: invalidate,
    }),
    removeMember: useMutation({
      mutationFn: ({ campaignId, membershipId }) =>
        campaignService.removeMember(orgId, campaignId, membershipId),
      onSuccess: invalidate,
    }),
    updateAccounts: useMutation({
      mutationFn: ({ campaignId, socialAccountIds }) =>
        campaignService.updateAccounts(orgId, campaignId, socialAccountIds),
      onSuccess: invalidate,
    }),
    associatePosts: useMutation({
      mutationFn: ({ campaignId, postIds }) =>
        campaignService.associatePosts(orgId, campaignId, postIds),
      onSuccess: invalidate,
    }),
    removePost: useMutation({
      mutationFn: ({ campaignId, postId }) =>
        campaignService.removePost(orgId, campaignId, postId),
      onSuccess: invalidate,
    }),
  };
}
