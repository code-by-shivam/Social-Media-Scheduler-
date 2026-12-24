import { ShieldCheck, UserCog, Users } from "lucide-react";
import RevealOnScroll from "@/components/public/RevealOnScroll";

const ROLES = [
  {
    badge: "Top-Level Authority",
    title: "Organization Owner",
    icon: ShieldCheck,
    items: [
      "Workspace management",
      "User management",
      "Permission management",
      "Account management",
    ],
  },
  {
    badge: "Delegated Operations",
    title: "Admin",
    icon: UserCog,
    items: [
      "Assigned management operations",
      "Authorized member management",
      "Authorized content approvals",
    ],
  },
  {
    badge: "Team Classifications",
    title: "Member",
    icon: Users,
    items: ["Content Creator", "Marketing Team", "Business User"],
    note: "Member classifications do not automatically grant additional permissions. Capabilities depend on assigned roles, account access, and approval rules.",
  },
];

export default function TeamHierarchy() {
  return (
    <section className="border-t border-border bg-card/40 py-16 sm:py-20">
      <div className="mx-auto max-w-7xl px-5 sm:px-6">
        <RevealOnScroll>
          <div className="max-w-2xl">
            <h2 className="font-heading text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
              Clear organization hierarchy and permissions
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-muted-foreground sm:text-base">
              Access is scoped to your organization. Member classifications organize your team,
              while explicit permissions and social account assignments control what each person
              can do.
            </p>
          </div>
        </RevealOnScroll>

        <div className="mt-10 grid gap-5 md:grid-cols-3">
          {ROLES.map((role, idx) => {
            const Icon = role.icon;
            return (
              <RevealOnScroll key={role.title} delay={idx * 40}>
                <div className="flex h-full flex-col rounded-2xl border border-border bg-card p-6 text-card-foreground">
                  <div className="flex items-center justify-between gap-2">
                    <span
                      className={`rounded-md px-2.5 py-1 text-[11px] font-semibold ${
                        idx === 0
                          ? "bg-primary text-primary-foreground"
                          : "border border-border bg-background text-muted-foreground"
                      }`}
                    >
                      {role.badge}
                    </span>
                    <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-border bg-background text-brand">
                      <Icon className="h-4 w-4" aria-hidden="true" />
                    </span>
                  </div>

                  <h3 className="mt-4 font-heading text-xl font-semibold text-foreground">
                    {role.title}
                  </h3>

                  <ul className="mt-4 space-y-2 text-sm text-muted-foreground">
                    {role.items.map((item) => (
                      <li key={item} className="flex items-center gap-2">
                        <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-brand" />
                        <span>{item}</span>
                      </li>
                    ))}
                  </ul>

                  {role.note && (
                    <p className="mt-5 border-t border-border pt-4 text-xs leading-relaxed text-muted-foreground">
                      {role.note}
                    </p>
                  )}
                </div>
              </RevealOnScroll>
            );
          })}
        </div>
      </div>
    </section>
  );
}
