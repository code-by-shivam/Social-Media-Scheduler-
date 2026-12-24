import {
  ArrowDown,
  ArrowRight,
  Briefcase,
  Building2,
  Crown,
  Megaphone,
  PenTool,
  ShieldCheck,
  UserCog,
} from "lucide-react";

const MEMBER_ROLES = [
  {
    name: "Content Creator",
    description: "Drafts, edits, and schedules posts for review.",
    icon: PenTool,
  },
  {
    name: "Marketing Team",
    description: "Coordinates campaigns and publishing calendars.",
    icon: Megaphone,
  },
  {
    name: "Business User",
    description: "Reviews approvals, analytics, and brand alignment.",
    icon: Briefcase,
  },
];

/**
 * Interactive-free visual hierarchy diagram illustrating SocialPilot's
 * organization, administration, and team member permission structure.
 */
export default function OrganizationHierarchyDiagram() {
  return (
    <div
      className="w-full rounded-xl border border-white/10 bg-white/5 p-4 shadow-sm"
      aria-label="Organization hierarchy diagram"
    >
      <div className="flex gap-2.5">
        {/* Left Governance Rail: Owner retains full organization control & audit access */}
        <div className="flex flex-col items-center pt-5 pb-3" aria-hidden="true">
          <div className="h-2 w-2 rounded-full border border-[#D0AC80] bg-[#D0AC80]/40" />
          <div className="w-px flex-1 border-l border-dashed border-[#D0AC80]/50" />
          <span className="my-1.5 rounded bg-[#D0AC80]/15 px-1 py-0.5 text-[9px] font-medium tracking-wide text-[#D0AC80] [writing-mode:vertical-rl] rotate-180">
            Full control &amp; audit
          </span>
          <div className="w-px flex-1 border-l border-dashed border-[#D0AC80]/50" />
          <ArrowDown className="h-3 w-3 shrink-0 text-[#D0AC80]" />
        </div>

        {/* Main Hierarchy Tree */}
        <div className="min-w-0 flex-1">
          {/* Tier 1: Owner */}
          <div className="flex items-center justify-between gap-2 rounded-lg border border-[#D0AC80]/35 bg-[#705B44]/25 px-3 py-2">
            <div className="flex min-w-0 items-center gap-2">
              <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-[#705B44] text-white">
                <Crown className="h-3.5 w-3.5" />
              </div>
              <div className="min-w-0">
                <p className="truncate text-xs font-semibold text-[#F4EFE4]">Owner</p>
                <p className="truncate text-[10px] text-[#D0AC80]">
                  Root authority &amp; audit access
                </p>
              </div>
            </div>
            <span className="inline-flex shrink-0 items-center gap-1 rounded bg-white/10 px-1.5 py-0.5 text-[10px] font-medium text-[#F4EFE4]">
              <ShieldCheck className="h-2.5 w-2.5 text-[#D0AC80]" />
              Full Control
            </span>
          </div>

          {/* Directional Connectors: Owner -> Organization & Owner -> Admin */}
          <div className="relative grid grid-cols-2 gap-2.5 pt-2">
            <div
              className="pointer-events-none absolute top-2 right-[25%] left-[25%] h-px bg-white/20"
              aria-hidden="true"
            />
            <div
              className="pointer-events-none absolute top-0 left-1/2 h-2 w-px -translate-x-1/2 bg-white/20"
              aria-hidden="true"
            />

            <div className="flex flex-col items-center">
              <div className="h-2 w-px bg-white/20" aria-hidden="true" />
              <span className="rounded bg-white/8 px-1.5 py-0.5 text-[9px] font-medium text-[#B8B0A3]">
                Creates org
              </span>
              <ArrowDown className="my-0.5 h-3 w-3 text-[#D0AC80]" aria-hidden="true" />
            </div>

            <div className="flex flex-col items-center">
              <div className="h-2 w-px bg-white/20" aria-hidden="true" />
              <span className="rounded bg-white/8 px-1.5 py-0.5 text-[9px] font-medium text-[#B8B0A3]">
                Invites &amp; permissions
              </span>
              <ArrowDown className="my-0.5 h-3 w-3 text-[#D0AC80]" aria-hidden="true" />
            </div>
          </div>

          {/* Tier 2: Organization & Admin */}
          <div className="grid grid-cols-2 gap-2.5">
            <div className="min-w-0 rounded-lg border border-white/10 bg-white/[0.06] px-2.5 py-2">
              <div className="flex items-center gap-1.5">
                <Building2 className="h-3.5 w-3.5 shrink-0 text-[#D0AC80]" />
                <p className="truncate text-xs font-semibold text-[#F4EFE4]">Organization</p>
              </div>
              <p className="mt-0.5 text-[10px] leading-snug text-[#B8B0A3]">
                Central workspace &amp; governance
              </p>
            </div>

            <div className="min-w-0 rounded-lg border border-white/10 bg-white/[0.06] px-2.5 py-2">
              <div className="flex items-center gap-1.5">
                <UserCog className="h-3.5 w-3.5 shrink-0 text-[#D0AC80]" />
                <p className="truncate text-xs font-semibold text-[#F4EFE4]">Admin</p>
              </div>
              <p className="mt-0.5 text-[10px] leading-snug text-[#B8B0A3]">
                Delegated team management
              </p>
            </div>
          </div>

          {/* Directional Connector: Admin -> Team Members */}
          <div className="grid grid-cols-2 gap-2.5">
            <div aria-hidden="true" />
            <div className="flex flex-col items-center">
              <div className="h-2 w-px bg-white/20" aria-hidden="true" />
              <span className="rounded bg-white/8 px-1.5 py-0.5 text-[9px] font-medium text-[#B8B0A3]">
                Invites &amp; manages
              </span>
              <ArrowDown className="my-0.5 h-3 w-3 text-[#D0AC80]" aria-hidden="true" />
            </div>
          </div>

          {/* Tier 3: Members */}
          <div className="rounded-lg border border-white/10 bg-white/[0.04] p-2.5">
            <div className="mb-2 flex items-center justify-between">
              <span className="text-[10px] font-semibold tracking-wider text-[#B8B0A3] uppercase">
                Members
              </span>
              <span className="text-[10px] text-[#B8B0A3]">Role-based access</span>
            </div>

            <div className="relative space-y-1.5 pl-3">
              <div
                className="pointer-events-none absolute top-2 bottom-2 left-1 w-px bg-white/20"
                aria-hidden="true"
              />

              {MEMBER_ROLES.map((role) => (
                <div key={role.name} className="relative flex items-start gap-2">
                  <div
                    className="pointer-events-none absolute top-3 -left-2 flex items-center"
                    aria-hidden="true"
                  >
                    <div className="h-px w-1.5 bg-white/20" />
                    <ArrowRight className="h-2.5 w-2.5 text-[#D0AC80]" />
                  </div>

                  <div className="flex min-w-0 flex-1 items-start gap-2 rounded-md border border-white/10 bg-sidebar/80 px-2.5 py-1.5">
                    <role.icon className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#D0AC80]" />
                    <div className="min-w-0">
                      <p className="text-xs font-medium text-[#F4EFE4]">{role.name}</p>
                      <p className="text-[11px] leading-snug text-[#B8B0A3]">
                        {role.description}
                      </p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
