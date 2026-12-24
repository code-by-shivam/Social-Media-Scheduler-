import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ThemeProvider from "@/components/theme/ThemeProvider";
import AppRoutes from "@/routes/AppRoutes";
import { organizationService } from "@/services/organizationService";
import { permissionService } from "@/services/permissionService";
import * as socialAccountService from "@/services/socialAccountService";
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

const ORG_ID = "11111111-1111-1111-1111-111111111111";
const ORG = {
  id: ORG_ID,
  name: "Northstar Digital",
  slug: "northstar-digital",
  organization_type: "MARKETING_AGENCY",
  timezone: "UTC",
  status: "ACTIVE",
  current_role: "OWNER",
};

const SAMPLE_ACCOUNTS = [
  {
    id: "acc-1",
    organization_id: ORG_ID,
    platform: "LINKEDIN",
    provider: "composio",
    account_name: "Northstar LinkedIn Page",
    username: "northstardigital",
    account_type: "profile",
    status: "CONNECTED",
    connected_by_name: "Sarah Jenkins",
    capabilities: { can_publish: true, can_read_profile: true, target_eligible: true },
    connected_at: new Date().toISOString(),
    last_synced_at: new Date().toISOString(),
    assigned_member_count: 2,
    allowed_actions: ["view", "sync", "reconnect", "disconnect", "assign", "manage"],
  },
  {
    id: "acc-2",
    organization_id: ORG_ID,
    platform: "TWITTER",
    provider: "composio",
    account_name: "Northstar X",
    username: "northstar_x",
    account_type: "profile",
    status: "RECONNECT_REQUIRED",
    connected_by_name: "Sarah Jenkins",
    capabilities: { can_publish: false, can_read_profile: true, target_eligible: true },
    connected_at: new Date().toISOString(),
    last_synced_at: new Date().toISOString(),
    assigned_member_count: 1,
    allowed_actions: ["view", "sync", "reconnect", "disconnect", "assign", "manage"],
  },
];

