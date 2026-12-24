import { useState } from "react";
import { CheckCircle2, Clock } from "lucide-react";
import RevealOnScroll from "@/components/public/RevealOnScroll";

const SHOWCASE_TABS = [
  { id: "dashboard", label: "Dashboard" },
  { id: "composer", label: "Post Composer" },
  { id: "calendar", label: "Content Calendar" },
  { id: "queue", label: "Publishing Queue" },
  { id: "campaigns", label: "Campaign Management" },
  { id: "analytics", label: "Analytics Dashboard" },
];

export default function ProductShowcase() {
  const [activeTab, setActiveTab] = useState("dashboard");

  return (
    <section className="border-t border-border py-16 sm:py-20">
      <div className="mx-auto max-w-7xl px-5 sm:px-6">
        <RevealOnScroll>
          <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
            <div className="max-w-xl">
              <h2 className="font-heading text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
                Inside the SocialPilot Workspace
              </h2>
              <p className="mt-2.5 text-sm leading-relaxed text-muted-foreground sm:text-base">
                Explore the core operational views used by teams every day. All figures shown are
                illustrative demonstration data.
              </p>
            </div>

            {/* Tab Controls */}
            <div
              role="tablist"
              aria-label="Product views"
              className="flex flex-wrap gap-1.5"
            >
              {SHOWCASE_TABS.map((tab) => {
                const selected = activeTab === tab.id;
                return (
                  <button
                    key={tab.id}
                    type="button"
                    role="tab"
                    id={`showcase-tab-${tab.id}`}
                    aria-selected={selected}
                    aria-controls={`showcase-panel-${tab.id}`}
                    onClick={() => setActiveTab(tab.id)}
                    className={`rounded-lg px-3.5 py-2 text-xs font-medium transition-colors ${
                      selected
                        ? "bg-primary text-primary-foreground"
                        : "border border-border bg-card text-muted-foreground hover:bg-secondary hover:text-foreground"
                    }`}
                  >
                    {tab.label}
                  </button>
                );
              })}
            </div>
          </div>
        </RevealOnScroll>

        {/* Showcase Frame */}
        <RevealOnScroll delay={60}>
          <div
            role="tabpanel"
            id={`showcase-panel-${activeTab}`}
            aria-labelledby={`showcase-tab-${activeTab}`}
            className="mt-8 overflow-hidden rounded-2xl border border-border bg-card text-card-foreground shadow-sm"
          >
            <div className="flex items-center justify-between border-b border-border bg-muted/50 px-5 py-3">
              <span className="text-xs font-semibold text-foreground">
                {SHOWCASE_TABS.find((t) => t.id === activeTab)?.label} — Workspace Preview
              </span>
              <span className="rounded-full border border-border bg-card px-2.5 py-0.5 text-[11px] font-medium text-muted-foreground">
                Sample Workspace Data
              </span>
            </div>

            <div className="p-5 sm:p-6">
              {activeTab === "dashboard" && (
                <div className="grid gap-4 lg:grid-cols-12">
                  <div className="rounded-xl border border-border bg-background/50 p-4 lg:col-span-7">
                    <h3 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                      Upcoming Queue
                    </h3>
                    <div className="mt-3 space-y-2.5">
                      <div className="flex items-center justify-between rounded-lg border border-border bg-card p-3.5">
                        <div>
                          <p className="text-sm font-semibold text-foreground">
                            Editorial Newsletter Announcement
                          </p>
                          <p className="mt-0.5 text-xs text-muted-foreground">
                            LinkedIn, X / Twitter · Scheduled Oct 16, 10:00
                          </p>
                        </div>
                        <span className="rounded-full bg-success-bg px-2.5 py-0.5 text-[11px] font-medium text-success-foreground">
                          Approved
                        </span>
                      </div>
                      <div className="flex items-center justify-between rounded-lg border border-border bg-card p-3.5">
                        <div>
                          <p className="text-sm font-semibold text-foreground">
                            Studio Behind-the-Scenes Reel
                          </p>
                          <p className="mt-0.5 text-xs text-muted-foreground">
                            Instagram · Pending Admin Review
                          </p>
                        </div>
                        <span className="rounded-full bg-warning-bg px-2.5 py-0.5 text-[11px] font-medium text-warning-foreground">
                          Pending
                        </span>
                      </div>
                    </div>
                  </div>

                  <div className="rounded-xl border border-border bg-background/50 p-4 lg:col-span-5">
                    <h3 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                      Recent Activity
                    </h3>
                    <ul className="mt-3 space-y-2.5 text-xs text-muted-foreground">
                      <li className="flex items-start gap-2">
                        <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-brand" />
                        <span>Post #412 published to LinkedIn</span>
                      </li>
                      <li className="flex items-start gap-2">
                        <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-brand" />
                        <span>Elena approved Q4 Launch Campaign</span>
                      </li>
                      <li className="flex items-start gap-2">
                        <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-brand" />
                        <span>Pinterest board connected via OAuth</span>
                      </li>
                    </ul>
                  </div>
                </div>
              )}

              {activeTab === "composer" && (
                <div className="grid gap-4 lg:grid-cols-12">
                  <div className="rounded-xl border border-border bg-background/50 p-4 lg:col-span-7">
                    <p className="text-xs font-semibold text-foreground">Master Content Draft</p>
                    <div className="mt-2.5 rounded-lg border border-border bg-card p-3.5 text-sm leading-relaxed text-foreground">
                      Our autumn release brings structured approval gates and multi-account
                      scheduling into one organization workspace.
                    </div>
                    <div className="mt-3 flex flex-wrap gap-2 text-[11px] text-muted-foreground">
                      <span className="rounded-md border border-border bg-card px-2.5 py-1">
                        Media: 1 approved asset attached
                      </span>
                      <span className="rounded-md border border-border bg-card px-2.5 py-1">
                        Campaign: Q4 Product Release
                      </span>
                    </div>
                  </div>
                  <div className="rounded-xl border border-border bg-background/50 p-4 lg:col-span-5">
                    <p className="text-xs font-semibold text-foreground">Target Platform Overrides</p>
                    <ul className="mt-2.5 space-y-2 text-xs">
                      <li className="flex items-center justify-between rounded-lg border border-border bg-card px-3 py-2">
                        <span className="font-medium text-foreground">LinkedIn · Company Page</span>
                        <span className="text-brand">Custom copy</span>
                      </li>
                      <li className="flex items-center justify-between rounded-lg border border-border bg-card px-3 py-2">
                        <span className="font-medium text-foreground">Instagram · @brand</span>
                        <span className="text-muted-foreground">Uses master + hashtags</span>
                      </li>
                    </ul>
                  </div>
                </div>
              )}

              {activeTab === "calendar" && (
                <div className="grid gap-3 sm:grid-cols-3">
                  {[
                    { day: "Mon, Oct 14", title: "Release Notes Summary", channel: "LinkedIn" },
                    { day: "Wed, Oct 16", title: "Visual Product Walkthrough", channel: "Instagram" },
                    { day: "Fri, Oct 18", title: "Team Workflow Thread", channel: "X / Twitter" },
                  ].map((item) => (
                    <div
                      key={item.day}
                      className="rounded-xl border border-border bg-background/50 p-4"
                    >
                      <p className="text-[11px] font-semibold uppercase tracking-wide text-brand">
                        {item.day}
                      </p>
                      <p className="mt-2 text-sm font-semibold text-foreground">{item.title}</p>
                      <p className="mt-1 text-xs text-muted-foreground">{item.channel}</p>
                    </div>
                  ))}
                </div>
              )}

              {activeTab === "queue" && (
                <div className="space-y-2.5">
                  <div className="flex items-center justify-between rounded-xl border border-border bg-background/50 p-4">
                    <div className="flex items-center gap-3">
                      <Clock className="h-4 w-4 text-brand" aria-hidden="true" />
                      <div>
                        <p className="text-sm font-semibold text-foreground">
                          Weekly Digest · Recurring Rule
                        </p>
                        <p className="text-xs text-muted-foreground">
                          Dispatched by Celery Beat · Next run Friday 09:00 UTC
                        </p>
                      </div>
                    </div>
                    <span className="rounded-full border border-border bg-card px-2.5 py-0.5 text-[11px] font-medium text-foreground">
                      Scheduled
                    </span>
                  </div>
                  <div className="flex items-center justify-between rounded-xl border border-border bg-background/50 p-4">
                    <div className="flex items-center gap-3">
                      <CheckCircle2 className="h-4 w-4 text-success" aria-hidden="true" />
                      <div>
                        <p className="text-sm font-semibold text-foreground">
                          Customer Story Highlight
                        </p>
                        <p className="text-xs text-muted-foreground">
                          2 / 2 target accounts succeeded
                        </p>
                      </div>
                    </div>
                    <span className="rounded-full bg-success-bg px-2.5 py-0.5 text-[11px] font-medium text-success-foreground">
                      Published
                    </span>
                  </div>
                </div>
              )}

              {activeTab === "campaigns" && (
                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="rounded-xl border border-border bg-background/50 p-4">
                    <div className="flex items-center justify-between">
                      <p className="text-sm font-semibold text-foreground">Q4 Autumn Launch</p>
                      <span className="rounded-full bg-success-bg px-2.5 py-0.5 text-[11px] font-medium text-success-foreground">
                        Active
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-muted-foreground">
                      12 published · 6 scheduled across 4 connected accounts
                    </p>
                  </div>
                  <div className="rounded-xl border border-border bg-background/50 p-4">
                    <div className="flex items-center justify-between">
                      <p className="text-sm font-semibold text-foreground">
                        Hiring &amp; Engineering Culture
                      </p>
                      <span className="rounded-full border border-border bg-card px-2.5 py-0.5 text-[11px] font-medium text-muted-foreground">
                        Draft
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-muted-foreground">
                      4 drafts awaiting admin review
                    </p>
                  </div>
                </div>
              )}

              {activeTab === "analytics" && (
                <div className="grid gap-3 sm:grid-cols-3">
                  <div className="rounded-xl border border-border bg-background/50 p-4">
                    <p className="text-xs text-muted-foreground">Published Posts (Sample)</p>
                    <p className="mt-1 text-2xl font-semibold tabular-nums text-foreground">64</p>
                  </div>
                  <div className="rounded-xl border border-border bg-background/50 p-4">
                    <p className="text-xs text-muted-foreground">Publishing Success Rate</p>
                    <p className="mt-1 text-2xl font-semibold tabular-nums text-foreground">98.4%</p>
                  </div>
                  <div className="rounded-xl border border-border bg-background/50 p-4">
                    <p className="text-xs text-muted-foreground">Export Formats</p>
                    <p className="mt-1 text-sm font-semibold text-foreground">PDF · CSV · Excel</p>
                  </div>
                </div>
              )}
            </div>
          </div>
        </RevealOnScroll>
      </div>
    </section>
  );
}
