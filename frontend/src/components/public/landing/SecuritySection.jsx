import { Building2, CheckSquare, FileText, KeyRound, Layers, Shield } from "lucide-react";
import RevealOnScroll from "@/components/public/RevealOnScroll";

const SAFEGUARDS = [
  {
    icon: Building2,
    title: "Organization-scoped access",
    description:
      "Workspace data, social accounts, and media remain isolated within each organization tenant.",
  },
  {
    icon: Shield,
    title: "Role-based access control",
    description:
      "Owners and authorized admins control who can draft, approve, publish, or manage accounts.",
  },
  {
    icon: KeyRound,
    title: "Authorized social account connections",
    description:
      "Accounts are linked via authorized OAuth connections without sharing raw social passwords.",
  },
  {
    icon: CheckSquare,
    title: "Content approval workflows",
    description:
      "Posts requiring review stay queued until an authorized reviewer approves them for release.",
  },
  {
    icon: Layers,
    title: "Background publishing queues",
    description:
      "Scheduled and recurring posts are dispatched asynchronously through dedicated worker queues.",
  },
  {
    icon: FileText,
    title: "Publishing history and audit logs",
    description:
      "Track publication attempts, timestamps, and outcomes across your organization.",
  },
];

export default function SecuritySection() {
  return (
    <section className="border-t border-border py-16 sm:py-20">
      <div className="mx-auto max-w-7xl px-5 sm:px-6">
        <RevealOnScroll>
          <div className="max-w-2xl">
            <h2 className="font-heading text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
              Architectural safeguards by design
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-muted-foreground sm:text-base">
              Built around multi-tenant isolation, explicit account authorization, and traceable
              publishing queues.
            </p>
          </div>
        </RevealOnScroll>

        <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {SAFEGUARDS.map((item, idx) => {
            const Icon = item.icon;
            return (
              <RevealOnScroll key={item.title} delay={idx * 30}>
                <div className="h-full rounded-2xl border border-border bg-card p-6 text-card-foreground">
                  <span className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-border bg-background text-brand">
                    <Icon className="h-4 w-4" aria-hidden="true" />
                  </span>
                  <h3 className="mt-4 text-sm font-semibold text-foreground">{item.title}</h3>
                  <p className="mt-2 text-xs leading-relaxed text-muted-foreground">
                    {item.description}
                  </p>
                </div>
              </RevealOnScroll>
            );
          })}
        </div>
      </div>
    </section>
  );
}
