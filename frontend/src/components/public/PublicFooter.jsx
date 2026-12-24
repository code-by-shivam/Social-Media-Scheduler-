import { Send } from "lucide-react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuthStore } from "@/stores/authStore";

export default function PublicFooter() {
  const location = useLocation();
  const navigate = useNavigate();
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);

  const handleSectionLink = (event, hash) => {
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

  return (
    <footer className="border-t border-[#333028] bg-[#1E1D18] text-[#F4EFE4] dark:border-[#2C2A23] dark:bg-[#171612]">
      <div className="mx-auto flex max-w-7xl flex-col gap-8 px-5 py-12 sm:px-6 md:flex-row md:items-start md:justify-between">
        {/* Brand */}
        <div className="max-w-sm">
          <Link to="/" className="inline-flex items-center gap-2.5">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#705B44] text-white">
              <Send className="h-4 w-4" />
            </span>
            <span className="text-[15px] font-semibold tracking-tight text-[#F4EFE4]">
              SocialPilot
            </span>
          </Link>
          <p className="mt-3 text-xs leading-relaxed text-[#B8B0A3]">
            Multi-tenant Social Media Scheduler and Campaign Management Platform for organizations
            and marketing teams.
          </p>
        </div>

        {/* Navigation Links */}
        <div className="grid grid-cols-2 gap-8 sm:grid-cols-3 sm:gap-12">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-wider text-[#B8B0A3]">
              Platform
            </p>
            <ul className="mt-3 space-y-2 text-xs">
              <li>
                <a
                  href="/#features"
                  onClick={(e) => handleSectionLink(e, "#features")}
                  className="text-[#F4EFE4]/85 transition-colors hover:text-[#D0AC80]"
                >
                  Features
                </a>
              </li>
              <li>
                <a
                  href="/#how-it-works"
                  onClick={(e) => handleSectionLink(e, "#how-it-works")}
                  className="text-[#F4EFE4]/85 transition-colors hover:text-[#D0AC80]"
                >
                  How It Works
                </a>
              </li>
            </ul>
          </div>

          <div>
            <p className="text-[11px] font-semibold uppercase tracking-wider text-[#B8B0A3]">
              Resources
            </p>
            <ul className="mt-3 space-y-2 text-xs">
              <li>
                <Link
                  to="/about"
                  className="text-[#F4EFE4]/85 transition-colors hover:text-[#D0AC80]"
                >
                  About
                </Link>
              </li>
              <li>
                <Link
                  to="/faq"
                  className="text-[#F4EFE4]/85 transition-colors hover:text-[#D0AC80]"
                >
                  FAQ
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <p className="text-[11px] font-semibold uppercase tracking-wider text-[#B8B0A3]">
              Account
            </p>
            <ul className="mt-3 space-y-2 text-xs">
              {isAuthenticated ? (
                <li>
                  <Link
                    to="/workspaces"
                    className="text-[#F4EFE4]/85 transition-colors hover:text-[#D0AC80]"
                  >
                    Go to Workspace
                  </Link>
                </li>
              ) : (
                <>
                  <li>
                    <Link
                      to="/login"
                      className="text-[#F4EFE4]/85 transition-colors hover:text-[#D0AC80]"
                    >
                      Sign In
                    </Link>
                  </li>
                  <li>
                    <Link
                      to="/register"
                      className="text-[#F4EFE4]/85 transition-colors hover:text-[#D0AC80]"
                    >
                      Get Started
                    </Link>
                  </li>
                </>
              )}
            </ul>
          </div>
        </div>
      </div>
    </footer>
  );
}
