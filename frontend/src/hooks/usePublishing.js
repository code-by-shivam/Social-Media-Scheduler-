import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { postService } from "@/services/postService";
import { publishingService } from "@/services/publishingService";
import { useAuthStore } from "@/stores/authStore";

export function usePosts(orgId) {
  return useQuery({
    queryKey: ["posts", orgId],
    queryFn: () => postService.listPosts(orgId),
    enabled: Boolean(orgId),
  });
}

export function useMediaLibrary(orgId) {
  return useQuery({
    queryKey: ["media", orgId],
    queryFn: () => postService.listMedia(orgId),
    enabled: Boolean(orgId),
  });
}

export function usePublishingJobs(orgId, params = {}, options = {}) {
  return useQuery({
    queryKey: ["publishing-jobs", orgId, params],
    queryFn: () => publishingService.listJobs(orgId, params),
    enabled: Boolean(orgId),
    refetchInterval: options.pollInterval ?? false,
  });
}

export function usePublishingHistory(orgId, params = {}) {
  return useQuery({
    queryKey: ["publishing-history", orgId, params],
    queryFn: () => publishingService.listHistory(orgId, params),
    enabled: Boolean(orgId),
  });
}

export function usePublishingJob(orgId, jobId, options = {}) {
  return useQuery({
    queryKey: ["publishing-job", orgId, jobId],
    queryFn: () => publishingService.getJob(orgId, jobId),
    enabled: Boolean(orgId && jobId),
    refetchInterval: options.pollInterval ?? false,
  });
}

export function useRecurrences(orgId) {
  return useQuery({
    queryKey: ["publishing-recurrences", orgId],
    queryFn: () => publishingService.listRecurrences(orgId),
    enabled: Boolean(orgId),
  });
}

export function usePublishingMutations(orgId) {
  const qc = useQueryClient();
  const invalidate = () => {
    qc.invalidateQueries({ queryKey: ["publishing-jobs", orgId] });
    qc.invalidateQueries({ queryKey: ["publishing-history", orgId] });
    qc.invalidateQueries({ queryKey: ["publishing-job", orgId] });
    qc.invalidateQueries({ queryKey: ["publishing-recurrences", orgId] });
    qc.invalidateQueries({ queryKey: ["posts", orgId] });
  };

  return {
    publishNow: useMutation({
      mutationFn: (payload) => publishingService.publishNow(orgId, payload),
      onSuccess: invalidate,
    }),
    schedulePost: useMutation({
      mutationFn: (payload) => publishingService.schedulePost(orgId, payload),
      onSuccess: invalidate,
    }),
    rescheduleJob: useMutation({
      mutationFn: ({ jobId, payload }) => publishingService.rescheduleJob(orgId, jobId, payload),
      onSuccess: invalidate,
    }),
    cancelJob: useMutation({
      mutationFn: (jobId) => publishingService.cancelJob(orgId, jobId),
      onSuccess: invalidate,
    }),
    retryTargets: useMutation({
      mutationFn: ({ jobId, targetIds }) => publishingService.retryTargets(orgId, jobId, targetIds),
      onSuccess: invalidate,
    }),
    createRecurrence: useMutation({
      mutationFn: (payload) => publishingService.createRecurrence(orgId, payload),
      onSuccess: invalidate,
    }),
    pauseRecurrence: useMutation({
      mutationFn: (ruleId) => publishingService.pauseRecurrence(orgId, ruleId),
      onSuccess: invalidate,
    }),
    resumeRecurrence: useMutation({
      mutationFn: (ruleId) => publishingService.resumeRecurrence(orgId, ruleId),
      onSuccess: invalidate,
    }),
    cancelRecurrence: useMutation({
      mutationFn: (ruleId) => publishingService.cancelRecurrence(orgId, ruleId),
      onSuccess: invalidate,
    }),
  };
}

/**
 * Authenticated WebSocket hook for real-time publishing progress.
 * Supports heartbeat (ping/pong), exponential backoff reconnect, duplicate event
 * deduplication, and REST query invalidation upon reconnect.
 */
export function usePublishingWebSocket(orgId, jobId = null) {
  const accessToken = useAuthStore((s) => s.accessToken);
  const qc = useQueryClient();
  const [connectionState, setConnectionState] = useState("connecting");
  const seenEventIdsRef = useRef(new Set());
  const retryCountRef = useRef(0);

  useEffect(() => {
    if (!orgId || !accessToken || typeof WebSocket === "undefined") {
      setConnectionState("disconnected");
      return;
    }

    let ws = null;
    let heartbeatTimer = null;
    let reconnectTimer = null;
    let closedByUser = false;

    const connect = () => {
      setConnectionState("connecting");
      const apiBase = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";
      const wsBase = apiBase.replace(/^http/, "ws");
      const params = new URLSearchParams({
        organization_id: orgId,
        token: accessToken,
      });
      if (jobId) {
        params.set("job_id", jobId);
      }

      ws = new WebSocket(`${wsBase}/ws/publishing?${params.toString()}`);

      ws.onopen = () => {
        setConnectionState("connected");
        retryCountRef.current = 0;
        // Re-sync authoritative state from REST API after connecting/reconnecting
        qc.invalidateQueries({ queryKey: ["publishing-jobs", orgId] });
        if (jobId) {
          qc.invalidateQueries({ queryKey: ["publishing-job", orgId, jobId] });
        }
        heartbeatTimer = setInterval(() => {
          if (ws?.readyState === WebSocket.OPEN) {
            ws.send("ping");
          }
        }, 25000);
      };

      ws.onmessage = (event) => {
        try {
          const parsed = JSON.parse(event.data);
          if (parsed.event_type === "pong") return;
          if (parsed.event_id) {
            if (seenEventIdsRef.current.has(parsed.event_id)) return;
            seenEventIdsRef.current.add(parsed.event_id);
            if (seenEventIdsRef.current.size > 200) {
              const first = seenEventIdsRef.current.values().next().value;
              seenEventIdsRef.current.delete(first);
            }
          }
          qc.invalidateQueries({ queryKey: ["publishing-jobs", orgId] });
          qc.invalidateQueries({ queryKey: ["publishing-history", orgId] });
          qc.invalidateQueries({ queryKey: ["calendar-events", orgId] });
          qc.invalidateQueries({ queryKey: ["calendar-summary", orgId] });
          qc.invalidateQueries({ queryKey: ["calendar-unscheduled", orgId] });
          qc.invalidateQueries({ queryKey: ["campaigns", orgId] });
          qc.invalidateQueries({ queryKey: ["campaign", orgId] });
          if (parsed.job_id) {
            qc.invalidateQueries({ queryKey: ["publishing-job", orgId, parsed.job_id] });
          }
        } catch {
          // ignore malformed messages
        }
      };

      ws.onclose = () => {
        clearInterval(heartbeatTimer);
        if (closedByUser) {
          setConnectionState("disconnected");
          return;
        }
        setConnectionState("reconnecting");
        const delay = Math.min(1000 * 2 ** retryCountRef.current, 30000);
        retryCountRef.current += 1;
        reconnectTimer = setTimeout(connect, delay);
      };

      ws.onerror = () => {
        ws?.close();
      };
    };

    connect();

    return () => {
      closedByUser = true;
      clearInterval(heartbeatTimer);
      clearTimeout(reconnectTimer);
      ws?.close();
    };
  }, [orgId, jobId, accessToken, qc]);

  return { connectionState };
}
