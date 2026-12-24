import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import AppRoutes from "@/routes/AppRoutes";
import { auditService } from "@/services/auditService";
import { organizationService } from "@/services/organizationService";
import { permissionService } from "@/services/permissionService";
import { useAuthStore } from "@/stores/authStore";
import { useWorkspaceStore } from "@/stores/workspaceStore";

function renderApp(initialEntries) {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={initialEntries}>
        <AppRoutes />
      </MemoryRouter>
    </QueryClientProvider>
  );
}

const ORG_ID = "11111111-1111-1111-1111-111111111111";

const CATALOG_MOCK = {
  categories: ["User Management", "Content Management", "Audit Logs"],
  permissions: [
    {
      id: "p1",
      permission_key: "members.view",
      display_name: "View Members",
      description: "View organization members.",
      category: "User Management",
      applicable_roles: ["OWNER", "ADMIN"],
      is_active: true,
      is_delegable: true,
      is_owner_only: false,
      is_future: false,
    },
    {
      id: "p2",
      permission_key: "posts.view",
      display_name: "View Posts",
      description: "View drafts and scheduled posts.",
      category: "Content Management",
      applicable_roles: ["OWNER", "ADMIN", "MEMBER"],
      is_active: true,
      is_delegable: true,
      is_owner_only: false,
      is_future: true,
    },
    {
      id: "p3",
      permission_key: "posts.create",
      display_name: "Create Posts",
      description: "Create new social media drafts.",
      category: "Content Management",
      applicable_roles: ["OWNER", "ADMIN", "MEMBER"],
      is_active: true,
      is_delegable: true,
      is_owner_only: false,
      is_future: true,
    },
    {
      id: "p4",
      permission_key: "audit.self.view",
      display_name: "View Own Activity History",
      description: "View your own activity.",
      category: "Audit Logs",
      applicable_roles: ["OWNER", "ADMIN", "MEMBER"],
      is_active: true,
      is_delegable: true,
      is_owner_only: false,
      is_future: false,
    },
  ],
};

