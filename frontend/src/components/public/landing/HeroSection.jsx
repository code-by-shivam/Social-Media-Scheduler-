import { ArrowRight, CheckCircle2 } from "lucide-react";
import { Link } from "react-router-dom";
import RevealOnScroll from "@/components/public/RevealOnScroll";
import { useAuthStore } from "@/stores/authStore";

export default function HeroSection() {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);

  const handleExploreFeatures = (event) => {
    event.preventDefault();
    const el = document.getElementById("features");
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "start" });
      window.history.replaceState(null, "", "/#features");
    }
  };

  return (
    <section className="py-12 sm:py-16 lg:py-20">
      <div className="mx-auto grid max-w-7xl items-center gap-10 px-5 sm:px-6 lg:grid-cols-12 lg:gap-12">
        {/* Left: Editorial Headline & Actions */}
        <div className="lg:col-span-5">
          <RevealOnScroll>
            <h1 className="font-heading text-4xl font-semibold leading-[1.12] tracking-tight text-foreground sm:text-5xl lg:text-[52px]">
              Your social media. One powerful workspace.
            </h1>
            <p className="mt-5 text-base leading-relaxed text-muted-foreground sm:text-lg">
              Plan content, collaborate with your team, schedule posts and manage campaigns across
              multiple social media accounts from one centralized workspace.
            </p>

            <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:items-center">
              {isAuthenticated ? (
                <Link
                  to="/workspaces"
                  className="inline-flex h-11 items-center justify-center gap-2 rounded-lg bg-primary px-6 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary-hover"
                >
                  <span>Go to Workspace</span>
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Link>
              ) : (
                <Link
                  to="/register"
                  className="inline-flex h-11 items-center justify-center gap-2 rounded-lg bg-primary px-6 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary-hover"
                >
                  <span>Get Started</span>
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Link>
              )}

              <a
                href="/#features"
                onClick={handleExploreFeatures}
                className="inline-flex h-11 items-center justify-center rounded-lg border border-border bg-card px-6 text-sm font-medium text-foreground transition-colors hover:bg-secondary"
              >
                Explore Features
              </a>
            </div>

            <p className="mt-5 text-xs text-muted-foreground">
              Multi-tenant organization workspaces · Role-based approvals · Background scheduling
            </p>
          </RevealOnScroll>
        </div>

        {/* Right: Illustrative Workspace Dashboard Preview */}
        <div className="lg:col-span-7">
          <RevealOnScroll delay={80}>
            <div className="overflow-hidden rounded-2xl border border-border bg-card text-card-foreground shadow-sm">
              {/* Window Chrome */}
              <div className="flex items-center justify-between border-b border-border bg-muted/60 px-4 py-2.5">
                <div className="flex items-center gap-2">
                  <span className="h-2.5 w-2.5 rounded-full bg-border" aria-hidden="true" />
                  <span className="h-2.5 w-2.5 rounded-full bg-border" aria-hidden="true" />
                  <span className="h-2.5 w-2.5 rounded-full bg-border" aria-hidden="true" />
                  <span className="ml-2 text-xs font-medium text-muted-foreground">
                    Northwind Editorial — Workspace Overview
                  </span>
                </div>
                <span className="rounded-full border border-border bg-card px-2.5 py-0.5 text-[11px] font-medium text-muted-foreground">
                  Demonstration preview
                </span>
              </div>

              {/* Preview Body */}
              <div className="space-y-4 p-4 sm:p-5">
                {/* KPI Row */}
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                  <div className="rounded-xl border border-border bg-background/60 p-3">
                    <p className="text-[11px] font-medium text-muted-foreground">Scheduled</p>
                    <p className="mt-1 text-xl font-semibold tabular-nums text-foreground">18</p>
                  </div>
                  <div className="rounded-xl border border-border bg-background/60 p-3">
                    <p className="text-[11px] font-medium text-muted-foreground">
                      Awaiting Approval
                    </p>
                    <p className="mt-1 text-xl font-semibold tabular-nums text-foreground">4</p>
                  </div>
                  <div className="rounded-xl border border-border bg-background/60 p-3">
                    <p className="text-[11px] font-medium text-muted-foreground">
                      Active Campaigns
                    </p>
                    <p className="mt-1 text-xl font-semibold tabular-nums text-foreground">3</p>
                  </div>
                  <div className="rounded-xl border border-border bg-background/60 p-3">
                    <p className="text-[11px] font-medium text-muted-foreground">
                      Connected Accounts
                    </p>
                    <p className="mt-1 text-xl font-semibold tabular-nums text-foreground">5</p>
                  </div>
                </div>

                {/* Lower 2-col Grid */}
                <div className="grid gap-3 sm:grid-cols-12">
                  {/* Calendar Week Preview */}
                  <div className="rounded-xl border border-border bg-background/40 p-3.5 sm:col-span-7">
                    <div className="flex items-center justify-between">
                      <p className="text-xs font-semibold text-foreground">
                        Content Calendar · Week View
                      </p>
                      <span className="text-[11px] text-muted-foreground">Oct 14 – 18</span>
                    </div>
                    <ul className="mt-3 space-y-2 text-xs">
                      <li className="flex items-center justify-between rounded-lg border border-border bg-card px-3 py-2">
                        <span className="flex items-center gap-2 font-medium text-foreground">
                          <span className="h-1.5 w-1.5 rounded-full bg-brand" />
                          Q4 Product Launch Brief
                        </span>
                        <span className="text-[11px] text-muted-foreground">Tue 09:30</span>
                      </li>
                      <li className="flex items-center justify-between rounded-lg border border-border bg-card px-3 py-2">
                        <span className="flex items-center gap-2 font-medium text-foreground">
                          <span className="h-1.5 w-1.5 rounded-full bg-brand" />
                          Editorial Carousel · Design Notes
                        </span>
                        <span className="text-[11px] text-muted-foreground">Wed 14:00</span>
                      </li>
                      <li className="flex items-center justify-between rounded-lg border border-border bg-card px-3 py-2">
                        <span className="flex items-center gap-2 font-medium text-foreground">
                          <span className="h-1.5 w-1.5 rounded-full bg-brand" />
                          Weekly Thread · Workflow Guide
                        </span>
                        <span className="text-[11px] text-muted-foreground">Fri 11:00</span>
                      </li>
                    </ul>
                  </div>

                  {/* Connected Accounts + Campaign Progress */}
                  <div className="space-y-3 sm:col-span-5">
                    <div className="rounded-xl border border-border bg-background/40 p-3.5">
                      <p className="text-xs font-semibold text-foreground">Connected Accounts</p>
                      <ul className="mt-2.5 space-y-1.5 text-[11px]">
                        <li className="flex items-center justify-between text-muted-foreground">
                          <span>LinkedIn · Northwind</span>
                          <span className="inline-flex items-center gap-1 font-medium text-success">
                            <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                            Authorized
                          </span>
                        </li>
                        <li className="flex items-center justify-between text-muted-foreground">
                          <span>Instagram · @northwind</span>
                          <span className="inline-flex items-center gap-1 font-medium text-success">
                            <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                            Authorized
                          </span>
                        </li>
                        <li className="flex items-center justify-between text-muted-foreground">
                          <span>X / Twitter · @northwind</span>
                          <span className="inline-flex items-center gap-1 font-medium text-success">
                            <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                            Authorized
                          </span>
                        </li>
                      </ul>
                    </div>

                    <div className="rounded-xl border border-border bg-background/40 p-3.5">
                      <div className="flex items-center justify-between text-xs">
                        <span className="font-semibold text-foreground">Campaign Progress</span>
                        <span className="tabular-nums text-[11px] text-muted-foreground">
                          12 / 18 posts
                        </span>
                      </div>
                      <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-secondary">
                        <div className="h-full w-2/3 rounded-full bg-brand" />
                      </div>
                      <p className="mt-2 text-[11px] text-muted-foreground">
                        Q4 Autumn Campaign · Sample metrics
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </RevealOnScroll>
        </div>
      </div>
    </section>
  );
}
