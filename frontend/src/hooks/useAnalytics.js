import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { analyticsService } from "@/services/analyticsService";

export function useAnalyticsOverview(organizationId, params, enabled = true) {
  return useQuery({
    queryKey: ["analytics", organizationId, "overview", params],
    queryFn: () => analyticsService.getOverview(organizationId, params),
    enabled: Boolean(organizationId) && enabled,
  });
}

export function usePlatformAnalytics(organizationId, params, enabled = true) {
  return useQuery({
    queryKey: ["analytics", organizationId, "platforms", params],
    queryFn: () => analyticsService.getPlatformAnalytics(organizationId, params),
    enabled: Boolean(organizationId) && enabled,
  });
}

export function useAccountAnalyticsList(organizationId, params, enabled = true) {
  return useQuery({
    queryKey: ["analytics", organizationId, "accounts", params],
    queryFn: () => analyticsService.getAccountAnalyticsList(organizationId, params),
    enabled: Boolean(organizationId) && enabled,
  });
}

export function useAccountAnalyticsDetail(organizationId, accountId, params, enabled = true) {
  return useQuery({
    queryKey: ["analytics", organizationId, "account-detail", accountId, params],
    queryFn: () => analyticsService.getAccountAnalyticsDetail(organizationId, accountId, params),
    enabled: Boolean(organizationId && accountId) && enabled,
  });
}

export function usePostAnalyticsList(organizationId, params, enabled = true) {
  return useQuery({
    queryKey: ["analytics", organizationId, "posts", params],
    queryFn: () => analyticsService.getPostAnalyticsList(organizationId, params),
    enabled: Boolean(organizationId) && enabled,
  });
}

export function usePostAnalyticsDetail(organizationId, postId, enabled = true) {
  return useQuery({
    queryKey: ["analytics", organizationId, "post-detail", postId],
    queryFn: () => analyticsService.getPostAnalyticsDetail(organizationId, postId),
    enabled: Boolean(organizationId && postId) && enabled,
  });
}

export function useCampaignAnalytics(organizationId, params, enabled = true) {
  return useQuery({
    queryKey: ["analytics", organizationId, "campaigns", params],
    queryFn: () => analyticsService.getCampaignAnalytics(organizationId, params),
    enabled: Boolean(organizationId) && enabled,
  });
}

export function usePublishingPerformance(organizationId, params, enabled = true) {
  return useQuery({
    queryKey: ["analytics", organizationId, "publishing", params],
    queryFn: () => analyticsService.getPublishingPerformance(organizationId, params),
    enabled: Boolean(organizationId) && enabled,
  });
}

export function useAnalyticsCapabilities(organizationId, enabled = true) {
  return useQuery({
    queryKey: ["analytics", organizationId, "capabilities"],
    queryFn: () => analyticsService.getCapabilities(organizationId),
    enabled: Boolean(organizationId) && enabled,
  });
}

export function useAnalyticsSyncStatus(organizationId, enabled = true) {
  return useQuery({
    queryKey: ["analytics", organizationId, "sync-status"],
    queryFn: () => analyticsService.getSyncStatus(organizationId),
    enabled: Boolean(organizationId) && enabled,
    refetchInterval: 15000,
  });
}

export function useHistoricalCoverage(organizationId, days = 90, enabled = true) {
  return useQuery({
    queryKey: ["analytics", organizationId, "historical-coverage", days],
    queryFn: () => analyticsService.getHistoricalCoverage(organizationId, days),
    enabled: Boolean(organizationId) && enabled,
  });
}

export function useManualAnalyticsRefresh(organizationId) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload) => analyticsService.requestManualRefresh(organizationId, payload),
    onSuccess: () => {
      toast.success("Analytics synchronization queued.");
      queryClient.invalidateQueries({ queryKey: ["analytics", organizationId] });
    },
    onError: (err) => {
      toast.error(err?.response?.data?.detail || "Failed to trigger analytics refresh.");
    },
  });
}

export function usePerformanceComparison(organizationId) {
  return useMutation({
    mutationFn: (payload) => analyticsService.comparePerformance(organizationId, payload),
    onError: (err) => {
      toast.error(err?.response?.data?.detail || "Comparison failed.");
    },
  });
}

export function useReportsList(organizationId, params, enabled = true) {
  return useQuery({
    queryKey: ["reports", organizationId, params],
    queryFn: () => analyticsService.listReports(organizationId, params),
    enabled: Boolean(organizationId) && enabled,
    refetchInterval: 10000,
  });
}

export function useCreateReport(organizationId) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload) => analyticsService.createReport(organizationId, payload),
    onSuccess: () => {
      toast.success("Report generation queued.");
      queryClient.invalidateQueries({ queryKey: ["reports", organizationId] });
    },
    onError: (err) => {
      toast.error(err?.response?.data?.detail || "Failed to create report.");
    },
  });
}

export function useDeleteReport(organizationId) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (reportId) => analyticsService.deleteReport(organizationId, reportId),
    onSuccess: () => {
      toast.success("Report deleted.");
      queryClient.invalidateQueries({ queryKey: ["reports", organizationId] });
    },
    onError: (err) => {
      toast.error(err?.response?.data?.detail || "Failed to delete report.");
    },
  });
}

export function useRetryReport(organizationId) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (reportId) => analyticsService.retryReport(organizationId, reportId),
    onSuccess: () => {
      toast.success("Report regeneration queued.");
      queryClient.invalidateQueries({ queryKey: ["reports", organizationId] });
    },
    onError: (err) => {
      toast.error(err?.response?.data?.detail || "Failed to retry report generation.");
    },
  });
}
