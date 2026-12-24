import { ArrowLeft, Send } from "lucide-react";
import { Link } from "react-router-dom";
import OrganizationHierarchyDiagram from "@/components/auth/OrganizationHierarchyDiagram";

const DEFAULT_HEADING = "Create your organization. Build your team.";
const DEFAULT_DESCRIPTION =
  "Register as an Owner, create your organization, appoint administrators, and manage content creators, marketing teams, and business users with customizable permissions.";

export default function AuthLayout({
  children,
  topBanner = null,
  illustration = <OrganizationHierarchyDiagram />,
  heading = DEFAULT_HEADING,
  description = DEFAULT_DESCRIPTION,
}) {
  return (
    <div className="flex min-h-screen flex-col bg-background text-foreground lg:flex-row">
      {/* Desktop Left Panel (~42% width) */}
      <aside className="hidden bg-sidebar px-10 py-10 text-sidebar-foreground lg:flex lg:w-[42%] lg:flex-col lg:justify-between">
        <Link to="/" className="inline-flex w-fit items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-sidebar-active text-sidebar-active-foreground">
            <Send className="h-4 w-4" />
          </div>
          <span className="text-lg font-semibold tracking-tight text-sidebar-foreground">
            SocialPilot
          </span>
        </Link>

        <div className="my-auto w-full max-w-md space-y-5">
          {topBanner}
          {illustration}
          <div className="space-y-2">
            <h2 className="font-heading text-xl font-semibold tracking-tight text-sidebar-foreground">
              {heading}
            </h2>
            <p className="text-sm leading-relaxed text-sidebar-muted">{description}</p>
          </div>
        </div>

        <p className="text-xs text-sidebar-muted">
          SocialPilot &middot; Social Media Scheduler &amp; Campaign Platform
        </p>
      </aside>

      {/* Mobile Header */}
      <header className="flex items-center justify-between border-b border-sidebar-border bg-sidebar px-6 py-4 text-sidebar-foreground lg:hidden">
        <Link to="/" className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-sidebar-active text-sidebar-active-foreground">
            <Send className="h-4 w-4" />
          </div>
          <span className="text-base font-semibold tracking-tight text-sidebar-foreground">
            SocialPilot
          </span>
        </Link>
      </header>

      {/* Right Side Form Panel (~58% width) */}
      <main className="flex flex-1 items-center justify-center bg-background px-6 py-10 lg:w-[58%] lg:px-12">
        <div className="w-full max-w-[400px]">
          <Link
            to="/"
            aria-label="Back to landing page"
            className="mb-6 inline-flex items-center gap-1.5 text-xs font-medium text-muted-foreground transition-colors hover:text-foreground"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Back to Home</span>
          </Link>
          {children}
        </div>
      </main>
    </div>
  );
}
