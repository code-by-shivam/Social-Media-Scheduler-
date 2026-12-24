import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import FullCalendar from "@fullcalendar/react";
import "@fullcalendar/react/skeleton.css";
import "@fullcalendar/react/themes/classic/theme.css";
import "@fullcalendar/react/themes/classic/palette.css";
import classicTheme from "@fullcalendar/react/themes/classic";
import dayGridPlugin from "@fullcalendar/react/daygrid";
import timeGridPlugin from "@fullcalendar/react/timegrid";
import listPlugin from "@fullcalendar/react/list";
import interactionPlugin from "@fullcalendar/react/interaction";
import {
  AlertTriangle,
  CalendarClock,
  CalendarDays,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Clock,
  FileText,
  Layers,
  Plus,
  Repeat,
  Search,
  SlidersHorizontal,
} from "lucide-react";
import { toast } from "sonner";
import WorkspaceShell from "@/components/workspace/WorkspaceShell";
import CalendarFilterPanel from "@/components/calendar/CalendarFilterPanel";
import UnscheduledDraftsPanel from "@/components/calendar/UnscheduledDraftsPanel";
import PostDetailsDrawer from "@/components/calendar/PostDetailsDrawer";
import DragRescheduleConfirmDialog from "@/components/calendar/DragRescheduleConfirmDialog";
import QuickCreatePopover from "@/components/calendar/QuickCreatePopover";
import MobileCalendarView from "@/components/calendar/MobileCalendarView";
import {
  getLocalDateAndTimeParts,
  PLATFORM_COLORS,
  PLATFORM_LABELS,
  PlatformDot,
  TimezonePill,
} from "@/components/calendar/PlatformAccents";
import PublishingStatusBadge from "@/components/publishing/PublishingStatusBadge";
import SchedulePostDialog from "@/components/publishing/SchedulePostDialog";
import ReschedulePostDialog from "@/components/publishing/ReschedulePostDialog";
import CancelScheduledPostDialog from "@/components/publishing/CancelScheduledPostDialog";
import { useOrganization } from "@/hooks/useOrganizations";
import { useMyEffectivePermissions } from "@/hooks/usePermissions";
import { usePublishingMutations } from "@/hooks/usePublishing";
import { useSocialAccounts } from "@/hooks/useSocialAccounts";
import {
  useCalendarEvents,
  useCalendarMutations,
  useCalendarSummary,
  useCalendarWebSocket,
  useUnscheduledDrafts,
} from "@/hooks/useCalendar";
import { useCalendarStore } from "@/stores/calendarStore";
import { getApiErrorMessage } from "@/services/api";

const VIEW_OPTIONS = [
  { id: "dayGridMonth", label: "Month" },
  { id: "timeGridWeek", label: "Week" },
  { id: "timeGridDay", label: "Day" },
  { id: "listWeek", label: "List" },
];

function getInitialMonthRange() {
  const now = new Date();
  const start = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), 1));
  const end = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth() + 1, 7));
  return { start: start.toISOString(), end: end.toISOString() };
}

