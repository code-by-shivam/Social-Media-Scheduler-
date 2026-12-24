import { ArrowUpRight, Check, MailOpen, ShieldAlert, X } from "lucide-react";
import { useNavigate } from "react-router-dom";
import {
  CATEGORY_META,
  formatExactOrgTime,
  resolveNotificationAction,
  SEVERITY_META,
} from "@/utils/notificationPresentation";

export default function NotificationDetailModal({
  notification,
  organizationId = null,
  organizationTimezone = "UTC",
  permissions = null,
  onClose,
  onToggleRead,
}) {
  const navigate = useNavigate();
  if (!notification) return null;

  const sev = SEVERITY_META[notification.severity] || SEVERITY_META.INFO;
  const cat = CATEGORY_META[notification.category] || { label: notification.category };
  const SevIcon = sev.icon;
  const action = resolveNotificationAction(notification, organizationId);

  const isOwner = Boolean(permissions?.is_owner || permissions?.role === "OWNER");
  const permSet = new Set(permissions?.permissions || []);
  const hasPermission =
    !action?.requiredPermission || isOwner || permSet.has(action.requiredPermission);

  const handleActionClick = () => {
    if (!action || !hasPermission) return;
    onClose();
    navigate(action.to);
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Notification details"
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-[1px]"
      onClick={onClose}
    >
      <div
        className="w-full max-w-lg rounded-xl border border-border bg-card text-card-foreground shadow-xl "
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-3 border-b border-slate-200 px-5 py-4 dark:border-border">
          <div className="flex items-start gap-3">
            <div
              className={`mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${sev.containerClass}`}
            >
              <SevIcon className="h-5 w-5" />
            </div>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-700 dark:bg-[#3A3730] dark:text-slate-300">
                  {cat.label}
                </span>
                <span className={`rounded-md px-2 py-0.5 text-[11px] font-semibold ${sev.containerClass}`}>
                  {sev.label}
                </span>
              </div>
              <h2 className="mt-1.5 text-base font-semibold text-slate-900 dark:text-[#F4EFE4]">
                {notification.title}
              </h2>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close notification details"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600 dark:hover:bg-muted dark:hover:text-slate-200"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="space-y-4 px-5 py-4">
          <p className="text-sm leading-relaxed text-slate-700 dark:text-[#B8B0A3]">
            {notification.message}
          </p>

          <div className="rounded-lg border border-border bg-muted/60 px-3.5 py-2.5 text-xs text-slate-600  dark:text-slate-300">
            <div className="flex items-center justify-between gap-2">
              <span className="font-medium text-muted-foreground">Received</span>
              <span className="tabular-nums font-medium">
                {formatExactOrgTime(notification.created_at, organizationTimezone)}
              </span>
            </div>
            {notification.resource_type && (
              <div className="mt-1.5 flex items-center justify-between gap-2">
                <span className="font-medium text-muted-foreground">Resource</span>
                <span className="font-mono text-[11px]">
                  {notification.resource_type}
                  {notification.resource_id ? ` • ${notification.resource_id.slice(0, 8)}` : ""}
                </span>
              </div>
            )}
          </div>

          {action && !hasPermission && (
            <div className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2.5 text-xs text-amber-800 dark:border-amber-900/50 dark:bg-amber-950/30 dark:text-amber-300">
              <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" />
              <span>
                You do not currently have permission ({action.requiredPermission}) to open this destination.
              </span>
            </div>
          )}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200 px-5 py-3.5 dark:border-border">
          <button
            type="button"
            onClick={() => onToggleRead(notification)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 dark:border-border dark:text-slate-200 dark:hover:bg-muted"
          >
            {notification.is_read ? (
              <>
                <MailOpen className="h-3.5 w-3.5" />
                <span>Mark as unread</span>
              </>
            ) : (
              <>
                <Check className="h-3.5 w-3.5" />
                <span>Mark as read</span>
              </>
            )}
          </button>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-muted"
            >
              Close
            </button>
            {action && (
              <button
                type="button"
                disabled={!hasPermission}
                onClick={handleActionClick}
                className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-3.5 py-1.5 text-xs font-semibold text-primary-foreground hover:bg-primary-hover disabled:cursor-not-allowed disabled:opacity-50"
              >
                <span>{action.label}</span>
                <ArrowUpRight className="h-3.5 w-3.5" />
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
