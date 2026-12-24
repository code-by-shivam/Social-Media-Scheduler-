import { cn } from "@/lib/utils";

export const PLATFORM_META = {
  LINKEDIN: {
    label: "LinkedIn",
    color: "#0A66C2",
    bgClass: "bg-[#EBF3FC] text-[#0A66C2] dark:bg-[#0A66C2]/20 dark:text-[#60A5FA]",
  },
  INSTAGRAM: {
    label: "Instagram",
    color: "#E4405F",
    bgClass: "bg-[#FDF2F8] text-[#DB2777] dark:bg-[#E4405F]/20 dark:text-[#F472B6]",
  },
  FACEBOOK: {
    label: "Facebook",
    color: "#1877F2",
    bgClass: "bg-[#EFF6FF] text-[#1877F2] dark:bg-[#1877F2]/20 dark:text-[#60A5FA]",
  },
  TWITTER: {
    label: "X / Twitter",
    color: "#0F172A",
    bgClass: "bg-secondary text-secondary-foreground",
  },
  PINTEREST: {
    label: "Pinterest",
    color: "#E60023",
    bgClass: "bg-[#FEF2F2] text-[#E60023] dark:bg-[#E60023]/20 dark:text-[#F87171]",
  },
};

export function PlatformIcon({ platform, className = "w-4 h-4" }) {
  switch (platform) {
    case "LINKEDIN":
      return (
        <svg className={className} viewBox="0 0 24 24" fill="#0A66C2" aria-hidden="true">
          <path d="M19 3a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h14m-.5 15.5v-5.3a3.26 3.26 0 0 0-3.26-3.26c-.85 0-1.84.52-2.28 1.3v-1.11h-2.79v8.37h2.79v-4.93c0-.77.62-1.4 1.39-1.4a1.4 1.4 0 0 1 1.4 1.4v4.93h2.75M6.88 8.56a1.68 1.68 0 0 0 1.68-1.68c0-.93-.75-1.69-1.68-1.69a1.69 1.69 0 0 0-1.69 1.69c0 .93.76 1.68 1.69 1.68m1.39 9.94v-8.37H5.5v8.37h2.77z" />
        </svg>
      );
    case "INSTAGRAM":
      return (
        <svg className={className} viewBox="0 0 24 24" fill="#E4405F" aria-hidden="true">
          <path d="M7.8 2h8.4C19.4 2 22 4.6 22 7.8v8.4a5.8 5.8 0 0 1-5.8 5.8H7.8C4.6 22 2 19.4 2 16.2V7.8A5.8 5.8 0 0 1 7.8 2m-.2 2A3.6 3.6 0 0 0 4 7.6v8.8C4 18.39 5.61 20 7.6 20h8.8a3.6 3.6 0 0 0 3.6-3.6V7.6C20 5.61 18.39 4 16.4 4H7.6m9.65 1.5a1.25 1.25 0 0 1 1.25 1.25A1.25 1.25 0 0 1 17.25 8 1.25 1.25 0 0 1 16 6.75a1.25 1.25 0 0 1 1.25-1.25M12 7a5 5 0 0 1 5 5 5 5 0 0 1-5 5 5 5 0 0 1-5-5 5 5 0 0 1 5-5m0 2a3 3 0 0 0-3 3 3 3 0 0 0 3 3 3 3 0 0 0 3-3 3 3 0 0 0-3-3Z" />
        </svg>
      );
    case "FACEBOOK":
      return (
        <svg className={className} viewBox="0 0 24 24" fill="#1877F2" aria-hidden="true">
          <path d="M12 2.04c-5.5 0-10 4.49-10 10.02 0 5 3.66 9.15 8.44 9.9v-7H7.9v-2.9h2.54V9.85c0-2.51 1.49-3.89 3.78-3.89 1.09 0 2.23.19 2.23.19v2.47h-1.26c-1.24 0-1.63.77-1.63 1.56v1.88h2.78l-.45 2.9h-2.33v7a10 10 0 0 0 8.44-9.9c0-5.53-4.5-10.02-10-10.02Z" />
        </svg>
      );
    case "TWITTER":
      return (
        <svg className={className} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
          <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z" />
        </svg>
      );
    case "PINTEREST":
      return (
        <svg className={className} viewBox="0 0 24 24" fill="#E60023" aria-hidden="true">
          <path d="M9.04 21.54c.96.29 1.93.46 2.96.46a10 10 0 0 0 10-10A10 10 0 0 0 12 2 10 10 0 0 0 2 12c0 4.25 2.67 7.9 6.44 9.34-.09-.78-.18-2.07 0-2.96l1.15-4.94s-.29-.58-.29-1.5c0-1.38.86-2.41 1.84-2.41.86 0 1.26.63 1.26 1.44 0 .86-.57 2.09-.86 3.27-.17.98.52 1.84 1.52 1.84 1.78 0 3.16-1.9 3.16-4.58 0-2.4-1.72-4.04-4.19-4.04-2.82 0-4.48 2.1-4.48 4.31 0 .86.28 1.73.74 2.3.09.06.09.14.06.29l-.29 1.09c0 .17-.11.23-.28.11-1.28-.56-2.02-2.38-2.02-3.85 0-3.16 2.24-6.03 6.56-6.03 3.44 0 6.12 2.47 6.12 5.75 0 3.44-2.13 6.2-5.18 6.2-.97 0-1.92-.52-2.26-1.13l-.67 2.37c-.23.86-.86 2.01-1.29 2.7v-.03Z" />
        </svg>
      );
    default:
      return null;
  }
}

