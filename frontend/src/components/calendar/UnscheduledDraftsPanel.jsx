import { CalendarClock, FileEdit, FileText } from "lucide-react";
import { Link } from "react-router-dom";
import { PlatformTag } from "@/components/calendar/PlatformAccents";

export default function UnscheduledDraftsPanel({
  open,
  organizationId,
  drafts = [],
  total = 0,
  isLoading = false,
  canSchedule = false,
  onScheduleDraft,
}) {
  if (!open) return null;

  return (
    <aside
      aria-label="Unscheduled Drafts"
      className="space-y-3 rounded-xl border border-slate-200 bg-white p-4 dark:border-border dark:bg-sidebar"
    >
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <FileText className="h-4 w-4 text-brand" />
          <h2 className="text-sm font-semibold text-[#302E28] dark:text-slate-100">
            Unscheduled Drafts ({total})
          </h2>
        </div>
        <span className="text-xs text-slate-400">No date assigned</span>
      </div>

      {isLoading ? (
        <div className="space-y-2">
          {[1, 2].map((i) => (
            <div
              key={i}
              className="h-16 animate-pulse rounded-lg bg-slate-100 dark:bg-[#302E28]"
            />
          ))}
        </div>
      ) : drafts.length === 0 ? (
        <p className="py-4 text-center text-xs text-muted-foreground">
          No unscheduled drafts available.
        </p>
      ) : (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
          {drafts.map((draft) => (
            <div
              key={draft.post_id}
              className="flex flex-col justify-between gap-2 rounded-lg border border-slate-200 bg-[#F4F0E6] p-3 dark:border-border dark:bg-card"
            >
              <div className="space-y-1.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="rounded-full bg-slate-200 px-2 py-0.5 text-[11px] font-medium text-slate-700 dark:bg-[#3A3730] dark:text-slate-300">
                    {draft.status.replaceAll("_", " ")}
                  </span>
                  <span className="text-[11px] text-slate-400">
                    {draft.author_name || "Team Member"}
                  </span>
                </div>
                <p className="line-clamp-2 text-xs font-medium text-[#302E28] dark:text-slate-100">
                  {draft.title || draft.caption_preview || "Untitled Draft"}
                </p>
                <div className="flex flex-wrap gap-1">
                  {(draft.platforms || []).map((p) => (
                    <PlatformTag key={p} platform={p} />
                  ))}
                </div>
              </div>

              <div className="flex items-center justify-end gap-2 border-t border-slate-200 pt-2 dark:border-border">
                <Link
                  to={`/workspace/${organizationId}/posts/new?post_id=${draft.post_id}`}
                  className="inline-flex items-center gap-1 rounded border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:bg-sidebar dark:text-slate-200"
                >
                  <FileEdit className="h-3 w-3" />
                  Edit Draft
                </Link>
                {canSchedule && (
                  <button
                    type="button"
                    onClick={() => onScheduleDraft(draft)}
                    className="inline-flex items-center gap-1 rounded bg-primary px-2.5 py-1 text-[11px] font-medium text-primary-foreground hover:bg-primary-hover"
                  >
                    <CalendarClock className="h-3 w-3" />
                    Schedule Post
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </aside>
  );
}
