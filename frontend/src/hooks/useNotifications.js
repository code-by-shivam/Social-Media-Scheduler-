import { useEffect, useRef } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { API_BASE_URL } from "@/services/api";
import { notificationService } from "@/services/notificationService";
import { useAuthStore } from "@/stores/authStore";
import { useNotificationStore } from "@/stores/notificationStore";
import { resolveNotificationAction, SEVERITY_META } from "@/utils/notificationPresentation";
import { playNotificationSound } from "@/utils/notificationSound";

function buildNotificationsWsUrl(token, organizationId) {
  const base = API_BASE_URL.replace(/^http/, "ws").replace(/\/$/, "");
  const params = new URLSearchParams({ token });
  if (organizationId) {
    params.set("organization_id", organizationId);
  }
  return `${base}/ws/notifications?${params.toString()}`;
}

export function useUnreadCount(organizationId = null) {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  const wsStatus = useNotificationStore((state) => state.wsStatus);
  const setUnreadCount = useNotificationStore((state) => state.setUnreadCount);

  return useQuery({
    queryKey: ["notifications", "unread-count", organizationId || "global"],
    queryFn: async () => {
      const data = await notificationService.getUnreadCount(organizationId);
      setUnreadCount(data.unread_count);
      return data;
    },
    enabled: isAuthenticated,
    refetchInterval: wsStatus === "connected" ? false : 30000,
    staleTime: 15000,
  });
}

export function useNotificationsList(params = {}, options = {}) {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  const wsStatus = useNotificationStore((state) => state.wsStatus);

  return useQuery({
    queryKey: ["notifications", "list", params],
    queryFn: () => notificationService.listNotifications(params),
    enabled: isAuthenticated && (options.enabled ?? true),
    refetchInterval: wsStatus === "connected" ? false : 30000,
  });
}

export function useNotificationPreferences(organizationId = null) {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  const setSoundEnabled = useNotificationStore((state) => state.setSoundEnabled);

  return useQuery({
    queryKey: ["notifications", "preferences", organizationId || "global"],
    queryFn: async () => {
      const data = await notificationService.getPreferences(organizationId);
      setSoundEnabled(Boolean(data?.sound_enabled));
      return data;
    },
    enabled: isAuthenticated,
  });
}

export function useReminderPreferences(organizationId = null) {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);

  return useQuery({
    queryKey: ["notifications", "reminder-preferences", organizationId || "global"],
    queryFn: () => notificationService.getReminderPreferences(organizationId),
    enabled: isAuthenticated,
  });
}

export function useMarkNotificationRead(organizationId = null) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (notificationId) =>
      notificationService.markAsRead(notificationId, organizationId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["notifications"] });
    },
  });
}

export function useMarkNotificationUnread(organizationId = null) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (notificationId) =>
      notificationService.markAsUnread(notificationId, organizationId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["notifications"] });
    },
  });
}

export function useBulkReadNotifications(organizationId = null) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ notificationIds, isRead }) =>
      notificationService.bulkUpdateReadState({
        notificationIds,
        isRead,
        organizationId,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["notifications"] });
    },
  });
}

export function useMarkAllNotificationsRead(organizationId = null) {
  const queryClient = useQueryClient();
  const setUnreadCount = useNotificationStore((state) => state.setUnreadCount);
  return useMutation({
    mutationFn: () => notificationService.markAllAsRead(organizationId),
    onSuccess: (data) => {
      if (data && typeof data.unread_count === "number") {
        setUnreadCount(data.unread_count);
      }
      queryClient.invalidateQueries({ queryKey: ["notifications"] });
    },
  });
}

export function useUpdateNotificationPreferences(organizationId = null) {
  const queryClient = useQueryClient();
  const setSoundEnabled = useNotificationStore((state) => state.setSoundEnabled);
  return useMutation({
    mutationFn: (payload) =>
      notificationService.updatePreferences({ organizationId, ...payload }),
    onSuccess: (data) => {
      setSoundEnabled(Boolean(data?.sound_enabled));
      queryClient.invalidateQueries({ queryKey: ["notifications", "preferences"] });
    },
  });
}

export function useUpdateReminderPreferences(organizationId = null) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload) =>
      notificationService.updateReminderPreferences({ organizationId, ...payload }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["notifications", "reminder-preferences"] });
    },
  });
}

