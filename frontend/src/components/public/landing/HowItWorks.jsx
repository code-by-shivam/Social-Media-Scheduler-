import RevealOnScroll from "@/components/public/RevealOnScroll";

const STEPS = [
  {
    step: "Step 1",
    title: "Create Organization",
    description:
      "Register through the owner signup flow to initialize an isolated organization workspace.",
  },
  {
    step: "Step 2",
    title: "Build Your Team",
    description:
      "Create member accounts directly inside your workspace and assign explicit roles and permissions.",
  },
  {
    step: "Step 3",
    title: "Connect Social Accounts",
    description:
      "Authorize supported social media accounts via OAuth and assign access to team members.",
  },
  {
    step: "Step 4",
    title: "Create and Schedule",
    description:
      "Compose content, customize per platform, obtain approval when required, and schedule publishing.",
  },
  {
    step: "Step 5",
    title: "Analyze Results",
    description:
      "Track publication outcomes, review available social metrics, and export stakeholder reports.",
  },
];

export default function HowItWorks() {
  return (
    <section
      id="how-it-works"
      className="scroll-mt-20 border-t border-border bg-card/40 py-16 sm:py-20"
    >
      <div className="mx-auto max-w-7xl px-5 sm:px-6">
        <RevealOnScroll>
          <div className="max-w-2xl">
            <h2 className="font-heading text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
              How It Works
            </h2>
            <p className="mt-2.5 text-sm leading-relaxed text-muted-foreground sm:text-base">
              A clear five-step workflow from workspace setup to published results.
            </p>
          </div>
        </RevealOnScroll>

        <ol className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {STEPS.map((item, idx) => (
            <RevealOnScroll key={item.step} delay={idx * 40}>
              <li className="flex h-full flex-col rounded-2xl border border-border bg-card p-5 text-card-foreground">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-brand">
                  {item.step}
                </span>
                <h3 className="mt-2 text-sm font-semibold text-foreground">{item.title}</h3>
                <p className="mt-2 text-xs leading-relaxed text-muted-foreground">
                  {item.description}
                </p>
              </li>
            </RevealOnScroll>
          ))}
        </ol>
      </div>
    </section>
  );
}
