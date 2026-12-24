import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ContentCalendarPage from "@/pages/ContentCalendarPage";
import MobileCalendarView from "@/components/calendar/MobileCalendarView";
import { useAuthStore } from "@/stores/authStore";

const ORG_ID = "11111111-1111-1111-1111-111111111111";

vi.mock("@/hooks/usePermissions", () => ({
  useMyEffectivePermissions: () => ({
    data: {
      role: "OWNER",
      is_owner: true,
      permissions: ["posts.view", "posts.create", "posts.schedule", "posts.reschedule", "posts.cancel"],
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
    data: [
      { id: "acc-1", platform: "LINKEDIN", account_name: "Northstar LinkedIn", status: "CONNECTED" },
      { id: "acc-2", platform: "INSTAGRAM", account_name: "Northstar IG", status: "CONNECTED" },
    ],
  }),
}));

const SAMPLE_EVENT = {
  event_id: "job:job-1",
  job_id: "job-1",
  post_id: "post-1",
  is_preview: false,
  is_recurring: true,
  recurrence_frequency: "WEEKLY",
  title: "Weekly Analytics Benchmark",
  caption_preview: "Benchmark report is live",
  full_caption: "Benchmark report is live for Q4",
  scheduled_for: "2026-12-22T15:00:00Z",
  organization_timezone: "America/New_York",
  local_date: new Date().toISOString().slice(0, 10),
  local_time: "10:00",
  status: "SCHEDULED",
  approval_status: "NOT_REQUIRED",
  author_id: "u-1",
  author_name: "Elena Vance",
  platforms: ["LINKEDIN", "INSTAGRAM"],
  target_count: 2,
  targets: [
    { target_id: "t-1", social_account_id: "acc-1", account_name: "Northstar LinkedIn", platform: "LINKEDIN", status: "SCHEDULED" },
    { target_id: "t-2", social_account_id: "acc-2", account_name: "Northstar IG", platform: "INSTAGRAM", status: "SCHEDULED" },
  ],
  can_reschedule: true,
  can_cancel: true,
};

vi.mock("@/hooks/useCalendar", () => ({
  useCalendarWebSocket: () => ({ connectionState: "connected" }),
  useCalendarEvents: () => ({
    isLoading: false,
    isError: false,
    refetch: vi.fn(),
    data: {
      events: [SAMPLE_EVENT],
      total_events: 1,
      organization_timezone: "America/New_York",
    },
  }),
  useCalendarSummary: () => ({
    data: {
      total: 1,
      scheduled: 1,
      published: 0,
      pending_approval: 0,
      failed: 0,
      drafts: 1,
      recurring: 1,
    },
  }),
  useUnscheduledDrafts: () => ({
    isLoading: false,
    data: {
      total: 1,
      items: [
        {
          post_id: "draft-1",
          title: "Unscheduled Q1 Draft",
          caption_preview: "Draft post body",
          platforms: ["LINKEDIN"],
          target_account_ids: ["acc-1"],
          author_name: "Elena Vance",
          status: "DRAFT",
          approval_status: "NOT_REQUIRED",
        },
      ],
    },
  }),
  useCalendarMutations: () => ({
    checkConflicts: { isPending: false, mutateAsync: vi.fn() },
    duplicateAsDraft: { isPending: false, mutateAsync: vi.fn() },
    acknowledgeConflict: { isPending: false, mutateAsync: vi.fn() },
    invalidateAll: vi.fn(),
  }),
}));

vi.mock("@/hooks/usePublishing", () => ({
  usePublishingMutations: () => ({
    schedulePost: { isPending: false, mutateAsync: vi.fn() },
    rescheduleJob: { isPending: false, mutateAsync: vi.fn() },
    cancelJob: { isPending: false, mutateAsync: vi.fn() },
  }),
}));

function renderCalendar() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[`/workspace/${ORG_ID}/calendar`]}>
        <Routes>
          <Route path="/workspace/:organizationId/calendar" element={<ContentCalendarPage />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>
  );
}

describe("Step 10 Content Calendar UI", () => {
  beforeEach(() => {
    useAuthStore.getState().setAuth("fake-token", {
      id: "user-1",
      full_name: "Elena Vance",
      email: "elena@example.com",
    });
  });

  it("renders Content Calendar views, timezone pill, filters, and unscheduled drafts panel", async () => {
    renderCalendar();
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Content Calendar" })).toBeInTheDocument();
      expect(screen.getByText("America/New_York")).toBeInTheDocument();
      expect(screen.getByRole("tab", { name: "Month" })).toBeInTheDocument();
      expect(screen.getByRole("tab", { name: "Week" })).toBeInTheDocument();
      expect(screen.getByRole("tab", { name: "Day" })).toBeInTheDocument();
      expect(screen.getByRole("tab", { name: "List" })).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /Filters/i }));
    expect(screen.getByLabelText("Calendar filters")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Drafts \(1\)/i }));
    expect(screen.getByText("Unscheduled Q1 Draft")).toBeInTheDocument();
  });

  it("renders Mobile Calendar View with summary counters and selected-date agenda", () => {
    const onSelect = vi.fn();
    render(
      <MobileCalendarView
        events={[SAMPLE_EVENT]}
        summary={{ scheduled: 1, published: 4, pending_approval: 0, failed: 0 }}
        organizationTimezone="America/New_York"
        onSelectEvent={onSelect}
        onOpenFilters={vi.fn()}
      />
    );
    expect(screen.getByTestId("mobile-calendar-view")).toBeInTheDocument();
    expect(screen.getByText("Weekly Analytics Benchmark")).toBeInTheDocument();
    fireEvent.click(screen.getByText("Weekly Analytics Benchmark"));
    expect(onSelect).toHaveBeenCalledWith(SAMPLE_EVENT);
  });
});
