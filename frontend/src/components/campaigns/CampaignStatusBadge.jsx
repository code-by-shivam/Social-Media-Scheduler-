import { Archive, CalendarClock, CheckCircle2, FileEdit, PauseCircle, PlayCircle } from "lucide-react";

const STATUS_MAP = {
  DRAFT: {
    label: "Draft",
    icon: FileEdit,
    cls: "bg-secondary text-secondary-foreground border-border",
  },
  PLANNED: {
    label: "Planned",
    icon: CalendarClock,
    cls: "bg-[#E0F2FE] text-[#006398] border-[#BAE6FD] dark:bg-[#0C4A6E] dark:text-[#93CCFF] dark:border-[#075985]",
  },
  ACTIVE: {
    label: "Active",
    icon: PlayCircle,
    cls: "bg-[#DCFCE7] text-[#006E2D] border-[#BBF7D0] dark:bg-[#14532D] dark:text-[#62DF7D] dark:border-[#166534]",
  },
  PAUSED: {
    label: "Paused",
    icon: PauseCircle,
    cls: "bg-[#FEF3C7] text-[#904D00] border-[#FDE68A] dark:bg-[#78350F] dark:text-[#FFB77D] dark:border-[#92400E]",
  },
  COMPLETED: {
    label: "Completed",
    icon: CheckCircle2,
    cls: "bg-[#EFE9DC] text-brand border-[#BAC6FF] dark:bg-[#3A3730] dark:text-[#D0AC80] dark:border-brand",
  },
  ARCHIVED: {
    label: "Archived",
    icon: Archive,
    cls: "bg-muted text-muted-foreground border-border",
  },
};

export const OBJECTIVE_LABELS = {
  BRAND_AWARENESS: "Brand Awareness",
  PRODUCT_LAUNCH: "Product Launch",
  LEAD_GENERATION: "Lead Generation",
  WEBSITE_TRAFFIC: "Website Traffic",
  AUDIENCE_ENGAGEMENT: "Audience Engagement",
  EVENT_PROMOTION: "Event Promotion",
  PRODUCT_PROMOTION: "Product Promotion",
  CUSTOM: "Custom",
};

export default function CampaignStatusBadge({ status }) {
  const cfg = STATUS_MAP[status] || STATUS_MAP.DRAFT;
  const Icon = cfg.icon;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${cfg.cls}`}
    >
      <Icon className="h-3.5 w-3.5" />
      <span>{cfg.label}</span>
    </span>
  );
}
