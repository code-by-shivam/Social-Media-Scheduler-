import {
  AlertTriangle,
  Ban,
  CheckCircle2,
  Clock,
  Layers,
  Loader2,
  RefreshCw,
  XCircle,
} from "lucide-react";

const STATUS_STYLES = {
  SCHEDULED: {
    label: "Scheduled",
    icon: Clock,
    cls: "bg-secondary text-secondary-foreground border-border",
  },
  QUEUED: {
    label: "Queued",
    icon: Layers,
    cls: "bg-[#E0F2FE] text-[#006398] border-[#BAE6FD] dark:bg-[#0C4A6E] dark:text-[#93CCFF] dark:border-[#075985]",
  },
  PUBLISHING: {
    label: "Publishing",
    icon: Loader2,
    spin: true,
    cls: "bg-[#EFE9DC] text-brand border-[#BAC6FF] dark:bg-[#3A3730] dark:text-[#D0AC80] dark:border-brand",
  },
  PUBLISHED: {
    label: "Published",
    icon: CheckCircle2,
    cls: "bg-[#DCFCE7] text-[#006E2D] border-[#BBF7D0] dark:bg-[#14532D] dark:text-[#62DF7D] dark:border-[#166534]",
  },
  PARTIALLY_PUBLISHED: {
    label: "Partially Published",
    icon: AlertTriangle,
    cls: "bg-[#FEF3C7] text-[#904D00] border-[#FDE68A] dark:bg-[#78350F] dark:text-[#FFB77D] dark:border-[#92400E]",
  },
  RETRY_SCHEDULED: {
    label: "Retry Scheduled",
    icon: RefreshCw,
    cls: "bg-[#FEF3C7] text-[#904D00] border-[#FDE68A] dark:bg-[#78350F] dark:text-[#FFB77D] dark:border-[#92400E]",
  },
  FAILED: {
    label: "Failed",
    icon: XCircle,
    cls: "bg-[#FFDAD6] text-[#BF0715] border-[#FECACA] dark:bg-[#7F1D1D] dark:text-[#FFB4AB] dark:border-[#991B1B]",
  },
  CANCELLED: {
    label: "Cancelled",
    icon: Ban,
    cls: "bg-muted text-muted-foreground border-border",
  },
  VERIFICATION_REQUIRED: {
    label: "Verification Required",
    icon: AlertTriangle,
    cls: "bg-[#FEF3C7] text-[#904D00] border-[#F59E0B] dark:bg-[#78350F] dark:text-[#FFB77D] dark:border-[#D97706]",
  },
};

export default function PublishingStatusBadge({ status }) {
  const cfg = STATUS_STYLES[status] || STATUS_STYLES.QUEUED;
  const Icon = cfg.icon;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${cfg.cls}`}
    >
      <Icon className={`h-3.5 w-3.5 ${cfg.spin ? "animate-spin" : ""}`} />
      <span>{cfg.label}</span>
    </span>
  );
}
