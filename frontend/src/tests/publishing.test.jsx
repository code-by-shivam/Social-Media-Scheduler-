import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import PublishingQueuePage from "@/pages/PublishingQueuePage";
import RealTimePublishingProgressPage from "@/pages/RealTimePublishingProgressPage";
import { useAuthStore } from "@/stores/authStore";

const ORG_ID = "11111111-1111-1111-1111-111111111111";
const JOB_ID = "22222222-2222-2222-2222-222222222222";

vi.mock("@/hooks/usePermissions", () => ({
  useMyEffectivePermissions: () => ({
    data: {
      role: "OWNER",
      is_owner: true,
      permissions: ["posts.publish", "posts.schedule", "posts.reschedule", "posts.cancel", "posts.retry", "publishing.history.view"],
    },
  }),
}));

vi.mock("@/hooks/useOrganizations", () => ({
  useOrganizations: () => ({ data: [{ id: ORG_ID, name: "Northstar Digital", timezone: "America/New_York", current_role: "OWNER" }] }),
  useOrganization: () => ({ data: { id: ORG_ID, name: "Northstar Digital", timezone: "America/New_York", current_role: "OWNER" } }),
  useAuthenticatedLogoUrl: () => null,
}));

vi.mock("@/hooks/useSocialAccounts", () => ({
  useSocialAccounts: () => ({
    data: [{ id: "acc-1", platform: "LINKEDIN", account_name: "Northstar LinkedIn", status: "CONNECTED" }],
  }),
}));

vi.mock("@/hooks/usePublishing", () => ({
  usePublishingWebSocket: () => ({ connectionState: "connected" }),
  usePublishingJobs: () => ({
    isLoading: false,
    isError: false,
    refetch: vi.fn(),
    data: {
      total: 1,
      page: 1,
      page_size: 20,
      summary: {
        scheduled: 2,
        queued: 1,
        publishing: 1,
        published: 5,
        partially_published: 1,
        failed: 1,
      },
      items: [
        {
          id: JOB_ID,
          post_title: "Q1 Product Roadmap Webinar",
          post_content_preview: "Join our engineering team...",
          trigger_type: "IMMEDIATE",
          status: "PARTIALLY_PUBLISHED",
          total_targets: 2,
          completed_targets: 1,
          failed_targets: 1,
          organization_timezone: "America/New_York",
          created_at: "2026-12-22T09:00:00Z",
          targets: [
            {
              id: "t-1",
              platform: "LINKEDIN",
              account_name: "Northstar LinkedIn",
              status: "PUBLISHED",
              attempt_count: 1,
              max_retries: 3,
              external_post_url: "https://linkedin.com/feed/update/123",
              attempts: [],
            },
            {
              id: "t-2",
              platform: "TWITTER",
              account_name: "Northstar X",
              status: "FAILED",
              attempt_count: 4,
              max_retries: 3,
              sanitized_error_message: "Temporary provider error while publishing.",
              requires_reconnection: false,
              requires_verification: false,
              attempts: [],
            },
          ],
        },
      ],
    },
  }),
  usePublishingJob: () => ({
    isLoading: false,
    isError: false,
    refetch: vi.fn(),
    data: {
      id: JOB_ID,
      post_title: "Q1 Product Roadmap Webinar",
      status: "PARTIALLY_PUBLISHED",
      organization_timezone: "America/New_York",
      created_at: "2026-12-22T09:00:00Z",
      targets: [
        {
          id: "t-1",
          platform: "LINKEDIN",
          account_name: "Northstar LinkedIn",
          status: "PUBLISHED",
          attempt_count: 1,
          max_retries: 3,
          external_post_url: "https://linkedin.com/feed/update/123",
          attempts: [],
        },
        {
          id: "t-2",
          platform: "TWITTER",
          account_name: "Northstar X",
          status: "FAILED",
          attempt_count: 4,
          max_retries: 3,
          sanitized_error_message: "Temporary provider error while publishing.",
          requires_reconnection: false,
          requires_verification: false,
          attempts: [],
        },
      ],
    },
  }),
  usePublishingMutations: () => ({
    rescheduleJob: { isPending: false, mutateAsync: vi.fn() },
    cancelJob: { isPending: false, mutateAsync: vi.fn() },
    retryTargets: { isPending: false, mutateAsync: vi.fn() },
  }),
}));

function renderWithRouter(initialPath) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[initialPath]}>
        <Routes>
          <Route path="/workspace/:organizationId/publishing" element={<PublishingQueuePage />} />
          <Route
            path="/workspace/:organizationId/publishing/jobs/:jobId"
            element={<RealTimePublishingProgressPage />}
          />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>
  );
}

describe("Step 09 Publishing Queue & Real-Time Progress UI", () => {
  beforeEach(() => {
    useAuthStore.getState().setAuth("fake-token", {
      id: "user-1",
      full_name: "Sarah Jenkins",
      email: "sarah@example.com",
    });
  });

  it("renders Publishing Queue summary cards, WebSocket live badge, and job actions", async () => {
    renderWithRouter(`/workspace/${ORG_ID}/publishing`);
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Publishing Queue" })).toBeInTheDocument();
      expect(screen.getByText("WebSocket Live")).toBeInTheDocument();
      expect(screen.getByText("Q1 Product Roadmap Webinar")).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /Retry Failed/i })).toBeInTheDocument();
    });
  });

  it("renders Real-Time Publishing Progress with partial results and opens Retry modal", async () => {
    renderWithRouter(`/workspace/${ORG_ID}/publishing/jobs/${JOB_ID}`);
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Real-Time Publishing Progress" })).toBeInTheDocument();
      expect(screen.getByText("1 / 2")).toBeInTheDocument();
      expect(screen.getByText("View Post")).toBeInTheDocument();
    });
    fireEvent.click(screen.getByRole("button", { name: /Retry Eligible Accounts/i }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    expect(screen.getByText("Retry Failed Targets")).toBeInTheDocument();
  });
});
