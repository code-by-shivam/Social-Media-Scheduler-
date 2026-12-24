import { useEffect } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { usePublishingWebSocket } from "@/hooks/usePublishing";
import { calendarService } from "@/services/calendarService";

export function useCalendarEvents(orgId, params, options = {}) {
  return useQuery({
    queryKey: ["calendar-events", orgId, params],
    queryFn: () => calendarService.getEvents(orgId, params),
    enabled: Boolean(orgId && params?.start && params?.end),
    refetchInterval: options.pollInterval ?? false,
  });
}

export function useCalendarSummary(orgId, params) {
  return useQuery({
    queryKey: ["calendar-summary", orgId, params],
    queryFn: () => calendarService.getSummary(orgId, params),
    enabled: Boolean(orgId && params?.start && params?.end),
  });
}

export function useUnscheduledDrafts(orgId, params = {}) {
  return useQuery({
    queryKey: ["calendar-unscheduled", orgId, params],
    queryFn: () => calendarService.getUnscheduled(orgId, params),
    enabled: Boolean(orgId),
  });
}

export function useCalendarMutations(orgId) {
  const qc = useQueryClient();
  const invalidateAll = () => {
    qc.invalidateQueries({ queryKey: ["calendar-events", orgId] });
    qc.invalidateQueries({ queryKey: ["calendar-summary", orgId] });
    qc.invalidateQueries({ queryKey: ["calendar-unscheduled", orgId] });
    qc.invalidateQueries({ queryKey: ["publishing-jobs", orgId] });
  };

  return {
    checkConflicts: useMutation({
      mutationFn: (payload) => calendarService.checkConflicts(orgId, payload),
    }),
    duplicateAsDraft: useMutation({
      mutationFn: (jobId) => calendarService.duplicateAsDraft(orgId, jobId),
      onSuccess: invalidateAll,
    }),
    acknowledgeConflict: useMutation({
      mutationFn: (payload) => calendarService.acknowledgeConflict(orgId, payload),
    }),
    invalidateAll,
  };
}

export function useCalendarWebSocket(orgId) {
  const { connectionState } = usePublishingWebSocket(orgId);
  const qc = useQueryClient();

  useEffect(() => {
    if (connectionState === "connected" && orgId) {
      qc.invalidateQueries({ queryKey: ["calendar-events", orgId] });
      qc.invalidateQueries({ queryKey: ["calendar-summary", orgId] });
      qc.invalidateQueries({ queryKey: ["calendar-unscheduled", orgId] });
    }
  }, [connectionState, orgId, qc]);

  return { connectionState };
}