describe("Step 07 Social Accounts UI & Access Control", () => {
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
      user: { id: "u1", full_name: "Sarah Jenkins", email: "sarah@example.com" },
      isAuthenticated: true,
      isInitialized: true,
    });
    vi.spyOn(organizationService, "listOrganizations").mockResolvedValue([ORG]);
    vi.spyOn(organizationService, "getOrganization").mockResolvedValue(ORG);
    vi.spyOn(permissionService, "getMyEffectivePermissions").mockResolvedValue({
      role: "OWNER",
      is_owner: true,
      permissions: [
        "social_accounts.view",
        "social_accounts.connect",
        "social_accounts.sync",
        "social_accounts.reconnect",
        "social_accounts.disconnect",
        "social_accounts.assign",
        "social_accounts.manage",
      ],
    });
    vi.spyOn(socialAccountService, "listSocialAccounts").mockResolvedValue({
      items: SAMPLE_ACCOUNTS,
      total: 2,
      page: 1,
      page_size: 50,
      total_pages: 1,
      summary: {
        total_accounts: 2,
        connected_accounts: 1,
        needs_attention: 1,
        disconnected_accounts: 0,
        platforms_count: 2,
      },
    });
    vi.spyOn(socialAccountService, "listSupportedPlatforms").mockResolvedValue({
      items: [
        {
          platform: "LINKEDIN",
          display_name: "LinkedIn",
          toolkit_slug: "linkedin",
          account_target_label: "LinkedIn Profile",
          requires_custom_credentials: false,
          configured: true,
          description: "Connect LinkedIn",
          connected_count: 1,
        },
        {
          platform: "TWITTER",
          display_name: "X / Twitter",
          toolkit_slug: "twitter",
          account_target_label: "X / Twitter Account",
          requires_custom_credentials: true,
          configured: false,
          configuration_reason: "Requires custom Developer OAuth auth configuration.",
          description: "Connect X",
          connected_count: 1,
        },
      ],
    });
  });

  it("renders Owner Social Accounts page, filters, grid/list toggle, and Connect dialog", async () => {
    const user = userEvent.setup();
    renderApp([`/workspace/${ORG_ID}/social-accounts`]);

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Social Accounts" })).toBeInTheDocument();
      expect(screen.getByText("Northstar LinkedIn Page")).toBeInTheDocument();
    });
    expect(screen.getByText("Total Accounts")).toBeInTheDocument();
    expect(screen.getByText("Northstar X")).toBeInTheDocument();

    // Switch to List view
    await user.click(screen.getByRole("button", { name: "List view" }));
    expect(screen.getByRole("table")).toBeInTheDocument();

    // Open Connect Account dialog
    await user.click(screen.getByRole("button", { name: /Connect Account/i }));
    await waitFor(() => {
      expect(screen.getByText("Connect a Social Account")).toBeInTheDocument();
    });
    expect(screen.getByRole("button", { name: /Connect LinkedIn/i })).toBeEnabled();
    expect(screen.getByRole("button", { name: /Configuration Required/i })).toBeDisabled();
  });

  it("opens Manage Account Access drawer and saves assignments", async () => {
    const user = userEvent.setup();
    vi.spyOn(socialAccountService, "getAccountAssignments").mockResolvedValue({
      account: SAMPLE_ACCOUNTS[0],
      members: [
        {
          membership_id: "m-owner",
          user_id: "u1",
          full_name: "Sarah Jenkins",
          email: "sarah@example.com",
          role: "OWNER",
          assigned: true,
          is_inherent: true,
          can_modify: false,
        },
        {
          membership_id: "m-member",
          user_id: "u2",
          full_name: "Alex Rivera",
          email: "alex@example.com",
          role: "MEMBER",
          member_type: "CONTENT_CREATOR",
          assigned: false,
          is_inherent: false,
          can_modify: true,
        },
      ],
    });
    const updateSpy = vi
      .spyOn(socialAccountService, "updateAccountAssignments")
      .mockResolvedValue({ account: SAMPLE_ACCOUNTS[0], members: [] });

    renderApp([`/workspace/${ORG_ID}/social-accounts`]);
    await waitFor(() => {
      expect(screen.getAllByRole("button", { name: "Manage Access" }).length).toBeGreaterThan(0);
    });
    await user.click(screen.getAllByRole("button", { name: "Manage Access" })[0]);
    await waitFor(() => {
      expect(screen.getByText("Manage Account Access")).toBeInTheDocument();
    });

    await user.click(screen.getByText("Alex Rivera"));
    await user.click(screen.getByRole("button", { name: "Save Changes" }));

    await waitFor(() => {
      expect(updateSpy).toHaveBeenCalledWith(ORG_ID, "acc-1", ["m-member"]);
    });
  });

  it("renders Restricted Member View without admin KPI cards or Connect button", async () => {
    vi.spyOn(organizationService, "getOrganization").mockResolvedValue({
      ...ORG,
      current_role: "MEMBER",
    });
    vi.spyOn(permissionService, "getMyEffectivePermissions").mockResolvedValue({
      role: "MEMBER",
      is_owner: false,
      permissions: ["social_accounts.view"],
    });
    vi.spyOn(socialAccountService, "listSocialAccounts").mockResolvedValue({
      items: [{ ...SAMPLE_ACCOUNTS[0], allowed_actions: ["view"] }],
      total: 1,
      page: 1,
      page_size: 50,
      total_pages: 1,
      summary: {
        total_accounts: 1,
        connected_accounts: 1,
        needs_attention: 0,
        disconnected_accounts: 0,
        platforms_count: 1,
      },
    });

    renderApp([`/workspace/${ORG_ID}/social-accounts`]);
    await waitFor(() => {
      expect(screen.getByText("Northstar LinkedIn Page")).toBeInTheDocument();
    });
    expect(screen.queryByRole("button", { name: /Connect Account/i })).not.toBeInTheDocument();
    expect(screen.queryByText("Total Accounts")).not.toBeInTheDocument();
    expect(screen.getByText(/Create Post \(Upcoming\)/i)).toBeDisabled();
  });
});
