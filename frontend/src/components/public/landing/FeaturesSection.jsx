import {
  BarChart3,
  Bell,
  CalendarDays,
  Clock,
  FolderKanban,
  Image as ImageIcon,
  Share2,
  Users,
} from "lucide-react";
import RevealOnScroll from "@/components/public/RevealOnScroll";

export default function FeaturesSection() {
  return (
    <section id="features" className="scroll-mt-20 py-16 sm:py-20">
      <div className="mx-auto max-w-7xl px-5 sm:px-6">
        <RevealOnScroll>
          <div className="max-w-2xl">
            <h2 className="font-heading text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
              Built for structured publishing and multi-account control
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-muted-foreground sm:text-base">
              Every module works inside your organization boundary—from drafting and team approvals
              to scheduled queues and exportable reporting.
            </p>
          </div>
        </RevealOnScroll>

        {/* Bento Feature Grid */}
        <div className="mt-10 grid gap-4 md:grid-cols-12">
          {/* 1. Post Composer (wide) */}
          <RevealOnScroll className="md:col-span-8">
            <div className="flex h-full flex-col justify-between rounded-2xl border border-border bg-card p-6 text-card-foreground">
              <div>
                <h3 className="text-base font-semibold text-foreground">Post Composer</h3>
                <p className="mt-1.5 text-sm leading-relaxed text-muted-foreground">
                  Create common content once and customize copy, hashtags, and media per platform
                  and authorized account before scheduling.
                </p>
              </div>

              <div className="mt-5 grid gap-3 rounded-xl border border-border bg-background/60 p-4 sm:grid-cols-2">
                <div>
                  <p className="text-[11px] font-medium uppercase tracking-wide text-muted-foreground">
                    Master Draft
                  </p>
                  <div className="mt-2 rounded-lg border border-border bg-card p-3 text-xs leading-relaxed text-foreground">
                    Announcing our Q4 editorial calendar updates for distributed marketing teams.
                  </div>
                </div>
                <div>
                  <p className="text-[11px] font-medium uppercase tracking-wide text-muted-foreground">
                    Per-Platform Overrides
                  </p>
                  <div className="mt-2 space-y-2 text-xs">
                    <div className="flex items-center justify-between rounded-lg border border-border bg-card px-3 py-2">
                      <span className="font-medium text-foreground">LinkedIn</span>
                      <span className="text-[11px] text-brand">Customized</span>
                    </div>
                    <div className="flex items-center justify-between rounded-lg border border-border bg-card px-3 py-2">
                      <span className="font-medium text-foreground">X / Twitter</span>
                      <span className="tabular-nums text-[11px] text-muted-foreground">
                        142 / 280 chars
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </RevealOnScroll>

          {/* 2. Social Account Management */}
          <RevealOnScroll delay={40} className="md:col-span-4">
            <div className="flex h-full flex-col justify-between rounded-2xl border border-border bg-card p-6 text-card-foreground">
              <div className="flex items-start justify-between gap-3">
                <h3 className="text-base font-semibold text-foreground">
                  Social Account Management
                </h3>
                <span className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-border bg-background text-brand">
                  <Share2 className="h-4 w-4" aria-hidden="true" />
                </span>
              </div>
              <p className="mt-4 text-sm leading-relaxed text-muted-foreground">
                Connect and manage authorized social accounts from one workspace with explicit
                member access assignments.
              </p>
            </div>
          </RevealOnScroll>

          {/* 3. Content Scheduling */}
          <RevealOnScroll className="md:col-span-4">
            <div className="h-full rounded-2xl border border-border bg-card p-6 text-card-foreground">
              <div className="flex items-start justify-between gap-3">
                <h3 className="text-base font-semibold text-foreground">Content Scheduling</h3>
                <span className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-border bg-background text-brand">
                  <Clock className="h-4 w-4" aria-hidden="true" />
                </span>
              </div>
              <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
                Publish immediately, schedule future posts, and configure recurring publications
                backed by reliable background queues.
              </p>
            </div>
          </RevealOnScroll>

          {/* 4. Content Calendar */}
          <RevealOnScroll delay={40} className="md:col-span-4">
            <div className="h-full rounded-2xl border border-border bg-card p-6 text-card-foreground">
              <div className="flex items-start justify-between gap-3">
                <h3 className="text-base font-semibold text-foreground">Content Calendar</h3>
                <span className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-border bg-background text-brand">
                  <CalendarDays className="h-4 w-4" aria-hidden="true" />
                </span>
              </div>
              <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
                Organize publishing activity using monthly, weekly, daily, and list views across all
                connected channels.
              </p>
            </div>
          </RevealOnScroll>

          {/* 5. Campaign Management */}
          <RevealOnScroll delay={80} className="md:col-span-4">
            <div className="h-full rounded-2xl border border-border bg-card p-6 text-card-foreground">
              <div className="flex items-start justify-between gap-3">
                <h3 className="text-base font-semibold text-foreground">Campaign Management</h3>
                <span className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-border bg-background text-brand">
                  <FolderKanban className="h-4 w-4" aria-hidden="true" />
                </span>
              </div>
              <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
                Group posts around marketing objectives and track campaign progress from draft to
                publication.
              </p>
            </div>
          </RevealOnScroll>

          {/* 6. Team Collaboration */}
          <RevealOnScroll className="md:col-span-4">
            <div className="h-full rounded-2xl border border-border bg-card p-6 text-card-foreground">
              <div className="flex items-start justify-between gap-3">
                <h3 className="text-base font-semibold text-foreground">Team Collaboration</h3>
                <span className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-border bg-background text-brand">
                  <Users className="h-4 w-4" aria-hidden="true" />
                </span>
              </div>
              <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
                Manage members, granular permissions, social account assignments, and structured
                approval workflows.
              </p>
            </div>
          </RevealOnScroll>

          {/* 7. Analytics and Reporting (wide) */}
          <RevealOnScroll delay={40} className="md:col-span-8">
            <div className="flex h-full flex-col justify-between rounded-2xl border border-border bg-card p-6 text-card-foreground">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h3 className="text-base font-semibold text-foreground">
                    Analytics and Reporting
                  </h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-muted-foreground">
                    Review available performance metrics across published posts and export PDF, CSV,
                    and Excel reports for stakeholders.
                  </p>
                </div>
                <span className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-border bg-background text-brand">
                  <BarChart3 className="h-4 w-4" aria-hidden="true" />
                </span>
              </div>

              <div className="mt-5 flex flex-wrap items-center justify-between gap-4 rounded-xl border border-border bg-background/60 px-4 py-3">
                <div className="flex items-center gap-6">
                  <div>
                    <p className="text-[11px] text-muted-foreground">Sample Posts</p>
                    <p className="text-lg font-semibold tabular-nums text-foreground">64</p>
                  </div>
                  <div>
                    <p className="text-[11px] text-muted-foreground">Delivery Rate</p>
                    <p className="text-lg font-semibold tabular-nums text-foreground">98.4%</p>
                  </div>
                </div>
                <div className="flex items-center gap-1.5 text-[11px] font-medium text-muted-foreground">
                  <span className="rounded-md border border-border bg-card px-2.5 py-1">PDF</span>
                  <span className="rounded-md border border-border bg-card px-2.5 py-1">CSV</span>
                  <span className="rounded-md border border-border bg-card px-2.5 py-1">Excel</span>
                </div>
              </div>
            </div>
          </RevealOnScroll>

          {/* 8. Media Library */}
          <RevealOnScroll className="md:col-span-4">
            <div className="h-full rounded-2xl border border-border bg-card p-6 text-card-foreground">
              <div className="flex items-start justify-between gap-3">
                <h3 className="text-base font-semibold text-foreground">Media Library</h3>
                <span className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-border bg-background text-brand">
                  <ImageIcon className="h-4 w-4" aria-hidden="true" />
                </span>
              </div>
              <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
                Upload, organize, and reuse approved images and videos across campaigns without
                duplicating assets.
              </p>
            </div>
          </RevealOnScroll>

          {/* 9. Real-Time Notifications */}
          <RevealOnScroll delay={40} className="md:col-span-8">
            <div className="flex h-full flex-col justify-between rounded-2xl border border-border bg-card p-6 text-card-foreground">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h3 className="text-base font-semibold text-foreground">
                    Real-Time Notifications
                  </h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-muted-foreground">
                    Receive live WebSocket updates for post publishing outcomes, content approval
                    requests, and connected account status changes.
                  </p>
                </div>
                <span className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-border bg-background text-brand">
                  <Bell className="h-4 w-4" aria-hidden="true" />
                </span>
              </div>
            </div>
          </RevealOnScroll>
        </div>
      </div>
    </section>
  );
}
