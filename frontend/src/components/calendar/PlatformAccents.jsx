import { Globe } from "lucide-react";

export const PLATFORM_COLORS = {
  LINKEDIN: "#0A66C2",
  INSTAGRAM: "#E4405F",
  FACEBOOK: "#1877F2",
  TWITTER: "#64748B",
  PINTEREST: "#E60023",
};

export const PLATFORM_LABELS = {
  LINKEDIN: "LinkedIn",
  INSTAGRAM: "Instagram",
  FACEBOOK: "Facebook",
  TWITTER: "X / Twitter",
  PINTEREST: "Pinterest",
};

export function PlatformDot({ platform, className = "h-2.5 w-2.5" }) {
  const color = PLATFORM_COLORS[platform] || "#705B44";
  return (
    <span
      title={PLATFORM_LABELS[platform] || platform}
      className={`inline-block shrink-0 rounded-full ${className}`}
      style={{ backgroundColor: color }}
    />
  );
}

export function PlatformTag({ platform }) {
  const color = PLATFORM_COLORS[platform] || "#705B44";
  return (
    <span
      className="inline-flex items-center gap-1 rounded-full border border-border bg-card text-card-foreground px-2 py-0.5 text-[11px] font-medium text-slate-700  dark:text-slate-200"
      style={{ borderLeftWidth: "3px", borderLeftColor: color }}
    >
      <span>{PLATFORM_LABELS[platform] || platform}</span>
    </span>
  );
}

export function formatDateTimeInTz(isoOrDate, ianaTimezone = "UTC") {
  if (!isoOrDate) return "—";
  try {
    const dt = typeof isoOrDate === "string" ? new Date(isoOrDate) : isoOrDate;
    return new Intl.DateTimeFormat("en-US", {
      timeZone: ianaTimezone,
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    }).format(dt);
  } catch {
    return String(isoOrDate);
  }
}

export function getLocalDateAndTimeParts(dateObj, ianaTimezone = "UTC") {
  try {
    const parts = new Intl.DateTimeFormat("en-CA", {
      timeZone: ianaTimezone,
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    }).formatToParts(dateObj);
    const map = Object.fromEntries(parts.map((p) => [p.type, p.value]));
    const hour = map.hour === "24" ? "00" : map.hour;
    return {
      date: `${map.year}-${map.month}-${map.day}`,
      time: `${hour}:${map.minute}`,
    };
  } catch {
    return {
      date: dateObj.toISOString().slice(0, 10),
      time: dateObj.toISOString().slice(11, 16),
    };
  }
}

export function TimezonePill({ timezone = "UTC" }) {
  return (
    <span className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-muted/60 px-2.5 py-1 font-mono text-xs text-slate-600  dark:text-slate-300">
      <Globe className="h-3.5 w-3.5 text-brand" />
      <span>{timezone}</span>
    </span>
  );
}
