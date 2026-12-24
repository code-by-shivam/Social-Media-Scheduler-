import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import NotificationMenu from "@/components/notifications/NotificationMenu";
import { useAuthStore } from "@/stores/authStore";
import { useNotificationStore } from "@/stores/notificationStore";
import {
  groupNotificationsByOrgDate,
  resolveNotificationAction,
} from "@/utils/notificationPresentation";

vi.mock("@/services/notificationService", () => ({
  notificationService: {
    listNotifications: vi.fn().mockResolvedValue({
      items: [
        {
          id: "notif-1",
          organization_id: "org-1",
          title: "Post published successfully",
          message: "Your post is live on LinkedIn.",
          category: "PUBLISHING",
          severity: "SUCCESS",
          action_type: "VIEW_PUBLISHING_PROGRESS",
          resource_id: "job-1",
          is_read: false,
          created_at: new Date().toISOString(),
        },
      ],
      total: 1,
      unread_count: 1,
      has_more: false,
    }),
    getUnreadCount: vi.fn().mockResolvedValue({ unread_count: 1 }),
    markAsRead: vi.fn().mockResolvedValue({}),
    markAllAsRead: vi.fn().mockResolvedValue({ updated_count: 1, unread_count: 0 }),
  },
}));

function renderWithProviders(ui) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>
  );
}

describe("Notification System", () => {
  beforeEach(() => {
    useAuthStore.setState({
      isAuthenticated: true,
      accessToken: "test-token",
      user: { id: "user-1", full_name: "Test User" },
      isInitialized: true,
    });
    useNotificationStore.setState({
      wsStatus: "connected",
      unreadCount: 105,
      soundEnabled: false,
      muted: false,
      seenEventIds: new Set(),
    });
  });

  it("caps notification bell badge at 99+ and opens dropdown", async () => {
    renderWithProviders(<NotificationMenu organizationId="org-1" />);
    expect(screen.getByText("99+")).toBeInTheDocument();

    const bell = screen.getByRole("button", { name: /notifications/i });
    fireEvent.click(bell);

    expect(await screen.findByText("Post published successfully")).toBeInTheDocument();
    expect(screen.getByText("View All Notifications")).toBeInTheDocument();
  });

  it("deduplicates seen event IDs in notificationStore", () => {
    const store = useNotificationStore.getState();
    expect(store.markEventSeen("evt-1")).toBe(true);
    expect(store.markEventSeen("evt-1")).toBe(false);
    expect(store.markEventSeen("evt-2")).toBe(true);
  });

  it("groups notifications into Today, Yesterday, and Earlier", () => {
    const now = new Date();
    const yesterday = new Date(now.getTime() - 24 * 60 * 60 * 1000);
    const earlier = new Date(now.getTime() - 5 * 24 * 60 * 60 * 1000);

    const groups = groupNotificationsByOrgDate(
      [
        { id: "1", created_at: now.toISOString() },
        { id: "2", created_at: yesterday.toISOString() },
        { id: "3", created_at: earlier.toISOString() },
      ],
      "UTC"
    );

    expect(groups.map(([label]) => label)).toEqual(["Today", "Yesterday", "Earlier"]);
  });

  it("resolves contextual notification actions to existing routes", () => {
    const action = resolveNotificationAction({
      organization_id: "org-1",
      action_type: "RECONNECT_ACCOUNT",
      resource_id: "acc-9",
    });
    expect(action).toEqual({
      label: "Reconnect Account",
      to: "/workspace/org-1/social-accounts/acc-9",
      requiredPermission: "social_accounts.reconnect",
    });
  });
});
