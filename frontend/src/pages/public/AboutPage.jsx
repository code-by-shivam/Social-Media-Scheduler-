import {
  ArrowRight,
  Atom,
  Boxes,
  Cloud,
  Cpu,
  Database,
  GitBranch,
  KeyRound,
  Layers,
  Radio,
  Server,
  ShieldCheck,
  Zap,
} from "lucide-react";
import aboutCollaborationImg from "@/assets/public/about-collaboration.png";
import aboutHeroImg from "@/assets/public/about-hero.png";
import CallToAction from "@/components/public/CallToAction";
import PublicLayout from "@/components/public/PublicLayout";
import RevealOnScroll from "@/components/public/RevealOnScroll";
import { useDocumentMeta } from "@/hooks/useDocumentMeta";

const WORKFLOW_STEPS = [
  { num: "01", title: "Organization creation" },
  { num: "02", title: "Team management" },
  { num: "03", title: "Social account connection" },
  { num: "04", title: "Content creation" },
  { num: "05", title: "Approval" },
  { num: "06", title: "Scheduling" },
  { num: "07", title: "Publishing" },
  { num: "08", title: "Analytics" },
];

const CORE_MODULES = [
  {
    title: "Organization & RBAC",
    description:
      "Tenant isolation, owner/admin/member roles, granular permissions, and explicit social account assignments.",
  },
  {
    title: "Composer, Calendar & Queue",
    description:
      "Multi-platform post customization, visual calendar views, and recurring background publishing queues.",
  },
  {
    title: "Campaigns, Media & Analytics",
    description:
      "Objective-grouped campaigns, reusable media library, live WebSocket notifications, and PDF/CSV/Excel exports.",
  },
];

const ARCHITECTURE_NODES = [
  {
    layer: "Client Layer",
    title: "React SPA",
    detail: "Communicates with FastAPI through REST APIs and receives real-time updates over WebSocket.",
  },
  {
    layer: "Application & Realtime",
    title: "FastAPI + WebSocket",
    detail: "Serves auth, RBAC, campaigns, posts, and pushes real-time event updates to the frontend.",
  },
  {
    layer: "Data & Broker",
    title: "PostgreSQL & Redis",
    detail: "PostgreSQL stores persistent application data; Redis handles caching, brokering, and event pub/sub.",
  },
  {
    layer: "Async & External",
    title: "Celery, Composio & Cloudinary",
    detail: "Celery Beat triggers periodic tasks, Celery Workers execute jobs via Composio, and Cloudinary stores media.",
  },
];

const TECH_STACK = [
  { name: "React", icon: Atom, description: "Interactive single-page workspace UI." },
  {
    name: "FastAPI",
    icon: Zap,
    description: "High-performance Python REST & WebSocket API.",
  },
  {
    name: "PostgreSQL",
    icon: Database,
    description: "Relational multi-tenant data store.",
  },
  { name: "SQLAlchemy", icon: Layers, description: "Typed ORM and query layer." },
  { name: "Alembic", icon: GitBranch, description: "Versioned database schema migrations." },
  { name: "Redis", icon: Server, description: "Caching, message broker, and real-time pub/sub." },
  {
    name: "Celery",
    icon: Cpu,
    description: "Celery Beat & Workers for scheduled and recurring tasks.",
  },
  { name: "Docker", icon: Boxes, description: "Containerized service orchestration." },
  {
    name: "Composio",
    icon: KeyRound,
    description: "Authorized external social media operations.",
  },
  { name: "Cloudinary", icon: Cloud, description: "Image and video asset storage and delivery." },
  {
    name: "WebSocket",
    icon: Radio,
    description: "Real-time updates for approvals and publishing outcomes.",
  },
];

