import {
  AlertCircle,
  AlertTriangle,
  BarChart3,
  BellRing,
  CheckCircle2,
  ClipboardCheck,
  FileSpreadsheet,
  Info,
  Link2Off,
  Megaphone,
  Send,
  ShieldAlert,
  Users,
} from "lucide-react";

export const CATEGORY_META = {
  PUBLISHING: {
    label: "Publishing",
    icon: Send,
  },
  APPROVAL: {
    label: "Approval",
    icon: ClipboardCheck,
  },
  SOCIAL_ACCOUNTS: {
    label: "Social Accounts",
    icon: Link2Off,
  },
  CAMPAIGNS: {
    label: "Campaigns",
    icon: Megaphone,
  },
  TEAM_MANAGEMENT: {
    label: "Team Management",
    icon: Users,
  },
  ANALYTICS: {
    label: "Analytics",
    icon: BarChart3,
  },
  REPORTS: {
    label: "Reports",
    icon: FileSpreadsheet,
  },
  SECURITY: {
    label: "Security",
    icon: ShieldAlert,
  },
  REMINDERS: {
    label: "Reminders",
    icon: BellRing,
  },
};

export const SEVERITY_META = {
  SUCCESS: {
    label: "Success",
    icon: CheckCircle2,
    containerClass:
      "bg-[#DCFCE7] text-[#00210A] dark:bg-[#005323] dark:text-[#C5FFCA]",
    toastType: "success",
  },
  INFO: {
    label: "Information",
    icon: Info,
    containerClass:
      "bg-[#E0F2FE] text-[#001D32] dark:bg-[#004B74] dark:text-[#CDE5FF]",
    toastType: "info",
  },
  WARNING: {
    label: "Warning",
    icon: AlertTriangle,
    containerClass:
      "bg-[#FFEDD5] text-[#331200] dark:bg-[#763300] dark:text-[#FFDBCA]",
    toastType: "warning",
  },
  ERROR: {
    label: "Error",
    icon: AlertCircle,
    containerClass:
      "bg-[#FFDAD6] text-[#93000B] dark:bg-[#93000B] dark:text-[#FFDAD6]",
    toastType: "error",
  },
  ACTION_REQUIRED: {
    label: "Action required",
    icon: AlertTriangle,
    containerClass:
      "bg-[#FFDBCB] text-[#552000] dark:bg-[#793100] dark:text-[#FFDBCB]",
    toastType: "warning",
  },
};

export function formatRelativeTime(isoDate) {
  if (!isoDate) return "";
  const date = new Date(isoDate);
  if (Number.isNaN(date.getTime())) return "";
  const diffSec = Math.floor((Date.now() - date.getTime()) / 1000);
  if (diffSec < 60) return "Just now";
  const diffMin = Math.floor(diffSec / 60);
  if (diffMin < 60) return `${diffMin}m ago`;
  const diffHr = Math.floor(diffMin / 60);
  if (diffHr < 24) return `${diffHr}h ago`;
  const diffDay = Math.floor(diffHr / 24);
  if (diffDay === 1) return "Yesterday";
  if (diffDay < 7) return `${diffDay}d ago`;
  return date.toLocaleDateString();
}

export function formatExactOrgTime(isoDate, timeZone = "UTC") {
  if (!isoDate) return "";
  const date = new Date(isoDate);
  if (Number.isNaN(date.getTime())) return "";
  try {
    return new Intl.DateTimeFormat(undefined, {
      dateStyle: "medium",
      timeStyle: "short",
      timeZone: timeZone || "UTC",
    }).format(date);
  } catch {
    return date.toLocaleString();
  }
}

export function getOrgDateKey(isoDate, timeZone = "UTC") {
  const date = new Date(isoDate);
  try {
    return new Intl.DateTimeFormat("en-CA", {
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      timeZone: timeZone || "UTC",
    }).format(date);
  } catch {
    return date.toISOString().slice(0, 10);
  }
}

export function groupNotificationsByOrgDate(notifications = [], timeZone = "UTC") {
  const now = new Date();
  const todayKey = getOrgDateKey(now.toISOString(), timeZone);
  const yesterdayDate = new Date(now.getTime() - 24 * 60 * 60 * 1000);
  const yesterdayKey = getOrgDateKey(yesterdayDate.toISOString(), timeZone);

  const groups = {
    Today: [],
    Yesterday: [],
    Earlier: [],
  };

  for (const item of notifications) {
    const key = getOrgDateKey(item.created_at, timeZone);
    if (key === todayKey) {
      groups.Today.push(item);
    } else if (key === yesterdayKey) {
      groups.Yesterday.push(item);
    } else {
      groups.Earlier.push(item);
    }
  }

  return Object.entries(groups).filter(([, list]) => list.length > 0);
}

export function resolveNotificationAction(notification, fallbackOrgId = null) {
  if (!notification) return null;
  const orgId = notification.organization_id || fallbackOrgId;
  const action = notification.action_type;
  const resId = notification.resource_id;

  if (!action) return null;

  if (!orgId) {
    if (notification.category === "SECURITY") {
      return { label: "Account Security", to: "/account/sessions", requiredPermission: null };
    }
    return null;
  }

  switch (action) {
    case "REVIEW_POST":
      return {
        label: "Review Post",
        to: `/workspace/${orgId}/calendar`,
        requiredPermission: "posts.approve",
      };
    case "VIEW_POST_DETAILS":
      return {
        label: "View Post Details",
        to: `/workspace/${orgId}/calendar`,
        requiredPermission: "posts.view",
      };
    case "VIEW_PUBLISHING_PROGRESS":
      return {
        label: "View Publishing Progress",
        to: resId
          ? `/workspace/${orgId}/publishing/jobs/${resId}`
          : `/workspace/${orgId}/publishing`,
        requiredPermission: "publishing.history.view",
      };
    case "RETRY_PUBLISHING":
      return {
        label: "Retry Publishing",
        to: resId
          ? `/workspace/${orgId}/publishing/jobs/${resId}`
          : `/workspace/${orgId}/publishing`,
        requiredPermission: "posts.publish",
      };
    case "RECONNECT_ACCOUNT":
      return {
        label: "Reconnect Account",
        to: resId
          ? `/workspace/${orgId}/social-accounts/${resId}`
          : `/workspace/${orgId}/social-accounts`,
        requiredPermission: "social_accounts.reconnect",
      };
    case "VIEW_CAMPAIGN":
      return {
        label: "View Campaign",
        to: resId
          ? `/workspace/${orgId}/campaigns/${resId}`
          : `/workspace/${orgId}/campaigns`,
        requiredPermission: "campaigns.view",
      };
    case "VIEW_ANALYTICS":
      return {
        label: "View Analytics",
        to: `/workspace/${orgId}/analytics`,
        requiredPermission: "analytics.read",
      };
    case "DOWNLOAD_REPORT":
      return {
        label: "Download Report",
        to: `/workspace/${orgId}/reports`,
        requiredPermission: "reports.read",
      };
    default:
      return null;
  }
}
