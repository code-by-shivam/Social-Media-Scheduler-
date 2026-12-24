import { useEffect, useRef, useState } from "react";
import { Check, ChevronRight, Menu, Monitor, Moon, PanelLeft, Search, Sun } from "lucide-react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import NotificationMenu from "@/components/layout/NotificationMenu";
import ProfileDropdown from "@/components/layout/ProfileDropdown";
import { useUiStore } from "@/stores/uiStore";

const THEME_OPTIONS = [
  { value: "light", label: "Light", icon: Sun },
  { value: "dark", label: "Dark", icon: Moon },
  { value: "system", label: "System", icon: Monitor },
];

function resolveBreadcrumbSection(pathname) {
  if (pathname.includes("/members")) return "Team Members";
  if (pathname.includes("/audit-logs")) return "Audit Logs";
  if (pathname.includes("/notifications")) return "Notification Center";
  if (pathname.includes("/settings")) return "Settings";
  if (pathname.includes("/posts/new")) return "Create Post";
  if (pathname.includes("/posts")) return "All Posts";
  if (pathname.includes("/calendar")) return "Content Calendar";
  if (pathname.includes("/social-accounts")) return "Social Accounts";
  if (pathname.includes("/campaigns")) return "Campaigns";
  if (pathname.includes("/analytics")) return "Analytics";
  if (pathname.includes("/reports")) return "Reports";
  if (pathname.includes("/workspaces/new")) return "Create Workspace";
  if (pathname.includes("/workspaces")) return "Workspaces";
  if (pathname.includes("/account/sessions")) return "Active Sessions";
  if (pathname.includes("/account/settings")) return "Account Settings";
  if (pathname.includes("/account/profile")) return "My Profile";
  return "Overview";
}

