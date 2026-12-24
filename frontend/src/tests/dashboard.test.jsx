import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ThemeProvider from "@/components/theme/ThemeProvider";
import AppRoutes from "@/routes/AppRoutes";
import { auditService } from "@/services/auditService";
import { organizationService } from "@/services/organizationService";
import { permissionService } from "@/services/permissionService";
import { useAuthStore } from "@/stores/authStore";
import { useUiStore } from "@/stores/uiStore";
import { useWorkspaceStore } from "@/stores/workspaceStore";

function renderApp(initialEntries) {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });
  return render(
    <ThemeProvider>
      <QueryClientProvider client={queryClient}>
        <MemoryRouter initialEntries={initialEntries}>
          <AppRoutes />
        </MemoryRouter>
      </QueryClientProvider>
    </ThemeProvider>
  );
}

const ORG_A = {
  id: "11111111-1111-1111-1111-111111111111",
  name: "Alpha Studio",
  slug: "alpha-studio",
  organization_type: "MARKETING_AGENCY",
  timezone: "UTC",
  status: "ACTIVE",
  current_role: "OWNER",
};

describe("Step 06 SocialPilot Dashboard & Layout", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    localStorage.clear();
    sessionStorage.clear();
    document.documentElement.classList.remove("dark");
    useUiStore.setState({
      theme: "light",
      hasExplicitTheme: false,
      sidebarCollapsed: false,
      mobileDrawerOpen: false,
    });
    useWorkspaceStore.getState().clearWorkspace();
    useAuthStore.setState({
      accessToken: "tok-owner",
      user: { id: "u1", full_name: "Elena Rostova", email: "elena@example.com" },
      isAuthenticated: true,
      isInitialized: true,
    });
    vi.spyOn(organizationService, "listOrganizations").mockResolvedValue([ORG_A]);
    vi.spyOn(organizationService, "getOrganization").mockResolvedValue(ORG_A);
    vi.spyOn(auditService, "listAuditLogs").mockResolvedValue({
      items: [
        {
          id: "log-1",
          action: "ORGANIZATION_CREATED",
          actor_name: "Elena Rostova",
          created_at: "2026-12-19T10:00:00Z",
        },
      ],
      total: 1,
      page: 1,
      page_size: 6,
      total_pages: 1,
    });
    vi.spyOn(auditService, "listMyAuditLogs").mockResolvedValue({
      items: [],
      total: 0,
      page: 1,
      page_size: 6,
      total_pages: 1,
    });
  });

  it("renders Owner dashboard with all 5 navigation groups, KPI cards, empty states, and real activity", async () => {
    vi.spyOn(permissionService, "getMyEffectivePermissions").mockResolvedValue({
      organization_id: ORG_A.id,
      membership_id: "m1",
      role: "OWNER",
      is_owner: true,
      permissions: [
        "posts.create",
        "posts.view",
        "social_accounts.view",
        "social_accounts.connect",
        "campaigns.view",
        "analytics.read",
        "reports.read",
        "members.view",
        "audit.members.view",
      ],
    });

    renderApp([`/workspace/${ORG_A.id}`]);

    expect(await screen.findByRole("heading", { name: "Alpha Studio" })).toBeInTheDocument();
    expect(screen.getByText("Connected Social Accounts", { selector: "span" })).toBeInTheDocument();
    expect(screen.getByText("Scheduled Posts")).toBeInTheDocument();
    expect(screen.getByText("Published Posts")).toBeInTheDocument();
    expect(screen.getByText("Active Campaigns")).toBeInTheDocument();
    expect(screen.getByText("No analytics data yet")).toBeInTheDocument();
    expect(screen.getByText("No social accounts connected")).toBeInTheDocument();
    expect(screen.getByText("No scheduled posts")).toBeInTheDocument();
    expect(await screen.findByText(/organization created/i)).toBeInTheDocument();

    // All 5 nav groups visible
    expect(screen.getByText("Team Members")).toBeInTheDocument();
    expect(screen.getByText("Audit Logs")).toBeInTheDocument();
    expect(screen.getByText("Settings")).toBeInTheDocument();
    // Removed legacy clutter
    expect(screen.queryByText(/member classification/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/workspace slug/i)).not.toBeInTheDocument();
  });

  it("filters sidebar navigation for Admin and Member based on effective permissions", async () => {
    vi.spyOn(organizationService, "getOrganization").mockResolvedValue({
      ...ORG_A,
      current_role: "ADMIN",
    });
    vi.spyOn(permissionService, "getMyEffectivePermissions").mockResolvedValue({
      organization_id: ORG_A.id,
      membership_id: "m2",
      role: "ADMIN",
      is_owner: false,
      permissions: ["organization.view", "members.view", "posts.view"],
    });

    const { unmount } = renderApp([`/workspace/${ORG_A.id}`]);
    expect(await screen.findByText("Team Members")).toBeInTheDocument();
    expect(screen.queryByText("Audit Logs")).not.toBeInTheDocument();
    expect(screen.queryByText("Settings")).not.toBeInTheDocument();
    unmount();

    // Ordinary Member without admin permissions
    vi.spyOn(organizationService, "getOrganization").mockResolvedValue({
      ...ORG_A,
      current_role: "MEMBER",
    });
    vi.spyOn(permissionService, "getMyEffectivePermissions").mockResolvedValue({
      organization_id: ORG_A.id,
      membership_id: "m3",
      role: "MEMBER",
      is_owner: false,
      permissions: ["organization.view", "audit.self.view", "posts.view"],
    });

    renderApp([`/workspace/${ORG_A.id}`]);
    expect(await screen.findByText("All Posts")).toBeInTheDocument();
    expect(screen.queryByText("Team Members")).not.toBeInTheDocument();
    expect(screen.queryByText("Audit Logs")).not.toBeInTheDocument();
    expect(screen.queryByText("Settings")).not.toBeInTheDocument();
    expect(screen.queryByText("Administration")).not.toBeInTheDocument();
  });

  it("supports sidebar collapse, light/dark theme switching, and profile dropdown", async () => {
    const user = userEvent.setup();
    vi.spyOn(permissionService, "getMyEffectivePermissions").mockResolvedValue({
      organization_id: ORG_A.id,
      membership_id: "m1",
      role: "OWNER",
      is_owner: true,
      permissions: ["posts.create"],
    });

    renderApp([`/workspace/${ORG_A.id}`]);
    expect(await screen.findByRole("heading", { name: "Alpha Studio" })).toBeInTheDocument();

    // Toggle sidebar collapse
    await user.click(screen.getByRole("button", { name: /collapse sidebar/i }));
    expect(localStorage.getItem("socialpilot_sidebar_collapsed")).toBe("true");
    expect(screen.getByRole("button", { name: /expand sidebar/i })).toBeInTheDocument();

    // Toggle dark theme
    await user.click(screen.getByRole("button", { name: /switch to dark mode/i }));
    await waitFor(() => {
      expect(document.documentElement.classList.contains("dark")).toBe(true);
    });
    expect(localStorage.getItem("socialpilot_theme")).toBe("dark");

    // Open profile dropdown
    await user.click(screen.getByRole("button", { name: /open profile menu/i }));
    expect(screen.getByRole("menuitem", { name: /my profile/i })).toBeInTheDocument();
    expect(screen.getByRole("menuitem", { name: /account settings/i })).toBeInTheDocument();
    expect(screen.getByRole("menuitem", { name: /active sessions/i })).toBeInTheDocument();
    expect(screen.getByRole("menuitem", { name: /switch workspace/i })).toBeInTheDocument();
    expect(screen.getByRole("menuitem", { name: /logout/i })).toBeInTheDocument();
  });
});
