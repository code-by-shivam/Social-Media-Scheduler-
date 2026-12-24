import {
  Ban,
  CalendarClock,
  Copy,
  ExternalLink,
  PenSquare,
  Repeat,
  X,
} from "lucide-react";
import { Link } from "react-router-dom";
import PublishingStatusBadge from "@/components/publishing/PublishingStatusBadge";
import {
  formatDateTimeInTz,
  PlatformDot,
  PlatformTag,
} from "@/components/calendar/PlatformAccents";

export default function PostDetailsDrawer({
  event,
  organizationId,
  onClose,
  onReschedule,
  onCancelSchedule,
  onDuplicateAsDraft,
  canCreate = false,
  isDuplicating = false,
}) {
  if (!event) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="post-details-drawer-title"
      className="fixed inset-0 z-50 flex justify-end bg-slate-950/50 backdrop-blur-[1px]"
    >
      <div className="flex h-full w-full max-w-md flex-col border-l border-slate-200 bg-white shadow-2xl dark:border-border dark:bg-sidebar">
        <header className="flex items-start justify-between gap-3 border-b border-slate-200 px-5 py-4 dark:border-border">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <PublishingStatusBadge status={event.status} />
              {event.is_recurring && (
                <span className="inline-flex items-center gap-1 rounded-full bg-[#EFE9DC] px-2 py-0.5 text-[11px] font-medium text-brand">
                  <Repeat className="h-3 w-3" />
                  {event.recurrence_frequency || "RECURRING"}
                  {event.is_preview ? " (Preview)" : ""}
                </span>
              )}
            </div>
            <h2
              id="post-details-drawer-title"
              className="mt-2 truncate text-base font-semibold text-[#302E28] dark:text-slate-100"
            >
              {event.title}
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close details"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            <X className="h-4 w-4" />
          </button>
        </header>

        <div className="flex-1 space-y-5 overflow-y-auto p-5">
          {/* Timing & Metadata */}
          <div className="space-y-2 rounded-xl border border-slate-200 bg-[#F4F0E6] p-3.5 text-xs dark:border-border dark:bg-card">
            <div className="flex items-center justify-between">
              <span className="text-slate-500">Planned Time</span>
              <span className="font-mono font-medium text-slate-800 tabular-nums dark:text-slate-200">
                {formatDateTimeInTz(event.scheduled_for, event.organization_timezone)}
              </span>
            </div>
            {event.published_at && (
              <div className="flex items-center justify-between">
                <span className="text-slate-500">Actual Published</span>
                <span className="font-mono font-medium text-emerald-700 tabular-nums dark:text-emerald-400">
                  {formatDateTimeInTz(event.published_at, event.organization_timezone)}
                </span>
              </div>
            )}
            <div className="flex items-center justify-between">
              <span className="text-slate-500">Timezone</span>
              <span className="font-mono text-foreground">
                {event.organization_timezone}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-slate-500">Author</span>
              <span className="font-medium text-foreground">
                {event.author_name || "Organization Member"}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-slate-500">Approval Status</span>
              <span className="font-medium text-foreground">
                {String(event.approval_status || "NOT_REQUIRED").replaceAll("_", " ")}
              </span>
            </div>
          </div>

          {/* Caption */}
          <div>
            <p className="mb-1.5 text-xs font-medium text-muted-foreground">Caption</p>
            <div className="whitespace-pre-wrap rounded-xl border border-border bg-card text-card-foreground p-3.5 text-sm text-[#302E28]  dark:text-slate-200">
              {event.full_caption || "No text content"}
            </div>
          </div>

          {/* Media Thumbnails */}
          {event.media_thumbnails && event.media_thumbnails.length > 0 && (
            <div>
              <p className="mb-1.5 text-xs font-medium text-muted-foreground">
                Media Attachments ({event.media_thumbnails.length})
              </p>
              <div className="grid grid-cols-3 gap-2">
                {event.media_thumbnails.map((url, idx) => (
                  <img
                    key={idx}
                    src={url}
                    alt={`Attachment ${idx + 1}`}
                    className="h-20 w-full rounded-lg border border-slate-200 object-cover dark:border-border"
                  />
                ))}
              </div>
            </div>
          )}

          {/* Expandable Account Targets */}
          <div>
            <div className="mb-2 flex items-center justify-between">
              <p className="text-xs font-medium text-muted-foreground">
                Target Accounts ({event.target_count})
              </p>
              <div className="flex flex-wrap gap-1">
                {(event.platforms || []).map((p) => (
                  <PlatformTag key={p} platform={p} />
                ))}
              </div>
            </div>
            <div className="space-y-2">
              {(event.targets || []).map((t, idx) => (
                <div
                  key={t.target_id || `${t.social_account_id}-${idx}`}
                  className="flex items-center justify-between gap-2 rounded-lg border border-slate-200 p-2.5 text-xs dark:border-border"
                >
                  <div className="flex min-w-0 items-center gap-2">
                    <PlatformDot platform={t.platform} />
                    <div className="min-w-0">
                      <p className="truncate font-medium text-foreground">
                        {t.account_name}
                      </p>
                      <p className="text-[11px] text-slate-500">{t.platform}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <PublishingStatusBadge status={t.status} />
                    {t.external_post_url && (
                      <a
                        href={t.external_post_url}
                        target="_blank"
                        rel="noreferrer"
                        className="text-brand hover:underline"
                        title="Open published post"
                      >
                        <ExternalLink className="h-3.5 w-3.5" />
                      </a>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {event.is_preview && (
            <div className="rounded-lg border border-sky-200 bg-sky-50 p-3 text-xs text-sky-800 dark:border-sky-900 dark:bg-sky-950/40 dark:text-sky-300">
              This is a previewed future occurrence of a recurring series. Manage the series in{" "}
              <Link
                to={`/workspace/${organizationId}/publishing/recurring`}
                className="font-semibold underline"
              >
                Recurring Posts
              </Link>
              .
            </div>
          )}
        </div>

        <footer className="flex flex-wrap items-center justify-end gap-2 border-t border-slate-200 px-5 py-4 dark:border-border">
          {event.job_id && (
            <Link
              to={`/workspace/${organizationId}/publishing/jobs/${event.job_id}`}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:text-slate-200"
            >
              <ExternalLink className="h-3.5 w-3.5" />
              Publishing Progress
            </Link>
          )}
          {canCreate && event.job_id && (
            <button
              type="button"
              disabled={isDuplicating}
              onClick={() => onDuplicateAsDraft(event.job_id)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50 dark:border-border dark:text-slate-200"
            >
              <Copy className="h-3.5 w-3.5" />
              {isDuplicating ? "Duplicating..." : "Duplicate as Draft"}
            </button>
          )}
          {event.can_cancel && (
            <button
              type="button"
              onClick={() => onCancelSchedule(event)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-red-200 px-3 py-1.5 text-xs font-medium text-red-700 hover:bg-red-50 dark:border-red-900 dark:text-red-300"
            >
              <Ban className="h-3.5 w-3.5" />
              Cancel Schedule
            </button>
          )}
          {event.can_reschedule ? (
            <button
              type="button"
              onClick={() => onReschedule(event)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-3.5 py-1.5 text-xs font-medium text-primary-foreground hover:bg-primary-hover"
            >
              <CalendarClock className="h-3.5 w-3.5" />
              Reschedule
            </button>
          ) : (
            <Link
              to={`/workspace/${organizationId}/posts/new?post_id=${event.post_id}`}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:text-slate-200"
            >
              <PenSquare className="h-3.5 w-3.5" />
              Edit Post
            </Link>
          )}
        </footer>
      </div>
    </div>
  );
}