export default function AppHeader({ organizationId = null, currentOrg = null }) {
  const location = useLocation();
  const navigate = useNavigate();
  const [searchQuery, setSearchQuery] = useState("");
  const [themeMenuOpen, setThemeMenuOpen] = useState(false);
  const themeMenuRef = useRef(null);

  const theme = useUiStore((state) => state.theme);
  const themeMode = useUiStore((state) => state.themeMode);
  const toggleTheme = useUiStore((state) => state.toggleTheme);
  const setThemeMode = useUiStore((state) => state.setThemeMode);
  const toggleSidebarCollapsed = useUiStore((state) => state.toggleSidebarCollapsed);
  const setMobileDrawerOpen = useUiStore((state) => state.setMobileDrawerOpen);

  useEffect(() => {
    if (!themeMenuOpen) return undefined;
    const handleOutside = (event) => {
      if (themeMenuRef.current && !themeMenuRef.current.contains(event.target)) {
        setThemeMenuOpen(false);
      }
    };
    document.addEventListener("mousedown", handleOutside);
    return () => document.removeEventListener("mousedown", handleOutside);
  }, [themeMenuOpen]);

  const sectionLabel = resolveBreadcrumbSection(location.pathname);

  const handleSearchSubmit = (event) => {
    event.preventDefault();
    const cleaned = searchQuery.trim();
    if (!cleaned || !organizationId) return;
    navigate(`/workspace/${organizationId}/members?search=${encodeURIComponent(cleaned)}`);
  };

  const ActiveThemeIcon = themeMode === "system" ? Monitor : theme === "dark" ? Moon : Sun;

  return (
    <header className="sticky top-0 z-20 flex h-[60px] items-center justify-between gap-3 border-b border-border bg-header px-4 text-header-foreground sm:px-6">
      {/* Left: Sidebar toggles + Breadcrumbs */}
      <div className="flex min-w-0 items-center gap-2.5">
        <button
          type="button"
          onClick={() => setMobileDrawerOpen(true)}
          aria-label="Open navigation menu"
          className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-muted-foreground transition-colors hover:bg-muted hover:text-foreground md:hidden"
        >
          <Menu className="h-5 w-5" />
        </button>

        <button
          type="button"
          onClick={toggleSidebarCollapsed}
          aria-label="Toggle sidebar"
          className="hidden h-8 w-8 shrink-0 items-center justify-center rounded-lg text-muted-foreground transition-colors hover:bg-muted hover:text-foreground md:inline-flex"
        >
          <PanelLeft className="h-4 w-4" />
        </button>

        <nav
          aria-label="Breadcrumb"
          className="flex min-w-0 items-center gap-1.5 truncate text-xs font-medium text-muted-foreground"
        >
          {currentOrg ? (
            <>
              <Link
                to={`/workspace/${currentOrg.id}`}
                className="truncate transition-colors hover:text-foreground"
              >
                {currentOrg.name}
              </Link>
              <ChevronRight className="h-3.5 w-3.5 shrink-0" />
              <span className="hidden sm:inline">Workspace</span>
              <ChevronRight className="hidden h-3.5 w-3.5 shrink-0 sm:inline" />
            </>
          ) : (
            <>
              <Link
                to="/workspaces"
                className="truncate transition-colors hover:text-foreground"
              >
                SocialPilot
              </Link>
              <ChevronRight className="h-3.5 w-3.5 shrink-0" />
            </>
          )}
          <span className="truncate font-semibold text-foreground">
            {sectionLabel}
          </span>
        </nav>
      </div>

      {/* Right: Search, Theme Switcher, Notifications, Profile Dropdown */}
      <div className="flex items-center gap-2 sm:gap-2.5">
        {organizationId && (
          <form
            onSubmit={handleSearchSubmit}
            className="hidden w-56 items-center gap-2 rounded-lg border border-border bg-input-bg px-2.5 py-1.5 lg:flex"
          >
            <Search className="h-3.5 w-3.5 shrink-0 text-muted-foreground" />
            <input
              type="search"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search members..."
              aria-label="Search workspace"
              className="w-full border-none bg-transparent p-0 text-xs text-foreground placeholder:text-muted-foreground focus:outline-none"
            />
          </form>
        )}

        <div ref={themeMenuRef} className="relative flex items-center">
          <button
            type="button"
            onClick={toggleTheme}
            aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
            title={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
            className="inline-flex h-8 w-8 items-center justify-center rounded-l-lg border border-border text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
          >
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
          <button
            type="button"
            onClick={() => setThemeMenuOpen((prev) => !prev)}
            aria-expanded={themeMenuOpen}
            aria-haspopup="menu"
            aria-label={`Theme mode: ${themeMode}`}
            title={`Theme mode: ${themeMode}`}
            className="inline-flex h-8 items-center justify-center gap-1 rounded-r-lg border border-l-0 border-border px-1.5 text-[11px] font-medium text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
          >
            <ActiveThemeIcon className="h-3.5 w-3.5" />
          </button>

          {themeMenuOpen && (
            <div
              role="menu"
              aria-label="Appearance mode"
              className="absolute right-0 top-full z-30 mt-2 w-36 rounded-xl border border-border bg-popover py-1 text-popover-foreground shadow-lg"
            >
              {THEME_OPTIONS.map((option) => {
                const Icon = option.icon;
                const isSelected = themeMode === option.value;
                return (
                  <button
                    key={option.value}
                    type="button"
                    role="menuitemradio"
                    aria-checked={isSelected}
                    onClick={() => {
                      setThemeMode(option.value);
                      setThemeMenuOpen(false);
                    }}
                    className={`flex w-full items-center justify-between px-3 py-1.5 text-xs transition-colors hover:bg-muted ${
                      isSelected ? "font-semibold text-brand" : "text-popover-foreground"
                    }`}
                  >
                    <span className="flex items-center gap-2">
                      <Icon className="h-3.5 w-3.5" />
                      <span>{option.label}</span>
                    </span>
                    {isSelected && <Check className="h-3.5 w-3.5 text-brand" />}
                  </button>
                );
              })}
            </div>
          )}
        </div>

        <NotificationMenu
          organizationId={organizationId}
          organizationTimezone={currentOrg?.timezone || "UTC"}
        />

        <ProfileDropdown />
      </div>
    </header>
  );
}