export function AccountAvatar({ account, size = "md" }) {
  const sizeClass = size === "lg" ? "w-12 h-12 text-sm" : "w-11 h-11 text-xs";
  const initials = (account?.account_name || "SA")
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase())
    .join("");

  return (
    <div className="relative shrink-0">
      {account?.profile_image_url ? (
        <img
          src={account.profile_image_url}
          alt={account.account_name}
          className={cn(sizeClass, "rounded-full object-cover border border-slate-200 dark:border-border")}
        />
      ) : (
        <div
          className={cn(
            sizeClass,
            "rounded-full bg-accent text-accent-foreground flex items-center justify-center font-semibold"
          )}
        >
          {initials}
        </div>
      )}
      <span
        title={PLATFORM_META[account?.platform]?.label || account?.platform}
        className="w-5 h-5 rounded-full bg-card border border-border flex items-center justify-center absolute -bottom-1 -right-1 shadow-xs"
      >
        <PlatformIcon platform={account?.platform} className="w-3 h-3" />
      </span>
    </div>
  );
}

const STATUS_STYLES = {
  CONNECTED: {
    label: "Connected",
    badge: "bg-[#F0FDF4] text-[#166534] dark:bg-[#052E16] dark:text-[#BBF7D0]",
    dot: "bg-[#15803D] dark:bg-[#4ADE80]",
  },
  PENDING: {
    label: "Pending Authorization",
    badge: "bg-[#EFF6FF] text-[#1E40AF] dark:bg-[#172554] dark:text-[#BFDBFE]",
    dot: "bg-[#1D4ED8] dark:bg-[#60A5FA]",
  },
  RECONNECT_REQUIRED: {
    label: "Reconnect Required",
    badge: "bg-[#FFFBEB] text-[#92400E] dark:bg-[#451A03] dark:text-[#FDE68A]",
    dot: "bg-[#B45309] dark:bg-[#FBBF24]",
  },
  FAILED: {
    label: "Connection Failed",
    badge: "bg-[#FEF2F2] text-[#991B1B] dark:bg-[#450A0A] dark:text-[#FECACA]",
    dot: "bg-[#DC2626] dark:bg-[#F87171]",
  },
  DISCONNECTED: {
    label: "Disconnected",
    badge: "bg-[#F1F5F9] text-[#334155] dark:bg-secondary dark:text-[#CBD5E1]",
    dot: "bg-[#475569] dark:bg-[#94A3B8]",
  },
  CONFIGURATION_REQUIRED: {
    label: "Configuration Required",
    badge: "bg-[#F5F3FF] text-[#5B21B6] dark:bg-[#2E1065] dark:text-[#DDD6FE]",
    dot: "bg-[#6D28D9] dark:bg-[#A78BFA]",
  },
};

export function AccountStatusBadge({ status }) {
  const cfg = STATUS_STYLES[status] || STATUS_STYLES.DISCONNECTED;
  return (
    <span
      role="status"
      className={cn(
        "inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium whitespace-nowrap",
        cfg.badge
      )}
    >
      <span className={cn("w-1.5 h-1.5 rounded-full shrink-0", cfg.dot)} aria-hidden="true" />
      <span>{cfg.label}</span>
    </span>
  );
}

export function formatRelativeTime(value) {
  if (!value) return "Never";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Never";
  const diffSec = Math.max(0, Math.floor((Date.now() - date.getTime()) / 1000));
  if (diffSec < 60) return "Just now";
  if (diffSec < 3600) return `${Math.floor(diffSec / 60)} mins ago`;
  if (diffSec < 86400) return `${Math.floor(diffSec / 3600)} hours ago`;
  return date.toLocaleDateString();
}