describe("Step 05 RBAC, Permission Drawer, and Audit Logs UI", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    sessionStorage.clear();
    localStorage.clear();
    useWorkspaceStore.getState().clearWorkspace();
    useAuthStore.setState({
      accessToken: "token-owner",
      user: { id: "u-owner", full_name: "Owner User", email: "owner@example.com" },
      isAuthenticated: true,
      isInitialized: true,
    });
    vi.spyOn(organizationService, "listOrganizations").mockResolvedValue([
      {
        id: ORG_ID,
        name: "Alpha Studio",
        slug: "alpha-studio",
        organization_type: "MARKETING_AGENCY",
        timezone: "UTC",
        status: "ACTIVE",
        current_role: "OWNER",
      },
    ]);
    vi.spyOn(organizationService, "getOrganization").mockResolvedValue({
      id: ORG_ID,
      name: "Alpha Studio",
      slug: "alpha-studio",
      organization_type: "MARKETING_AGENCY",
      timezone: "UTC",
      status: "ACTIVE",
      current_role: "OWNER",
    });
  });

  it("renders Team Members summary cards, filters, and updates permissions via drawer", async () => {
    const user = userEvent.setup();
    vi.spyOn(permissionService, "getMyEffectivePermissions").mockResolvedValue({
      organization_id: ORG_ID,
      membership_id: "m-owner",
      role: "OWNER",
      is_owner: true,
      permissions: ["members.view", "members.invite", "members.suspend", "members.remove", "members.permissions.manage"],
    });
    vi.spyOn(permissionService, "getCatalog").mockResolvedValue(CATALOG_MOCK);
    vi.spyOn(permissionService, "listTemplates").mockResolvedValue([
      {
        id: "t-cc",
        name: "Content Creator Default",
        slug: "content_creator",
        applicable_role: "MEMBER",
        applicable_member_type: "CONTENT_CREATOR",
        description: "Creator template",
        is_system: true,
        permission_keys: ["posts.view", "posts.create"],
      },
    ]);
    vi.spyOn(organizationService, "listMembersPaginated").mockResolvedValue({
      items: [
        {
          id: "m-owner",
          organization_id: ORG_ID,
          user_id: "u-owner",
          full_name: "Owner User",
          email: "owner@example.com",
          role: "OWNER",
          member_type: null,
          status: "ACTIVE",
          joined_at: "2026-12-01T00:00:00Z",
          permission_count: 38,
        },
        {
          id: "m-member",
          organization_id: ORG_ID,
          user_id: "u-member",
          full_name: "Jane Creator",
          email: "jane@example.com",
          role: "MEMBER",
          member_type: "CONTENT_CREATOR",
          status: "ACTIVE",
          joined_at: "2026-12-02T00:00:00Z",
          permission_count: 1,
        },
      ],
      total: 2,
      page: 1,
      page_size: 10,
      total_pages: 1,
      summary: {
        total_members: 2,
        administrators: 0,
        active_members: 2,
        suspended_members: 0,
      },
    });
    vi.spyOn(permissionService, "getMemberPermissions").mockResolvedValue({
      organization_id: ORG_ID,
      membership_id: "m-member",
      user_id: "u-member",
      full_name: "Jane Creator",
      email: "jane@example.com",
      role: "MEMBER",
      member_type: "CONTENT_CREATOR",
      status: "ACTIVE",
      is_owner: false,
      permissions: ["posts.view"],
      editable: true,
      delegable_permissions: ["posts.view", "posts.create", "audit.self.view"],
    });
    const updatePermSpy = vi
      .spyOn(permissionService, "updateMemberPermissions")
      .mockResolvedValue({
        organization_id: ORG_ID,
        membership_id: "m-member",
        permissions: ["posts.view", "posts.create"],
      });

    renderApp([`/workspace/${ORG_ID}/members`]);

    expect(await screen.findByRole("heading", { name: /team members/i })).toBeInTheDocument();
    expect(await screen.findByText("Jane Creator")).toBeInTheDocument();

    // Open View Details sheet for Jane Creator, then open Permission Drawer
    const viewButtons = screen.getAllByRole("button", { name: /view/i });
    await user.click(viewButtons[1]);
    await user.click(await screen.findByRole("button", { name: /permissions/i }));

    expect(await screen.findByRole("heading", { name: /permission management/i })).toBeInTheDocument();
    const createCheckbox = await screen.findByLabelText(/create posts/i);
    await user.click(createCheckbox);

    await user.click(screen.getByRole("button", { name: /save permissions/i }));
    const confirmDialog = await screen.findByRole("alertdialog");
    await user.click(within(confirmDialog).getByRole("button", { name: /save permissions/i }));

    await waitFor(() => {
      expect(updatePermSpy).toHaveBeenCalledWith(ORG_ID, "m-member", {
        permission_keys: ["posts.view", "posts.create"],
        template_id: null,
      });
    });
  });

  it("hides unauthorized member management routes for ordinary Members", async () => {
    useAuthStore.setState({
      accessToken: "token-member",
      user: { id: "u-member", full_name: "Jane Creator", email: "jane@example.com" },
      isAuthenticated: true,
      isInitialized: true,
    });
    vi.spyOn(organizationService, "getOrganization").mockResolvedValue({
      id: ORG_ID,
      name: "Alpha Studio",
      slug: "alpha-studio",
      organization_type: "MARKETING_AGENCY",
      timezone: "UTC",
      status: "ACTIVE",
      current_role: "MEMBER",
    });
    vi.spyOn(permissionService, "getMyEffectivePermissions").mockResolvedValue({
      organization_id: ORG_ID,
      membership_id: "m-member",
      role: "MEMBER",
      is_owner: false,
      permissions: ["organization.view", "audit.self.view"],
    });

    renderApp([`/workspace/${ORG_ID}/members`]);
    expect(await screen.findByText(/access restricted/i)).toBeInTheDocument();
  });

  it("renders Audit Logs page with filters and permission diff details", async () => {
    const user = userEvent.setup();
    vi.spyOn(permissionService, "getMyEffectivePermissions").mockResolvedValue({
      organization_id: ORG_ID,
      membership_id: "m-owner",
      role: "OWNER",
      is_owner: true,
      permissions: ["audit.members.view", "audit.members.export", "members.view"],
    });
    vi.spyOn(organizationService, "listMembers").mockResolvedValue([]);
    vi.spyOn(auditService, "listAuditLogs").mockResolvedValue({
      items: [
        {
          id: "log-1",
          organization_id: ORG_ID,
          actor_user_id: "u-owner",
          actor_role_at_event: "OWNER",
          actor_name: "Owner User",
          actor_email: "owner@example.com",
          action: "PERMISSIONS_UPDATED",
          resource_type: "membership_permissions",
          resource_id: "m-member",
          outcome: "success",
          old_values: { permissions: ["posts.view"] },
          new_values: { permissions: ["posts.view", "posts.create"] },
          metadata: {},
          created_at: "2026-12-19T08:00:00Z",
        },
      ],
      total: 1,
      page: 1,
      page_size: 15,
      total_pages: 1,
    });
    vi.spyOn(auditService, "getAuditLogDetail").mockResolvedValue({
      id: "log-1",
      organization_id: ORG_ID,
      actor_user_id: "u-owner",
      actor_role_at_event: "OWNER",
      actor_name: "Owner User",
      actor_email: "owner@example.com",
      action: "PERMISSIONS_UPDATED",
      resource_type: "membership_permissions",
      resource_id: "m-member",
      outcome: "success",
      old_values: { permissions: ["posts.view"] },
      new_values: { permissions: ["posts.view", "posts.create"] },
      metadata: {},
      request_id: "req-123",
      created_at: "2026-12-19T08:00:00Z",
    });

    renderApp([`/workspace/${ORG_ID}/audit-logs`]);

    expect(await screen.findByRole("heading", { name: /audit logs/i })).toBeInTheDocument();
    expect(await screen.findByText("Permissions Updated")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /export csv/i })).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /^view$/i }));
    expect(await screen.findByRole("heading", { name: /audit event details/i })).toBeInTheDocument();
    expect(await screen.findByText("+ posts.create")).toBeInTheDocument();
  });
});
