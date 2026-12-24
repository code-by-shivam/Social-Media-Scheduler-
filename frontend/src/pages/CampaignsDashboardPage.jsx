import { useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  CalendarClock,
  CheckCircle2,
  LayoutGrid,
  List,
  Megaphone,
  PlayCircle,
  Plus,
  Search,
} from "lucide-react";
import WorkspaceShell from "@/components/workspace/WorkspaceShell";
import CampaignCard from "@/components/campaigns/CampaignCard";
import { OBJECTIVE_LABELS } from "@/components/campaigns/CampaignStatusBadge";
import { useCampaigns } from "@/hooks/useCampaigns";
import { useMyEffectivePermissions } from "@/hooks/usePermissions";
import { usePublishingWebSocket } from "@/hooks/usePublishing";

export default function CampaignsDashboardPage() {
  const { organizationId } = useParams();
  const [viewMode, setViewMode] = useState("grid");
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [objectiveFilter, setObjectiveFilter] = useState("");
  const [sortBy, setSortBy] = useState("created_at");
  const [page, setPage] = useState(1);

  usePublishingWebSocket(organizationId);
  const { data: myPerms } = useMyEffectivePermissions(organizationId);
  const permSet = useMemo(() => new Set(myPerms?.permissions || []), [myPerms]);
  const isOwner = Boolean(myPerms?.is_owner || myPerms?.role === "OWNER");
  const canCreate = isOwner || permSet.has("campaigns.create");

  const params = useMemo(() => {
    const p = { page, page_size: 12, sort_by: sortBy };
    if (search.trim()) p.search = search.trim();
    if (statusFilter) p.status = statusFilter;
    if (objectiveFilter) p.objective = objectiveFilter;
    return p;
  }, [page, sortBy, search, statusFilter, objectiveFilter]);

  const { data, isLoading, isError, refetch } = useCampaigns(organizationId, params);
  const campaigns = data?.items || [];
  const summary = data?.summary || { total: 0, active: 0, planned: 0, completed: 0 };

  const summaryCards = [
    { label: "Total Campaigns", val: summary.total, icon: Megaphone, tone: "text-[#302E28] dark:text-slate-100" },
    { label: "Active Campaigns", val: summary.active, icon: PlayCircle, tone: "text-[#006E2D] dark:text-[#62DF7D]" },
    { label: "Planned Campaigns", val: summary.planned, icon: CalendarClock, tone: "text-[#006398] dark:text-[#93CCFF]" },
    { label: "Completed Campaigns", val: summary.completed, icon: CheckCircle2, tone: "text-brand dark:text-[#D0AC80]" },
  ];

  return (
    <WorkspaceShell organizationId={organizationId}>
      <div className="mx-auto max-w-[1440px] space-y-6">
        <header className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="font-heading text-2xl font-bold tracking-tight text-[#302E28] dark:text-slate-100">
              Campaigns
            </h1>
            <p className="text-sm text-muted-foreground">
              Orchestrate multi-channel organic social campaigns, teams, and publishing schedules.
            </p>
          </div>
          {canCreate && (
            <Link
              to={`/workspace/${organizationId}/campaigns/new`}
              className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary-hover"
            >
              <Plus className="h-4 w-4" />
              Create Campaign
            </Link>
          )}
        </header>

        {/* Summary Cards */}
        <section className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          {summaryCards.map((c) => {
            const Icon = c.icon;
            return (
              <div
                key={c.label}
                className="flex items-center justify-between rounded-xl border border-border bg-card p-4 text-card-foreground"
              >
                <div>
                  <p className="text-xs font-medium text-muted-foreground">{c.label}</p>
                  <p className={`mt-1.5 text-2xl font-bold tabular-nums ${c.tone}`}>{c.val}</p>
                </div>
                <Icon className={`h-5 w-5 ${c.tone}`} />
              </div>
            );
          })}
        </section>

        {/* Filters & View Switcher */}
        <div className="flex flex-wrap items-center gap-3 rounded-xl border border-border bg-card p-4 text-card-foreground">
          <div className="relative min-w-[200px] flex-1">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
            <input
              type="text"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder="Search campaigns..."
              className="w-full rounded-lg border border-input bg-input-bg py-2 pl-9 pr-3 text-sm text-foreground placeholder:text-muted-foreground"
            />
          </div>

          <select
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-input bg-input-bg px-3 py-2 text-sm text-foreground"
          >
            <option value="">All Statuses</option>
            <option value="DRAFT">Draft</option>
            <option value="PLANNED">Planned</option>
            <option value="ACTIVE">Active</option>
            <option value="PAUSED">Paused</option>
            <option value="COMPLETED">Completed</option>
            <option value="ARCHIVED">Archived</option>
          </select>

          <select
            value={objectiveFilter}
            onChange={(e) => {
              setObjectiveFilter(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-input bg-input-bg px-3 py-2 text-sm text-foreground"
          >
            <option value="">All Objectives</option>
            {Object.entries(OBJECTIVE_LABELS).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>

          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            className="rounded-lg border border-input bg-input-bg px-3 py-2 text-sm text-foreground"
          >
            <option value="created_at">Newest First</option>
            <option value="start_date">Start Date</option>
            <option value="name">Name (A–Z)</option>
            <option value="updated_at">Recently Updated</option>
          </select>

          <div className="flex rounded-lg border border-border p-0.5">
            <button
              type="button"
              aria-label="Grid view"
              onClick={() => setViewMode("grid")}
              className={`rounded-md p-1.5 ${
                viewMode === "grid"
                  ? "bg-primary text-primary-foreground"
                  : "text-muted-foreground hover:text-foreground"
              }`}
            >
              <LayoutGrid className="h-4 w-4" />
            </button>
            <button
              type="button"
              aria-label="List view"
              onClick={() => setViewMode("list")}
              className={`rounded-md p-1.5 ${
                viewMode === "list"
                  ? "bg-primary text-primary-foreground"
                  : "text-muted-foreground hover:text-foreground"
              }`}
            >
              <List className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* Campaigns List / Grid */}
        {isLoading ? (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                className="h-56 animate-pulse rounded-xl border border-border bg-card"
              />
            ))}
          </div>
        ) : isError ? (
          <div className="rounded-xl border border-destructive/30 bg-destructive-bg p-6 text-center">
            <p className="text-sm font-medium text-destructive-foreground">
              Unable to load campaigns.
            </p>
            <button
              type="button"
              onClick={() => refetch()}
              className="mt-3 rounded-lg bg-primary px-4 py-2 text-xs font-medium text-primary-foreground"
            >
              Retry
            </button>
          </div>
        ) : campaigns.length === 0 ? (
          <div className="rounded-xl border border-dashed border-border bg-card p-12 text-center text-card-foreground">
            <Megaphone className="mx-auto h-10 w-10 text-muted-foreground" />
            <h2 className="mt-3 text-base font-semibold text-foreground">
              No campaigns found
            </h2>
            <p className="mt-1 text-sm text-muted-foreground">
              {canCreate
                ? "Create your first organic social campaign to organize posts, teams, and schedules."
                : "You have not been assigned to any campaigns yet."}
            </p>
          </div>
        ) : viewMode === "grid" ? (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
            {campaigns.map((c) => (
              <CampaignCard key={c.id} campaign={c} organizationId={organizationId} viewMode="grid" />
            ))}
          </div>
        ) : (
          <div className="space-y-3">
            {campaigns.map((c) => (
              <CampaignCard key={c.id} campaign={c} organizationId={organizationId} viewMode="list" />
            ))}
          </div>
        )}

        {data && data.total > data.page_size && (
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>
              Page {page} · {data.total} campaigns
            </span>
            <div className="flex gap-2">
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
                className="rounded-lg border border-slate-200 px-3 py-1.5 disabled:opacity-50 dark:border-border"
              >
                Previous
              </button>
              <button
                type="button"
                disabled={page * data.page_size >= data.total}
                onClick={() => setPage((p) => p + 1)}
                className="rounded-lg border border-slate-200 px-3 py-1.5 disabled:opacity-50 dark:border-border"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </div>
    </WorkspaceShell>
  );
}
