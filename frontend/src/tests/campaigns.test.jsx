import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import CampaignsDashboardPage from "@/pages/CampaignsDashboardPage";
import CampaignDetailsPage from "@/pages/CampaignDetailsPage";
import { useAuthStore } from "@/stores/authStore";

const ORG_ID = "11111111-1111-1111-1111-111111111111";
const CAMP_ID = "33333333-3333-3333-3333-333333333333";

vi.mock("@/hooks/usePermissions", () => ({
  useMyEffectivePermissions: () => ({
    data: {
      role: "OWNER",
      is_owner: true,
      permissions: [
        "campaigns.view",
        "campaigns.create",
        "campaigns.edit",
        "campaigns.pause",
        "campaigns.resume",
        "campaigns.archive",
        "campaigns.assign_members",
        "campaigns.manage_accounts",
        "campaigns.manage_posts",
        "posts.create",
      ],
    },
  }),
}));

vi.mock("@/hooks/useOrganizations", () => ({
  useOrganizations: () => ({ data: [{ id: ORG_ID, name: "Northstar Digital", timezone: "America/New_York", current_role: "OWNER" }] }),
  useOrganization: () => ({ data: { id: ORG_ID, name: "Northstar Digital", timezone: "America/New_York", current_role: "OWNER" } }),
  useOrganizationMembers: () => ({ data: [] }),
  useAuthenticatedLogoUrl: () => null,
}));

vi.mock("@/hooks/useSocialAccounts", () => ({
  useSocialAccounts: () => ({ data: [] }),
}));

vi.mock("@/hooks/usePublishing", () => ({
  usePublishingWebSocket: () => ({ connectionState: "connected" }),
  usePosts: () => ({ data: [] }),
}));

vi.mock("@/hooks/useCalendar", () => ({
  useCalendarEvents: () => ({ data: { events: [] } }),
}));

const SAMPLE_CAMPAIGN = {
  id: CAMP_ID,
  name: "Q1 Product Launch — SocialPilot 4.0",
  description: "Organic launch campaign across LinkedIn and Instagram.",
  objective: "PRODUCT_LAUNCH",
  start_date: "2026-12-20",
  end_date: "2027-01-20",
  timezone: "America/New_York",
  status: "ACTIVE",
  version: 1,
  members: [],
  social_accounts: [{ id: "ca-1", social_account_id: "acc-1", platform: "LINKEDIN", account_name: "Northstar LinkedIn", status: "CONNECTED" }],
  stats: { total_posts: 10, draft_posts: 2, scheduled_posts: 3, published_posts: 5, failed_posts: 0, completion_percent: 50 },
};

vi.mock("@/hooks/useCampaigns", () => ({
  useCampaigns: () => ({
    isLoading: false,
    isError: false,
    data: {
      total: 1,
      page: 1,
      page_size: 12,
      summary: { total: 1, active: 1, planned: 0, completed: 0 },
      items: [SAMPLE_CAMPAIGN],
    },
  }),
  useCampaign: () => ({ isLoading: false, isError: false, data: SAMPLE_CAMPAIGN }),
  useCampaignPosts: () => ({ data: { items: [], total: 0 } }),
  useCampaignActivity: () => ({ data: [] }),
  useCampaignPendingImpact: () => ({
    data: { held_or_pending_jobs: 3, in_flight_jobs: 0, published_jobs: 5, upcoming_held_jobs: 3, missed_held_jobs: 0, active_recurrences: 0 },
  }),
  useCampaignMutations: () => ({
    pauseCampaign: { isPending: false, mutateAsync: vi.fn() },
    resumeCampaign: { isPending: false, mutateAsync: vi.fn() },
    archiveCampaign: { isPending: false, mutateAsync: vi.fn() },
    associatePosts: { isPending: false, mutateAsync: vi.fn() },
    removePost: { isPending: false, mutateAsync: vi.fn() },
    assignMembers: { isPending: false, mutateAsync: vi.fn() },
    removeMember: { isPending: false, mutateAsync: vi.fn() },
    updateAccounts: { isPending: false, mutateAsync: vi.fn() },
  }),
}));

function renderRoute(path) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/workspace/:organizationId/campaigns" element={<CampaignsDashboardPage />} />
          <Route path="/workspace/:organizationId/campaigns/:campaignId" element={<CampaignDetailsPage />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>
  );
}

describe("Step 11 Campaign Management UI", () => {
  beforeEach(() => {
    useAuthStore.getState().setAuth("fake-token", { id: "u-1", full_name: "Elena", email: "elena@example.com" });
  });

  it("renders Campaigns Dashboard with summary cards and campaign card", async () => {
    renderRoute(`/workspace/${ORG_ID}/campaigns`);
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Campaigns" })).toBeInTheDocument();
      expect(screen.getByText("Q1 Product Launch — SocialPilot 4.0")).toBeInTheDocument();
      expect(screen.getByText("50%")).toBeInTheDocument();
    });
  });

  it("renders Campaign Details tabs and opens Pause Campaign dialog", async () => {
    renderRoute(`/workspace/${ORG_ID}/campaigns/${CAMP_ID}`);
    await waitFor(() => {
      expect(screen.getByText("Q1 Product Launch — SocialPilot 4.0")).toBeInTheDocument();
      expect(screen.getByRole("tab", { name: "Overview" })).toBeInTheDocument();
      expect(screen.getByRole("tab", { name: "Posts" })).toBeInTheDocument();
      expect(screen.getByRole("tab", { name: "Calendar" })).toBeInTheDocument();
    });
    fireEvent.click(screen.getByRole("button", { name: /Pause/i }));
    expect(screen.getByText("Pause Campaign?")).toBeInTheDocument();
    expect(screen.getByText("Pending Publications Held")).toBeInTheDocument();
  });
});