export function useNotificationRealtime(organizationId = null) {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const accessToken = useAuthStore((state) => state.accessToken);
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  const setWsStatus = useNotificationStore((state) => state.setWsStatus);
  const setUnreadCount = useNotificationStore((state) => state.setUnreadCount);
  const markEventSeen = useNotificationStore((state) => state.markEventSeen);

  // Keep preferences loaded so soundEnabled is always up-to-date
  useNotificationPreferences(organizationId);
  useUnreadCount(organizationId);

  const attemptRef = useRef(0);
  const hadDisconnectedRef = useRef(false);

  useEffect(() => {
    if (!isAuthenticated || !accessToken) {
      setWsStatus("disconnected");
      return undefined;
    }

    let ws = null;
    let reconnectTimer = null;
    let heartbeatTimer = null;
    let disposed = false;

    const connect = () => {
      if (disposed) return;
      setWsStatus(attemptRef.current > 0 ? "reconnecting" : "connecting");

      try {
        ws = new WebSocket(buildNotificationsWsUrl(accessToken, organizationId));
      } catch {
        scheduleReconnect();
        return;
      }

      ws.onopen = () => {
        if (disposed) return;
        const wasDisconnected = hadDisconnectedRef.current;
        attemptRef.current = 0;
        hadDisconnectedRef.current = false;
        setWsStatus("connected");

        if (wasDisconnected) {
          queryClient.invalidateQueries({ queryKey: ["notifications"] });
        }

        heartbeatTimer = window.setInterval(() => {
          if (ws && ws.readyState === WebSocket.OPEN) {
            ws.send("ping");
          }
        }, 25000);
      };

      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data);
          const eventType = msg?.event_type;
          if (!eventType || eventType === "pong" || eventType === "heartbeat") {
            return;
          }

          if (eventType === "notification.unread_count_updated") {
            const count = msg?.data?.unread_count;
            if (typeof count === "number") {
              setUnreadCount(count);
            }
            return;
          }

          if (eventType === "notification.read" || eventType === "notification.updated") {
            if (typeof msg?.data?.unread_count === "number") {
              setUnreadCount(msg.data.unread_count);
            }
            queryClient.invalidateQueries({ queryKey: ["notifications"] });
            return;
          }

          if (eventType === "notification.created") {
            const notif = msg?.data?.notification;
            const unread = msg?.data?.unread_count;
            if (typeof unread === "number") {
              setUnreadCount(unread);
            }
            queryClient.invalidateQueries({ queryKey: ["notifications"] });

            if (!notif) return;
            const dedupKey = notif.event_id || notif.id;
            const isNew = markEventSeen(dedupKey);
            if (!isNew) return;

            const { soundEnabled, muted } = useNotificationStore.getState();
            playNotificationSound({
              enabled: soundEnabled,
              muted,
              eventId: dedupKey,
            });

            const sev = SEVERITY_META[notif.severity] || SEVERITY_META.INFO;
            const action = resolveNotificationAction(notif, organizationId);
            const toastFn = toast[sev.toastType] || toast.info;
            toastFn(notif.title, {
              id: `notif-${notif.id}`,
              description: notif.message,
              action: action
                ? {
                    label: action.label,
                    onClick: () => navigate(action.to),
                  }
                : undefined,
            });
          }
        } catch {
          // Ignore malformed frames
        }
      };

      ws.onclose = (ev) => {
        if (heartbeatTimer) {
          window.clearInterval(heartbeatTimer);
          heartbeatTimer = null;
        }
        if (disposed) return;
        hadDisconnectedRef.current = true;
        // 1008 = policy violation (expired token / revoked membership)
        if (ev.code === 1008) {
          setWsStatus("disconnected");
          return;
        }
        scheduleReconnect();
      };

      ws.onerror = () => {
        if (ws && ws.readyState === WebSocket.OPEN) {
          ws.close();
        }
      };
    };

    const scheduleReconnect = () => {
      if (disposed) return;
      attemptRef.current += 1;
      setWsStatus("reconnecting");
      const baseDelay = Math.min(30000, 1000 * 2 ** Math.min(attemptRef.current - 1, 5));
      const jitter = Math.floor(Math.random() * 400);
      reconnectTimer = window.setTimeout(connect, baseDelay + jitter);
    };

    connect();

    return () => {
      disposed = true;
      if (reconnectTimer) window.clearTimeout(reconnectTimer);
      if (heartbeatTimer) window.clearInterval(heartbeatTimer);
      if (ws) {
        ws.close();
      }
    };
  }, [
    accessToken,
    isAuthenticated,
    organizationId,
    markEventSeen,
    navigate,
    queryClient,
    setUnreadCount,
    setWsStatus,
  ]);
}
