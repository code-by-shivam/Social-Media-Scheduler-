import { useMemo } from "react";
import {
  BarChart3,
  Bell,
  Building2,
  Calendar,
  FileSpreadsheet,
  Files,
  Layers,
  LayoutDashboard,
  Megaphone,
  PanelLeftClose,
  PanelLeftOpen,
  PenSquare,
  Plus,
  Send,
  Settings,
  Share2,
  ShieldCheck,
  Users,
  X,
} from "lucide-react";
import { Link } from "react-router-dom";
import NavigationGroup from "@/components/layout/NavigationGroup";
import WorkspaceSwitcher from "@/components/layout/WorkspaceSwitcher";
import { ROLE_LABELS } from "@/constants/organization";
import { useCurrentUser } from "@/hooks/useAuth";
import { useOrganizations } from "@/hooks/useOrganizations";
import { useMyEffectivePermissions } from "@/hooks/usePermissions";
import { useUiStore } from "@/stores/uiStore";

function getInitials(name = "") {
  return (
    name
      .split(" ")
      .filter(Boolean)
      .slice(0, 2)
      .map((part) => part[0]?.toUpperCase())
      .join("") || "U"
  );
}

export default function AppSidebar({ organizationId = null, currentOrg = null }) {
  const { data: user } = useCurrentUser();
  const { data: organizations = [] } = useOrganizations();
  const { data: myPermissions } = useMyEffectivePermissions(organizationId);
  const sidebarCollapsed = useUiStore((state) => state.sidebarCollapsed);
  const toggleSidebarCollapsed = useUiStore((state) => state.toggleSidebarCollapsed);
  const mobileDrawerOpen = useUiStore((state) => state.mobileDrawerOpen);
  const setMobileDrawerOpen = useUiStore((state) => state.setMobileDrawerOpen);

  const role = myPermissions?.role || currentOrg?.current_role;
  const isOwner = Boolean(myPermissions?.is_owner || role === "OWNER");
  const canCreateWorkspace =
    organizations.length === 0 || organizations.some((org) => org.current_role === "OWNER");

  const navigationGroups = useMemo(() => {
    if (!organizationId) {
      return [
        {
          title: "Workspaces",
          items: [
            { label: "All Workspaces", to: "/workspaces", icon: Building2, end: true },
            canCreateWorkspace && {
              label: "Create Workspace",
              to: "/workspaces/new",
              icon: Plus,
              end: true,
            },
          ].filter(Boolean),
        },
      ];
    }

    const permSet = new Set(myPermissions?.permissions || []);
    const has = (key) => isOwner || permSet.has(key);

    const groups = [
      {
        title: "Workspace",
        items: [
          {
            label: "Overview",
            to: `/workspace/${organizationId}`,
            icon: LayoutDashboard,
            end: true,
          },
          {
            label: "Notifications",
            to: `/workspace/${organizationId}/notifications`,
            icon: Bell,
          },
        ],
      },
      {
        title: "Content",
        items: [
          has("posts.create") && {
            label: "Create Post",
            to: `/workspace/${organizationId}/posts/new`,
            icon: PenSquare,
          },
          (has("publishing.history.view") || has("posts.view")) && {
            label: "Publishing Queue",
            to: `/workspace/${organizationId}/publishing`,
            icon: Layers,
          },
          has("posts.view") && {
            label: "All Posts",
            to: `/workspace/${organizationId}/posts`,
            icon: Files,
          },
          has("posts.view") && {
            label: "Content Calendar",
            to: `/workspace/${organizationId}/calendar`,
            icon: Calendar,
          },
        ].filter(Boolean),
      },
      {
        title: "Marketing",
        items: [
          has("social_accounts.view") && {
            label: "Social Accounts",
            to: `/workspace/${organizationId}/social-accounts`,
            icon: Share2,
          },
          has("campaigns.view") && {
            label: "Campaigns",
            to: `/workspace/${organizationId}/campaigns`,
            icon: Megaphone,
          },
        ].filter(Boolean),
      },
      {
        title: "Performance",
        items: [
          has("analytics.read") && {
            label: "Analytics",
            to: `/workspace/${organizationId}/analytics`,
            icon: BarChart3,
          },
          has("reports.read") && {
            label: "Reports",
            to: `/workspace/${organizationId}/reports`,
            icon: FileSpreadsheet,
          },
        ].filter(Boolean),
      },
      {
        title: "Administration",
        items: [
          has("members.view") && {
            label: "Team Members",
            to: `/workspace/${organizationId}/members`,
            icon: Users,
          },
          has("audit.members.view") && {
            label: "Audit Logs",
            to: `/workspace/${organizationId}/audit-logs`,
            icon: ShieldCheck,
          },
          has("organization.update") && {
            label: "Settings",
            to: `/workspace/${organizationId}/settings`,
            icon: Settings,
          },
        ].filter(Boolean),
      },
    ].filter(Boolean);

    return groups.filter((group) => group.items.length > 0);
  }, [organizationId, myPermissions, isOwner, canCreateWorkspace]);

  const renderSidebarBody = ({ collapsed, isMobile = false }) => (
    <div className="flex h-full flex-col overflow-x-hidden bg-sidebar text-sidebar-foreground">
      {/* Brand + Workspace Switcher */}
      <div
        className={`flex flex-col gap-2.5 border-b border-sidebar-border ${
          collapsed ? "items-center px-2 py-3" : "px-3 py-3"
        }`}
      >
        <div className={`flex items-center ${collapsed ? "justify-center" : "justify-between"}`}>
          <Link
            to={organizationId ? `/workspace/${organizationId}` : "/workspaces"}
            onClick={() => isMobile && setMobileDrawerOpen(false)}
            className="flex items-center gap-2.5"
            title="SocialPilot"
          >
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-sidebar-active text-sidebar-active-foreground">
              <Send className="h-4 w-4" />
            </div>
            {!collapsed && (
              <span className="text-[15px] font-semibold tracking-tight text-sidebar-foreground">
                SocialPilot
              </span>
            )}
          </Link>

          {isMobile && (
            <button
              type="button"
              onClick={() => setMobileDrawerOpen(false)}
              aria-label="Close navigation menu"
              className="flex h-8 w-8 items-center justify-center rounded-lg text-sidebar-muted transition-colors hover:bg-sidebar-hover hover:text-sidebar-foreground"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>

        <WorkspaceSwitcher
          organizationId={organizationId}
          currentOrg={currentOrg}
          collapsed={collapsed}
          onNavigate={() => isMobile && setMobileDrawerOpen(false)}
        />
      </div>

      {/* Navigation Groups */}
      <nav
        aria-label="Main navigation"
        className={`flex flex-1 flex-col gap-2.5 overflow-y-auto overflow-x-hidden [scrollbar-width:none] [&::-webkit-scrollbar]:hidden ${
          collapsed ? "items-center px-2 py-3" : "px-3 py-2.5"
        }`}
      >
        {navigationGroups.map((group, idx) => (
          <div key={group.title} className="w-full">
            {collapsed && idx > 0 && (
              <div className="mx-auto mb-3 w-6 border-t border-sidebar-border" />
            )}
            <NavigationGroup
              title={group.title}
              items={group.items}
              collapsed={collapsed}
              onNavigate={() => isMobile && setMobileDrawerOpen(false)}
            />
          </div>
        ))}
      </nav>

      {/* Bottom: Collapse Toggle + User Profile + Role */}
      <div
        className={`flex flex-col gap-1.5 border-t border-sidebar-border ${
          collapsed ? "items-center px-2 py-2.5" : "p-2.5"
        }`}
      >
        {!isMobile && (
          <button
            type="button"
            onClick={toggleSidebarCollapsed}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            className={`flex items-center gap-2.5 rounded-lg text-xs font-medium text-sidebar-muted transition-colors hover:bg-sidebar-hover hover:text-sidebar-foreground ${
              collapsed ? "h-10 w-10 justify-center" : "w-full px-2.5 py-1.5"
            }`}
          >
            {collapsed ? (
              <PanelLeftOpen className="h-4 w-4 shrink-0" />
            ) : (
              <>
                <PanelLeftClose className="h-4 w-4 shrink-0" />
                <span>Collapse sidebar</span>
              </>
            )}
          </button>
        )}

        <div
          className={`flex items-center gap-2.5 rounded-lg bg-sidebar-hover/80 ${
            collapsed ? "h-10 w-10 justify-center p-0" : "px-2.5 py-1.5"
          }`}
          title={
            collapsed
              ? `${user?.full_name || "User"}${role ? ` (${ROLE_LABELS[role] || role})` : ""}`
              : undefined
          }
        >
          <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-sidebar-active text-xs font-semibold text-sidebar-active-foreground">
            {getInitials(user?.full_name)}
          </div>
          {!collapsed && (
            <div className="min-w-0 flex-1">
              <p className="truncate text-xs font-medium text-sidebar-foreground">
                {user?.full_name || "User"}
              </p>
              <p className="truncate text-[11px] text-sidebar-muted">
                {role ? ROLE_LABELS[role] || role : "Account"}
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop Collapsible Sidebar */}
      <aside
        aria-label={sidebarCollapsed ? "Collapsed navigation" : "Sidebar navigation"}
        className={`hidden shrink-0 border-r border-sidebar-border bg-sidebar transition-[width] duration-150 md:sticky md:top-0 md:flex md:h-screen md:flex-col ${
          sidebarCollapsed ? "w-[72px]" : "w-[248px]"
        }`}
      >
        {renderSidebarBody({ collapsed: sidebarCollapsed })}
      </aside>

      {/* Mobile Off-Canvas Navigation Drawer */}
      {mobileDrawerOpen && (
        <div className="fixed inset-0 z-50 flex md:hidden">
          <div
            aria-hidden="true"
            onClick={() => setMobileDrawerOpen(false)}
            className="fixed inset-0 bg-sidebar/70 backdrop-blur-[1px]"
          />
          <aside
            aria-label="Mobile navigation"
            className="relative z-10 flex h-full w-[260px] max-w-[82vw] flex-col border-r border-sidebar-border bg-sidebar shadow-2xl"
          >
            {renderSidebarBody({ collapsed: false, isMobile: true })}
          </aside>
        </div>
      )}
    </>
  );
}