export default function AboutPage() {
  useDocumentMeta({
    title: "About SocialPilot — Architecture, Workflow & Platform Overview",
    description:
      "Learn how SocialPilot provides a multi-tenant workspace for authorized social media account management, team approvals, background scheduling, and analytics.",
  });

  return (
    <PublicLayout>
      {/* Project Overview */}
      <section className="py-12 sm:py-16 lg:py-20">
        <div className="mx-auto grid max-w-7xl items-center gap-10 px-5 sm:px-6 lg:grid-cols-12">
          <div className="lg:col-span-6">
            <RevealOnScroll>
              <h1 className="font-heading text-4xl font-semibold leading-[1.12] tracking-tight text-foreground sm:text-5xl">
                A centralized workspace for multi-tenant social publishing
              </h1>
              <p className="mt-5 text-base leading-relaxed text-muted-foreground sm:text-lg">
                SocialPilot is built to give organizations a single, structured environment to
                manage authorized social accounts, coordinate team approvals, schedule campaigns,
                and review publication outcomes.
              </p>
            </RevealOnScroll>
          </div>

          <div className="lg:col-span-6">
            <RevealOnScroll delay={60}>
              <div className="overflow-hidden rounded-2xl border border-border bg-card shadow-sm">
                <img
                  src={aboutHeroImg}
                  alt="Editorial workspace desk with SocialPilot planning interface open on a laptop"
                  className="h-64 w-full object-cover sm:h-80"
                />
              </div>
            </RevealOnScroll>
          </div>
        </div>
      </section>

      {/* Problem Statement & Our Solution */}
      <section className="border-t border-border bg-card/40 py-14 sm:py-16">
        <div className="mx-auto grid max-w-7xl items-stretch gap-5 px-5 sm:px-6 lg:grid-cols-12">
          <RevealOnScroll className="lg:col-span-4">
            <div className="h-full overflow-hidden rounded-2xl border border-border bg-card">
              <img
                src={aboutCollaborationImg}
                alt="Marketing team member reviewing scheduled campaigns in a workspace"
                loading="lazy"
                className="h-full min-h-[220px] w-full object-cover"
              />
            </div>
          </RevealOnScroll>

          <RevealOnScroll delay={40} className="lg:col-span-4">
            <div className="flex h-full flex-col justify-between rounded-2xl border border-border bg-card p-6 text-card-foreground">
              <div>
                <h2 className="font-heading text-2xl font-semibold text-foreground">
                  Problem Statement
                </h2>
                <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
                  Managing multiple social media accounts across disconnected native apps creates
                  credential risk, inconsistent messaging, missed publishing windows, and ad-hoc
                  approval threads across spreadsheets and chat.
                </p>
              </div>
            </div>
          </RevealOnScroll>

          <RevealOnScroll delay={80} className="lg:col-span-4">
            <div className="flex h-full flex-col justify-between rounded-2xl border border-border bg-card p-6 text-card-foreground">
              <div>
                <h2 className="font-heading text-2xl font-semibold text-foreground">
                  Our Solution
                </h2>
                <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
                  SocialPilot unifies account authorization, team roles, content drafting, approval
                  gates, background scheduling queues, and campaign analytics inside one
                  organization-scoped workspace.
                </p>
              </div>
            </div>
          </RevealOnScroll>
        </div>
      </section>

      {/* End-to-End Workflow */}
      <section className="border-t border-border py-14 sm:py-16">
        <div className="mx-auto max-w-7xl px-5 sm:px-6">
          <RevealOnScroll>
            <h2 className="font-heading text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
              End-to-End Workflow
            </h2>
            <p className="mt-2.5 text-sm text-muted-foreground sm:text-base">
              Every stage from workspace creation to reporting follows a clear operational sequence.
            </p>
          </RevealOnScroll>

          <ol className="mt-8 grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-8">
            {WORKFLOW_STEPS.map((step, idx) => (
              <RevealOnScroll key={step.num} delay={idx * 25}>
                <li className="flex h-full flex-col justify-between rounded-xl border border-border bg-card p-4 text-card-foreground">
                  <span className="text-[11px] font-semibold tabular-nums text-brand">
                    {step.num}
                  </span>
                  <span className="mt-2 text-xs font-semibold leading-snug text-foreground">
                    {step.title}
                  </span>
                </li>
              </RevealOnScroll>
            ))}
          </ol>
        </div>
      </section>

      {/* Core Modules */}
      <section className="border-t border-border bg-card/40 py-14 sm:py-16">
        <div className="mx-auto max-w-7xl px-5 sm:px-6">
          <RevealOnScroll>
            <h2 className="font-heading text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
              Core Modules
            </h2>
          </RevealOnScroll>

          <div className="mt-8 grid gap-5 md:grid-cols-3">
            {CORE_MODULES.map((mod, idx) => (
              <RevealOnScroll key={mod.title} delay={idx * 40}>
                <div className="h-full rounded-2xl border border-border bg-card p-6 text-card-foreground">
                  <h3 className="text-base font-semibold text-foreground">{mod.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
                    {mod.description}
                  </p>
                </div>
              </RevealOnScroll>
            ))}
          </div>
        </div>
      </section>

      {/* System Architecture */}
      <section className="border-t border-border py-14 sm:py-16">
        <div className="mx-auto max-w-7xl px-5 sm:px-6">
          <RevealOnScroll>
            <h2 className="font-heading text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
              System Architecture
            </h2>
            <p className="mt-2.5 max-w-3xl text-sm leading-relaxed text-muted-foreground sm:text-base">
              A modular full-stack architecture separating API requests, real-time WebSocket
              updates, and asynchronous publishing workers.
            </p>
          </RevealOnScroll>

          <div className="mt-8 grid gap-4 md:grid-cols-4">
            {ARCHITECTURE_NODES.map((node, idx) => (
              <RevealOnScroll key={node.title} delay={idx * 40}>
                <div className="relative flex h-full flex-col rounded-2xl border border-border bg-card p-5 text-card-foreground">
                  <span className="text-[11px] font-semibold uppercase tracking-wider text-brand">
                    {node.layer}
                  </span>
                  <h3 className="mt-2 text-base font-semibold text-foreground">{node.title}</h3>
                  <p className="mt-2 text-xs leading-relaxed text-muted-foreground">
                    {node.detail}
                  </p>
                  {idx < ARCHITECTURE_NODES.length - 1 && (
                    <ArrowRight
                      aria-hidden="true"
                      className="mt-4 hidden h-4 w-4 text-muted-foreground md:block"
                    />
                  )}
                </div>
              </RevealOnScroll>
            ))}
          </div>

          {/* Explicit Data Flow Summary */}
          <RevealOnScroll delay={80}>
            <div className="mt-6 grid gap-3 rounded-2xl border border-border bg-card p-5 text-xs text-muted-foreground sm:grid-cols-2 lg:grid-cols-4">
              <div>
                <span className="font-semibold text-foreground">Frontend ↔ API:</span> React
                communicates with FastAPI via REST APIs and WebSocket.
              </div>
              <div>
                <span className="font-semibold text-foreground">Persistence &amp; Cache:</span>{" "}
                FastAPI uses PostgreSQL for persistent data and Redis for caching, brokering, and
                event distribution.
              </div>
              <div>
                <span className="font-semibold text-foreground">Background Jobs:</span> Celery Beat
                triggers periodic schedules; Celery Workers execute queued tasks.
              </div>
              <div>
                <span className="font-semibold text-foreground">Integrations &amp; Media:</span>{" "}
                Composio handles authorized social operations; Cloudinary stores images and videos.
              </div>
            </div>
          </RevealOnScroll>
        </div>
      </section>

      {/* Technology Stack */}
      <section className="border-t border-border bg-card/40 py-14 sm:py-16">
        <div className="mx-auto max-w-7xl px-5 sm:px-6">
          <RevealOnScroll>
            <h2 className="font-heading text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
              Technology Stack
            </h2>
          </RevealOnScroll>

          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {TECH_STACK.map((tech, idx) => {
              const Icon = tech.icon;
              return (
                <RevealOnScroll key={tech.name} delay={idx * 20}>
                  <div className="flex h-full items-start gap-3.5 rounded-2xl border border-border bg-card p-5 text-card-foreground">
                    <span className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-border bg-background text-brand">
                      <Icon className="h-4 w-4" aria-hidden="true" />
                    </span>
                    <div>
                      <h3 className="text-sm font-semibold text-foreground">{tech.name}</h3>
                      <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
                        {tech.description}
                      </p>
                    </div>
                  </div>
                </RevealOnScroll>
              );
            })}
          </div>
        </div>
      </section>

      {/* Security and Access Control */}
      <section className="border-t border-border py-14 sm:py-16">
        <div className="mx-auto max-w-7xl px-5 sm:px-6">
          <RevealOnScroll>
            <div className="rounded-2xl border border-border bg-card p-6 text-card-foreground sm:p-8">
              <div className="flex items-center gap-2.5 text-brand">
                <ShieldCheck className="h-5 w-5" aria-hidden="true" />
                <span className="text-xs font-semibold uppercase tracking-wider">
                  Access Control &amp; Isolation
                </span>
              </div>
              <h2 className="mt-3 font-heading text-2xl font-semibold text-foreground sm:text-3xl">
                Security and Access Control
              </h2>
              <p className="mt-3 max-w-3xl text-sm leading-relaxed text-muted-foreground sm:text-base">
                SocialPilot enforces strict organization isolation so every query, media asset, and
                social account remains scoped to its tenant. Role-based access control (RBAC) pairs
                with explicit account assignments and approval workflows so only authorized
                reviewers can release scheduled content.
              </p>
            </div>
          </RevealOnScroll>
        </div>
      </section>

      <CallToAction />
    </PublicLayout>
  );
}
