import { useState } from "react";
import { Menu, Send } from "lucide-react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import MobileNavigation from "@/components/public/MobileNavigation";
import ThemeSwitcher from "@/components/theme/ThemeSwitcher";
import { useAuthStore } from "@/stores/authStore";

const NAV_ITEMS = [
  { label: "Home", to: "/" },
  { label: "Features", to: "/", hash: "#features" },
  { label: "How It Works", to: "/", hash: "#how-it-works" },
  { label: "About", to: "/about" },
  { label: "FAQ", to: "/faq" },
];

export default function PublicNavbar() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);

  const handleSectionLinkClick = (event, hash) => {
    event.preventDefault();
    if (location.pathname === "/") {
      const target = document.getElementById(hash.replace("#", ""));
      if (target) {
        target.scrollIntoView({ behavior: "smooth", block: "start" });
        window.history.replaceState(null, "", `/${hash}`);
        return;
      }
    }
    navigate(`/${hash}`);
  };

  const isActiveItem = (item) => {
    if (item.hash) {
      return location.pathname === "/" && location.hash === item.hash;
    }
    if (item.to === "/") {
      return location.pathname === "/" && !location.hash;
    }
    return location.pathname === item.to;
  };

  return (
    <>
      <header className="sticky top-0 z-30 border-b border-border bg-header/95 text-header-foreground backdrop-blur-sm transition-colors">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-5 sm:px-6">
          {/* Left: Logo & Brand */}
          <Link
            to="/"
            className="flex shrink-0 items-center gap-2.5"
            aria-label="SocialPilot Home"
          >
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-primary-foreground">
              <Send className="h-4 w-4" />
            </span>
            <span className="text-[15px] font-semibold tracking-tight text-foreground">
              SocialPilot
            </span>
          </Link>

          {/* Center: Desktop Navigation */}
          <nav aria-label="Main navigation" className="hidden items-center gap-6 md:flex">
            {NAV_ITEMS.map((item) => {
              const active = isActiveItem(item);
              if (item.hash) {
                return (
                  <a
                    key={item.label}
                    href={`/${item.hash}`}
                    onClick={(e) => handleSectionLinkClick(e, item.hash)}
                    className={`text-sm font-medium transition-colors ${
                      active
                        ? "text-brand"
                        : "text-muted-foreground hover:text-foreground"
                    }`}
                  >
                    {item.label}
                  </a>
                );
              }

              return (
                <Link
                  key={item.label}
                  to={item.to}
                  className={`text-sm font-medium transition-colors ${
                    active
                      ? "text-brand"
                      : "text-muted-foreground hover:text-foreground"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>

          {/* Right: Theme switcher & auth actions */}
          <div className="hidden items-center gap-3 md:flex">
            <ThemeSwitcher variant="segmented" />
            {isAuthenticated ? (
              <Link
                to="/workspaces"
                className="inline-flex h-9 items-center justify-center rounded-lg bg-primary px-4 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary-hover"
              >
                Go to Workspace
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="inline-flex h-9 items-center justify-center rounded-lg px-3 text-sm font-medium text-foreground transition-colors hover:bg-muted"
                >
                  Sign In
                </Link>
                <Link
                  to="/register"
                  className="inline-flex h-9 items-center justify-center rounded-lg bg-primary px-4 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary-hover"
                >
                  Get Started
                </Link>
              </>
            )}
          </div>

          {/* Mobile Menu Trigger */}
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            aria-label="Open navigation menu"
            aria-expanded={mobileOpen}
            className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-border text-foreground transition-colors hover:bg-muted md:hidden"
          >
            <Menu className="h-5 w-5" />
          </button>
        </div>
      </header>

      <MobileNavigation
        open={mobileOpen}
        onClose={() => setMobileOpen(false)}
        navItems={NAV_ITEMS}
        isAuthenticated={isAuthenticated}
        onSectionLinkClick={handleSectionLinkClick}
        isActiveItem={isActiveItem}
      />
    </>
  );
}