export default function ContentCalendarPage() {
  const { organizationId } = useParams();
  const navigate = useNavigate();
  const calendarRef = useRef(null);

  const { data: org } = useOrganization(organizationId);
  const { data: myPerms } = useMyEffectivePermissions(organizationId);
  const { data: accountsData } = useSocialAccounts(organizationId);
  const accounts = useMemo(
    () => (Array.isArray(accountsData) ? accountsData : accountsData?.items || []),
    [accountsData]
  );

  const {
    viewMode,
    filterPanelOpen,
    draftsPanelOpen,
    filters,
    syncOrganization,
    setViewMode,
    toggleFilterPanel,
    setFilterPanelOpen,
    toggleDraftsPanel,
    setFilters,
    clearFilters,
  } = useCalendarStore();

  useEffect(() => {
    syncOrganization(organizationId);
  }, [organizationId, syncOrganization]);

  const [searchInput, setSearchInput] = useState(filters.search || "");
  useEffect(() => {
    const timer = setTimeout(() => {
      if (filters.search !== searchInput) {
        setFilters({ search: searchInput });
      }
    }, 300);
    return () => clearTimeout(timer);
  }, [searchInput, filters.search, setFilters]);

  const [visibleRange, setVisibleRange] = useState(getInitialMonthRange);
  const [titleText, setTitleText] = useState("");
  const [selectedEvent, setSelectedEvent] = useState(null);
  const [quickCreateState, setQuickCreateState] = useState(null);
  const [pendingDragMove, setPendingDragMove] = useState(null);
  const [conflictInfo, setConflictInfo] = useState(null);
  const [dragError, setDragError] = useState(null);
  const [rescheduleJob, setRescheduleJob] = useState(null);
  const [rescheduleError, setRescheduleError] = useState(null);
  const [cancelJobTarget, setCancelJobTarget] = useState(null);
  const [draftToSchedule, setDraftToSchedule] = useState(null);
  const [draftScheduleError, setDraftScheduleError] = useState(null);

  const orgTimezone = org?.timezone || "UTC";
  const permSet = useMemo(() => new Set(myPerms?.permissions || []), [myPerms]);
  const isOwner = Boolean(myPerms?.is_owner || myPerms?.role === "OWNER");
  const canCreate = isOwner || permSet.has("posts.create");
  const canSchedule = isOwner || permSet.has("posts.schedule");

  const { connectionState } = useCalendarWebSocket(organizationId);

  const queryParams = useMemo(
    () => ({
      start: visibleRange.start,
      end: visibleRange.end,
      platforms: filters.platforms,
      socialAccountIds: filters.socialAccountIds,
      statuses: filters.statuses,
      authorIds: filters.authorIds,
      recurringOnly: filters.recurringOnly,
      search: filters.search,
    }),
    [visibleRange, filters]
  );

  const { data: eventsData, isLoading, isError, refetch } = useCalendarEvents(
    organizationId,
    queryParams,
    { pollInterval: connectionState === "connected" ? false : 15000 }
  );
  const { data: summaryData } = useCalendarSummary(organizationId, queryParams);
  const { data: draftsData, isLoading: draftsLoading } = useUnscheduledDrafts(organizationId);

  const { schedulePost, rescheduleJob: rescheduleMutation, cancelJob } =
    usePublishingMutations(organizationId);
  const { checkConflicts, duplicateAsDraft, acknowledgeConflict, invalidateAll } =
    useCalendarMutations(organizationId);

  const events = useMemo(() => eventsData?.events || [], [eventsData]);
  const authors = useMemo(() => {
    const map = new Map();
    for (const ev of events) {
      if (ev.author_id && ev.author_name && !map.has(ev.author_id)) {
        map.set(ev.author_id, { id: ev.author_id, name: ev.author_name });
      }
    }
    return Array.from(map.values());
  }, [events]);

  const fcEvents = useMemo(
    () =>
      events.map((ev) => ({
        id: ev.event_id,
        title: ev.title,
        start: ev.scheduled_for,
        editable: Boolean(ev.can_reschedule && !ev.is_preview),
        extendedProps: { raw: ev },
      })),
    [events]
  );

  const activeFilterCount =
    filters.platforms.length +
    filters.socialAccountIds.length +
    filters.statuses.length +
    filters.authorIds.length +
    (filters.recurringOnly ? 1 : 0) +
    (filters.search ? 1 : 0);

  const handleViewChange = (nextView) => {
    setViewMode(nextView);
    const api = calendarRef.current?.getApi();
    if (api) {
      api.changeView(nextView);
    }
  };

  const handleNav = (action) => {
    const api = calendarRef.current?.getApi();
    if (!api) return;
    if (action === "prev") api.prev();
    else if (action === "next") api.next();
    else if (action === "today") api.today();
  };

  const handleDateClick = (info) => {
    if (!canCreate) return;
    const parts = getLocalDateAndTimeParts(info.date, orgTimezone);
    setQuickCreateState({
      date: info.dateStr?.slice(0, 10) || parts.date,
      time: info.allDay ? "09:00" : parts.time,
    });
  };

  const handleEventDrop = async (dropInfo) => {
    const raw = dropInfo.event.extendedProps?.raw;
    if (!raw || !raw.can_reschedule || !raw.job_id) {
      dropInfo.revert();
      return;
    }

    const newDateObj = dropInfo.event.start;
    const { date: newDate, time: newTime } = getLocalDateAndTimeParts(newDateObj, orgTimezone);

    setDragError(null);
    setConflictInfo(null);
    setPendingDragMove({
      event: raw,
      newDate,
      newTime,
      newUtc: newDateObj.toISOString(),
      revert: dropInfo.revert,
    });

    try {
      const accountIds = (raw.targets || []).map((t) => t.social_account_id);
      if (accountIds.length > 0) {
        const res = await checkConflicts.mutateAsync({
          social_account_ids: accountIds,
          scheduled_date: newDate,
          scheduled_time: newTime,
          exclude_job_id: raw.job_id,
        });
        setConflictInfo(res);
      }
    } catch (err) {
      setDragError(getApiErrorMessage(err, "Unable to validate new schedule time."));
    }
  };

  const handleConfirmDragReschedule = async () => {
    if (!pendingDragMove) return;
    setDragError(null);
    try {
      if (conflictInfo?.has_conflicts) {
        await acknowledgeConflict.mutateAsync({
          job_id: pendingDragMove.event.job_id,
          requested_utc: conflictInfo.requested_utc,
          overlapping_count: conflictInfo.overlapping_count,
        });
      }
      await rescheduleMutation.mutateAsync({
        jobId: pendingDragMove.event.job_id,
        payload: {
          scheduled_date: pendingDragMove.newDate,
          scheduled_time: pendingDragMove.newTime,
        },
      });
      invalidateAll();
      setPendingDragMove(null);
      setConflictInfo(null);
      toast.success("Publication rescheduled.");
    } catch (err) {
      setDragError(getApiErrorMessage(err, "Failed to reschedule publication."));
    }
  };

  const handleCancelDragReschedule = () => {
    pendingDragMove?.revert?.();
    setPendingDragMove(null);
    setConflictInfo(null);
    setDragError(null);
  };

  const handleDuplicate = async (jobId) => {
    try {
      const created = await duplicateAsDraft.mutateAsync(jobId);
      toast.success("Post duplicated as draft.");
      setSelectedEvent(null);
      navigate(`/workspace/${organizationId}/posts/new?post_id=${created.id}`);
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Unable to duplicate post."));
    }
  };

  const handleCancelScheduleConfirm = async () => {
    if (!cancelJobTarget?.job_id) return;
    try {
      await cancelJob.mutateAsync(cancelJobTarget.job_id);
      invalidateAll();
      setCancelJobTarget(null);
      setSelectedEvent(null);
      toast.success("Scheduled publication cancelled.");
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Unable to cancel schedule."));
    }
  };

  const handleButtonRescheduleConfirm = async (payload) => {
    if (!rescheduleJob?.job_id) return;
    setRescheduleError(null);
    try {
      await rescheduleMutation.mutateAsync({
        jobId: rescheduleJob.job_id,
        payload,
      });
      invalidateAll();
      setRescheduleJob(null);
      setSelectedEvent(null);
      toast.success("Publication rescheduled.");
    } catch (err) {
      setRescheduleError(getApiErrorMessage(err, "Unable to reschedule publication."));
    }
  };

  const handleScheduleDraftConfirm = async ({ scheduled_date, scheduled_time }) => {
    if (!draftToSchedule) return;
    setDraftScheduleError(null);
    try {
      await schedulePost.mutateAsync({
        post_id: draftToSchedule.post_id,
        scheduled_date,
        scheduled_time,
        social_account_ids: draftToSchedule.target_account_ids,
        idempotency_key: `cal-draft-${draftToSchedule.post_id}-${Date.now()}`,
      });
      invalidateAll();
      setDraftToSchedule(null);
      toast.success("Draft scheduled on calendar.");
    } catch (err) {
      setDraftScheduleError(getApiErrorMessage(err, "Unable to schedule draft."));
    }
  };

  return (
    <WorkspaceShell organizationId={organizationId}>
      <div className="mx-auto max-w-[1440px] space-y-5">
        {/* Header */}
        <header className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="font-heading text-2xl font-bold tracking-tight text-[#302E28] dark:text-slate-100">
              Content Calendar
            </h1>
            <TimezonePill timezone={orgTimezone} />
            <span
              className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ${
                connectionState === "connected"
                  ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300"
                  : "bg-amber-50 text-amber-700 dark:bg-amber-950/50 dark:text-amber-300"
              }`}
            >
              <span
                className={`h-1.5 w-1.5 rounded-full ${
                  connectionState === "connected" ? "bg-emerald-500" : "bg-amber-500"
                }`}
              />
              {connectionState === "connected" ? "Live Sync" : "Polling Sync"}
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={toggleDraftsPanel}
              className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-2 text-xs font-medium transition-colors ${
                draftsPanelOpen
                  ? "border-brand bg-[#F1F5FF] text-brand dark:bg-[#3A3730] dark:text-[#D0AC80]"
                  : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50 dark:border-border dark:bg-sidebar dark:text-slate-200"
              }`}
            >
              <FileText className="h-3.5 w-3.5" />
              Drafts ({draftsData?.total ?? 0})
            </button>
            <button
              type="button"
              onClick={toggleFilterPanel}
              className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-2 text-xs font-medium transition-colors ${
                filterPanelOpen || activeFilterCount > 0
                  ? "border-brand bg-[#F1F5FF] text-brand dark:bg-[#3A3730] dark:text-[#D0AC80]"
                  : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50 dark:border-border dark:bg-sidebar dark:text-slate-200"
              }`}
            >
              <SlidersHorizontal className="h-3.5 w-3.5" />
              Filters{activeFilterCount > 0 ? ` (${activeFilterCount})` : ""}
            </button>
            {canCreate && (
              <button
                type="button"
                onClick={() => navigate(`/workspace/${organizationId}/posts/new`)}
                className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-3.5 py-2 text-xs font-medium text-primary-foreground hover:bg-primary-hover"
              >
                <Plus className="h-4 w-4" />
                Create Post
              </button>
            )}
          </div>
        </header>

        {/* Desktop Summary Strip */}
        <section className="hidden grid-cols-2 gap-3 sm:grid-cols-3 md:grid lg:grid-cols-6">
          {[
            { label: "Total in Range", val: summaryData?.total ?? 0, icon: Layers, tone: "text-foreground", bg: "bg-slate-100 dark:bg-[#292722]" },
            { label: "Scheduled", val: summaryData?.scheduled ?? 0, icon: CalendarClock, tone: "text-brand dark:text-[#D0AC80]", bg: "bg-[#EFE9DC] dark:bg-[#3A3730]" },
            { label: "Published", val: summaryData?.published ?? 0, icon: CheckCircle2, tone: "text-emerald-700 dark:text-emerald-400", bg: "bg-emerald-50 dark:bg-emerald-950/50" },
            { label: "Pending Approval", val: summaryData?.pending_approval ?? 0, icon: Clock, tone: "text-amber-700 dark:text-amber-300", bg: "bg-amber-50 dark:bg-amber-950/50" },
            { label: "Failed", val: summaryData?.failed ?? 0, icon: AlertTriangle, tone: "text-red-700 dark:text-red-400", bg: "bg-red-50 dark:bg-red-950/50" },
            { label: "Recurring", val: summaryData?.recurring ?? 0, icon: Repeat, tone: "text-indigo-700 dark:text-indigo-300", bg: "bg-indigo-50 dark:bg-indigo-950/50" },
          ].map((s) => {
            const Icon = s.icon;
            return (
              <div
                key={s.label}
                className="flex items-center justify-between rounded-xl border border-slate-200 bg-white px-4 py-3 transition-shadow hover:shadow-sm dark:border-border dark:bg-sidebar"
              >
                <div>
                  <p className="text-xs font-medium text-muted-foreground">{s.label}</p>
                  <p className={`mt-1 text-2xl font-bold tabular-nums ${s.tone}`}>{s.val}</p>
                </div>
                <div className={`flex h-9 w-9 items-center justify-center rounded-lg ${s.bg} ${s.tone}`}>
                  <Icon className="h-4 w-4" />
                </div>
              </div>
            );
          })}
        </section>

        {/* Platform Color Legend */}
        <div className="hidden flex-wrap items-center justify-between gap-3 px-1 text-xs text-slate-500 md:flex dark:text-slate-400">
          <div className="flex flex-wrap items-center gap-4">
            {Object.entries(PLATFORM_LABELS).map(([key, label]) => (
              <span key={key} className="inline-flex items-center gap-1.5 font-medium">
                <PlatformDot platform={key} className="h-2.5 w-2.5" />
                <span>{label}</span>
              </span>
            ))}
          </div>
          <span className="text-[11px] text-slate-400">
            Click any date to quick-schedule · Drag scheduled cards to reschedule
          </span>
        </div>

        {/* Toolbar: Navigation + View Switcher + Debounced Search */}
        <div className="hidden flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-3 md:flex dark:border-border dark:bg-sidebar">
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => handleNav("today")}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:text-slate-200"
            >
              Today
            </button>
            <div className="flex items-center rounded-lg border border-slate-200 dark:border-border">
              <button
                type="button"
                aria-label="Previous period"
                onClick={() => handleNav("prev")}
                className="p-1.5 text-slate-600 hover:bg-slate-50 dark:text-slate-300 dark:hover:bg-slate-800"
              >
                <ChevronLeft className="h-4 w-4" />
              </button>
              <button
                type="button"
                aria-label="Next period"
                onClick={() => handleNav("next")}
                className="p-1.5 text-slate-600 hover:bg-slate-50 dark:text-slate-300 dark:hover:bg-slate-800"
              >
                <ChevronRight className="h-4 w-4" />
              </button>
            </div>
            <h2 className="ml-1 text-base font-semibold text-[#302E28] dark:text-slate-100">
              {titleText || "Content Schedule"}
            </h2>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <div className="relative">
              <Search className="absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-400" />
              <input
                type="text"
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                placeholder="Search captions..."
                className="w-52 rounded-lg border border-slate-300 bg-white py-1.5 pl-8 pr-3 text-xs dark:border-border dark:bg-card dark:text-slate-100"
              />
            </div>

            <div role="tablist" aria-label="Calendar view mode" className="flex rounded-lg border border-slate-200 p-0.5 dark:border-border">
              {VIEW_OPTIONS.map((v) => (
                <button
                  key={v.id}
                  type="button"
                  role="tab"
                  aria-selected={viewMode === v.id}
                  onClick={() => handleViewChange(v.id)}
                  className={`rounded-md px-3 py-1 text-xs font-medium transition-colors ${
                    viewMode === v.id
                      ? "bg-primary text-primary-foreground text-white"
                      : "text-slate-600 hover:text-slate-900 dark:text-slate-300"
                  }`}
                >
                  {v.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Collapsible Filter & Unscheduled Drafts Panels */}
        <CalendarFilterPanel
          open={filterPanelOpen}
          filters={filters}
          onChange={setFilters}
          onClearAll={() => {
            clearFilters();
            setSearchInput("");
          }}
          accounts={accounts}
          authors={authors}
        />

        <UnscheduledDraftsPanel
          open={draftsPanelOpen}
          organizationId={organizationId}
          drafts={draftsData?.items || []}
          total={draftsData?.total ?? 0}
          isLoading={draftsLoading}
          canSchedule={canSchedule}
          onScheduleDraft={(d) => setDraftToSchedule(d)}
        />

        {/* Error / Loading */}
        {isError && (
          <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-center text-xs text-red-700 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300">
            Unable to load calendar events.{" "}
            <button type="button" onClick={() => refetch()} className="font-semibold underline">
              Retry
            </button>
          </div>
        )}

        {/* Mobile Agenda View */}
        <MobileCalendarView
          events={events}
          summary={summaryData || {}}
          organizationTimezone={orgTimezone}
          onSelectEvent={setSelectedEvent}
          onOpenFilters={() => setFilterPanelOpen(!filterPanelOpen)}
          activeFilterCount={activeFilterCount}
        />

        {/* Desktop / Tablet FullCalendar */}
        <div className="hidden rounded-xl border border-slate-200 bg-white p-4 md:block dark:border-border dark:bg-sidebar">
          {isLoading && events.length === 0 ? (
            <div className="flex h-[520px] items-center justify-center text-sm text-slate-400">
              <CalendarDays className="mr-2 h-5 w-5 animate-pulse" />
              Loading calendar schedule...
            </div>
          ) : (
            <FullCalendar
              ref={calendarRef}
              plugins={[classicTheme, dayGridPlugin, timeGridPlugin, listPlugin, interactionPlugin]}
              initialView={viewMode}
              headerToolbar={false}
              height="auto"
              dayMaxEvents={3}
              nowIndicator={true}
              editable={true}
              selectable={true}
              timeZone="local"
              events={fcEvents}
              datesSet={(arg) => {
                setTitleText(arg.view.title);
                const nextStart = arg.start.toISOString();
                const nextEnd = arg.end.toISOString();
                setVisibleRange((prev) =>
                  prev.start === nextStart && prev.end === nextEnd
                    ? prev
                    : { start: nextStart, end: nextEnd }
                );
              }}
              dateClick={handleDateClick}
              eventClick={(info) => {
                const raw = info.event.extendedProps?.raw;
                if (raw) setSelectedEvent(raw);
              }}
              eventDrop={handleEventDrop}
              eventContent={(arg) => {
                const raw = arg.event.extendedProps?.raw;
                if (!raw) return arg.event.title;
                const accent = PLATFORM_COLORS[raw.platforms?.[0]] || "#705B44";
                if (arg.view.type === "listWeek") {
                  return (
                    <div className="flex flex-wrap items-center justify-between gap-2 py-1">
                      <div className="flex items-center gap-2 min-w-0">
                        <span
                          className="h-3 w-1 rounded-full"
                          style={{ backgroundColor: accent }}
                        />
                        <span className="font-mono text-xs text-slate-500">{raw.local_time}</span>
                        <span className="truncate text-xs font-semibold text-foreground">
                          {raw.title}
                        </span>
                        {raw.is_recurring && <Repeat className="h-3 w-3 text-brand" />}
                      </div>
                      <div className="flex items-center gap-2">
                        <span className="text-[11px] text-slate-500">
                          {raw.target_count} acct{raw.target_count === 1 ? "" : "s"}
                        </span>
                        <PublishingStatusBadge status={raw.status} />
                      </div>
                    </div>
                  );
                }
                return (
                  <div
                    className="group w-full cursor-pointer overflow-hidden rounded-md border border-slate-200/90 bg-white px-2 py-1.5 text-[11px] shadow-2xs transition-all hover:border-[#705B44] dark:hover:border-[#D0AC80]/60 hover:shadow-sm dark:border-border dark:bg-card"
                    style={{ borderLeftWidth: "3px", borderLeftColor: accent }}
                  >
                    <div className="flex items-center justify-between gap-1">
                      <span className="font-mono text-[10px] font-semibold text-slate-500 tabular-nums dark:text-slate-400">
                        {raw.local_time}
                      </span>
                      <div className="flex items-center gap-1">
                        {raw.is_recurring && <Repeat className="h-2.5 w-2.5 text-brand" />}
                        {raw.target_count > 1 && (
                          <span className="rounded bg-slate-100 px-1 text-[9px] font-semibold text-slate-600 dark:bg-[#3A3730] dark:text-slate-300">
                            {raw.target_count}
                          </span>
                        )}
                        {(raw.platforms || []).slice(0, 3).map((p) => (
                          <PlatformDot key={p} platform={p} className="h-2 w-2" />
                        ))}
                      </div>
                    </div>
                    <p className="mt-0.5 truncate font-semibold text-slate-800 group-hover:text-brand dark:text-slate-100 dark:group-hover:text-[#D0AC80]">
                      {raw.title}
                    </p>
                  </div>
                );
              }}
            />
          )}
        </div>
      </div>

      {/* Drawers & Dialogs */}
      <PostDetailsDrawer
        event={selectedEvent}
        organizationId={organizationId}
        onClose={() => setSelectedEvent(null)}
        onReschedule={(ev) => setRescheduleJob(ev)}
        onCancelSchedule={(ev) => setCancelJobTarget(ev)}
        onDuplicateAsDraft={handleDuplicate}
        canCreate={canCreate}
        isDuplicating={duplicateAsDraft.isPending}
      />

      <DragRescheduleConfirmDialog
        open={Boolean(pendingDragMove)}
        pendingMove={pendingDragMove}
        conflictInfo={conflictInfo}
        isCheckingConflicts={checkConflicts.isPending}
        isSubmitting={rescheduleMutation.isPending}
        serverError={dragError}
        onChooseAnotherTime={handleCancelDragReschedule}
        onCancel={handleCancelDragReschedule}
        onConfirm={handleConfirmDragReschedule}
      />

      <QuickCreatePopover
        open={Boolean(quickCreateState)}
        initialDate={quickCreateState?.date}
        initialTime={quickCreateState?.time}
        organizationTimezone={orgTimezone}
        onClose={() => setQuickCreateState(null)}
        onProceed={({ date, time }) => {
          setQuickCreateState(null);
          navigate(
            `/workspace/${organizationId}/posts/new?scheduled_date=${encodeURIComponent(
              date
            )}&scheduled_time=${encodeURIComponent(time)}`
          );
        }}
      />

      <ReschedulePostDialog
        open={Boolean(rescheduleJob)}
        onClose={() => {
          setRescheduleJob(null);
          setRescheduleError(null);
        }}
        onConfirm={handleButtonRescheduleConfirm}
        isSubmitting={rescheduleMutation.isPending}
        job={
          rescheduleJob
            ? {
                id: rescheduleJob.job_id,
                scheduled_for: rescheduleJob.scheduled_for,
                organization_timezone: rescheduleJob.organization_timezone,
              }
            : null
        }
        serverError={rescheduleError}
      />

      <CancelScheduledPostDialog
        open={Boolean(cancelJobTarget)}
        onClose={() => setCancelJobTarget(null)}
        onConfirm={handleCancelScheduleConfirm}
        isSubmitting={cancelJob.isPending}
        job={
          cancelJobTarget
            ? {
                id: cancelJobTarget.job_id,
                post_title: cancelJobTarget.title,
              }
            : null
        }
      />

      <SchedulePostDialog
        open={Boolean(draftToSchedule)}
        onClose={() => {
          setDraftToSchedule(null);
          setDraftScheduleError(null);
        }}
        onConfirm={handleScheduleDraftConfirm}
        isSubmitting={schedulePost.isPending}
        organizationTimezone={orgTimezone}
        postContent={draftToSchedule?.caption_preview || ""}
        selectedAccounts={accounts.filter((a) =>
          (draftToSchedule?.target_account_ids || []).includes(a.id)
        )}
        approvalStatus={draftToSchedule?.approval_status || "NOT_REQUIRED"}
        serverError={draftScheduleError}
      />
    </WorkspaceShell>
  );
}
