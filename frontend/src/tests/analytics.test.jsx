import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import AnalyticsPage from "@/pages/AnalyticsPage";
import ReportsPage from "@/pages/ReportsPage";
import { useAuthStore } from "@/stores/authStore";

const ORG_ID = "11111111-1111-1111-1111-111111111111";

vi.mock("@/services/analyticsService", () => ({
  analyticsService: {
    getOverview: vi.fn().mockResolvedValue({
      date_from: "2026-12-01",
      date_to: "2026-12-22",
      timezone: "America/New_York",
      last_synced_at: "2026-12-22T12:00:00Z",
      kpis: {
        impressions: { value: 14500, previous_value: 12000, change_percent: 20.8, availability: "AVAILABLE" },
        reach: { value: null, previous_value: null, change_percent: null, availability: "UNAVAILABLE", reason: "Reach is not available across all connected platforms." },
        engagements: { value: 640, previous_value: 500, change_percent: 28.0, availability: "AVAILABLE" },
        engagement_rate: { value: 4.41, previous_value: 4.17, change_percent: 5.76, availability: "AVAILABLE" },
        follower_growth: { value: null, previous_value: null, change_percent: null, availability: "UNAVAILABLE", reason: "Requires at least two follower snapshots." },
        published_posts: { value: 8, previous_value: 6, change_percent: 33.3, availability: "AVAILABLE" },
      },
      trends: [
        { date: "2026-12-20", impressions: 7000, reach: null, engagements: 300 },
        { date: "2026-12-21", impressions: 7500, reach: null, engagements: 340 },
      ],
      platform_breakdown: [
        { platform: "LINKEDIN", connected_accounts: 1, published_posts: 5, impressions: 10000, engagements: 420, engagement_rate: 4.2 },
      ],
      publishing_summary: { total_requests: 8, total_targets: 8, successful_targets: 8, failed_targets: 0 },
      top_posts: [],
      coverage_notes: ["Unavailable metrics are shown as N/A rather than zero."],
    }),
    getAccountAnalyticsList: vi.fn().mockResolvedValue([]),
    getSyncStatus: vi.fn().mockResolvedValue({
      overall_status: "UP_TO_DATE",
      cooldown_seconds: 900,
      accounts: [],
      recent_jobs: [],
      stale_warning: null,
    }),
    listReports: vi.fn().mockResolvedValue({
      items: [
        {
          id: "22222222-2222-2222-2222-222222222222",
          organization_id: "11111111-1111-1111-1111-111111111111",
          name: "December Executive Report",
          report_type: "ORGANIZATION_PERFORMANCE",
          file_format: "PDF",
          status: "READY",
          date_from: "2026-12-01",
          date_to: "2026-12-22",
          timezone: "America/New_York",
          file_size_bytes: 24576,
          created_at: "2026-12-22T12:00:00Z",
        },
      ],
      total: 1,
      page: 1,
      page_size: 20,
    }),
  },
}));

function renderWithProviders(ui, initialPath) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[initialPath]}>
        <Routes>
          <Route path="/workspace/:organizationId/analytics" element={ui} />
          <Route path="/workspace/:organizationId/reports" element={ui} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>
  );
}

describe("Analytics & Reporting Module", () => {
  beforeEach(() => {
    globalThis.ResizeObserver = class ResizeObserver {
      observe() {}
      unobserve() {}
      disconnect() {}
    };
    useAuthStore.setState({
      currentOrganization: { id: ORG_ID, name: "Acme", timezone: "America/New_York", current_role: "OWNER" },
      myPermissions: {
        role: "OWNER",
        is_owner: true,
        permissions: [
          "analytics.read",
          "analytics.organization.read",
          "analytics.platform.read",
          "analytics.account.read",
          "analytics.post.read",
          "analytics.campaign.read",
          "analytics.publishing.read",
          "analytics.refresh",
          "analytics.compare",
          "reports.read",
          "reports.organization.read",
          "reports.create",
          "reports.download.pdf",
          "reports.download.csv",
          "reports.download.excel",
          "reports.retry",
          "reports.delete",
        ],
      },
    });
  });

  it("renders analytics KPIs and shows N/A for unavailable metrics", async () => {
    renderWithProviders(<AnalyticsPage />, `/workspace/${ORG_ID}/analytics`);
    expect(await screen.findByText("Analytics & Performance")).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText("14,500")).toBeInTheDocument();
      expect(screen.getAllByText("N/A").length).toBeGreaterThanOrEqual(2);
    });
  });

  it("renders reports history table with download button for READY reports", async () => {
    renderWithProviders(<ReportsPage />, `/workspace/${ORG_ID}/reports`);
    expect(await screen.findByText("December Executive Report")).toBeInTheDocument();
    expect(screen.getByText("Download")).toBeInTheDocument();
  });

  it("blocks analytics page when analytics.read permission is missing", async () => {
    useAuthStore.setState({
      myPermissions: { role: "MEMBER", is_owner: false, permissions: [] },
    });
    renderWithProviders(<AnalyticsPage />, `/workspace/${ORG_ID}/analytics`);
    expect(await screen.findByText("Analytics Access Restricted")).toBeInTheDocument();
  });

  it("hides unauthorized analytics tabs and report download formats for restricted member", async () => {
    useAuthStore.setState({
      currentOrganization: { id: ORG_ID, name: "Acme", timezone: "America/New_York", current_role: "MEMBER" },
      myPermissions: {
        role: "MEMBER",
        is_owner: false,
        permissions: ["analytics.read", "analytics.account.read", "reports.read"],
      },
    });
    const { unmount } = renderWithProviders(<AnalyticsPage />, `/workspace/${ORG_ID}/analytics`);
    expect(await screen.findByText("Analytics & Performance")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Accounts" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Overview" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Refresh Data" })).not.toBeInTheDocument();
    unmount();

    renderWithProviders(<ReportsPage />, `/workspace/${ORG_ID}/reports`);
    expect(await screen.findByText("December Executive Report")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /download/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /generate report/i })).not.toBeInTheDocument();
  });
});
