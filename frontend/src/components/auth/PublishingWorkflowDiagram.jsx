import {
  ArrowDown,
  CalendarClock,
  Facebook,
  Instagram,
  Linkedin,
  PenSquare,
  Send,
  Twitter,
  Users,
  Youtube,
} from "lucide-react";

const WORKFLOW_STEPS = [
  {
    title: "Create Content",
    description: "Create your post once.",
    icon: PenSquare,
  },
  {
    title: "Select Accounts",
    description: "Choose connected social media accounts.",
    icon: Users,
  },
  {
    title: "Schedule or Publish Now",
    description: "Decide when your content goes live.",
    icon: CalendarClock,
  },
  {
    title: "Automated Publishing",
    description: "Publish across selected platforms.",
    icon: Send,
    isFinal: true,
  },
];

const SOCIAL_PLATFORMS = [
  { name: "LinkedIn", icon: Linkedin },
  { name: "Facebook", icon: Facebook },
  { name: "Instagram", icon: Instagram },
  { name: "YouTube", icon: Youtube },
  { name: "X / Twitter", icon: Twitter },
];

/**
 * Vertically structured product workflow diagram for the login page,
 * illustrating single-post creation through multi-platform publishing.
 */
export default function PublishingWorkflowDiagram() {
  return (
    <div
      className="w-full rounded-xl border border-white/10 bg-white/5 p-4 shadow-sm"
      aria-label="Publishing workflow diagram"
    >
      <div className="flex flex-col">
        {WORKFLOW_STEPS.map((step, index) => (
          <div key={step.title} className="flex flex-col items-center">
            <div
              className={`flex w-full items-center gap-3 rounded-lg border px-3 py-2 ${
                step.isFinal
                  ? "border-[#D0AC80]/35 bg-[#705B44]/25"
                  : "border-white/10 bg-white/[0.06]"
              }`}
            >
              <div
                className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-md ${
                  step.isFinal ? "bg-[#705B44] text-white" : "bg-[#D0AC80]/15 text-[#D0AC80]"
                }`}
              >
                <step.icon className="h-3.5 w-3.5" />
              </div>
              <div className="min-w-0 flex-1">
                <p className="truncate text-xs font-semibold text-[#F4EFE4]">{step.title}</p>
                <p className="truncate text-[11px] leading-snug text-[#B8B0A3]">
                  {step.description}
                </p>
              </div>
            </div>

            {index < WORKFLOW_STEPS.length - 1 && (
              <div className="flex flex-col items-center py-0.5" aria-hidden="true">
                <div className="h-2 w-px bg-white/20" />
                <ArrowDown className="h-3 w-3 text-[#D0AC80]" />
              </div>
            )}
          </div>
        ))}

        {/* Branching CSS connectors from Automated Publishing to 5 social platforms */}
        <div className="relative pt-2" aria-hidden="true">
          <div className="pointer-events-none absolute top-0 left-1/2 h-2 w-px -translate-x-1/2 bg-white/20" />
          <div className="pointer-events-none absolute top-2 right-[10%] left-[10%] h-px bg-white/20" />
          <div className="grid grid-cols-5 gap-1.5">
            {SOCIAL_PLATFORMS.map((platform) => (
              <div key={platform.name} className="flex flex-col items-center">
                <div className="h-2 w-px bg-white/20" />
                <ArrowDown className="h-2.5 w-2.5 text-[#D0AC80]" />
              </div>
            ))}
          </div>
        </div>

        {/* Social Media Platform Targets */}
        <div className="mt-1 grid grid-cols-5 gap-1.5">
          {SOCIAL_PLATFORMS.map((platform) => (
            <div
              key={platform.name}
              className="flex min-w-0 flex-col items-center justify-center gap-1 rounded-lg border border-white/10 bg-sidebar/80 px-1 py-2 text-center"
            >
              <platform.icon className="h-3.5 w-3.5 shrink-0 text-[#D0AC80]" />
              <span className="w-full truncate text-[9.5px] font-medium text-[#F4EFE4]">
                {platform.name}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
