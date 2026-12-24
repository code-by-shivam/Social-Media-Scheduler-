import { useMemo, useState } from "react";
import { useParams } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Calendar,
  CheckCircle2,
  Clock,
  FileDown,
  Filter,
  GitCompare,
  Layers,
  RefreshCw,
  ShieldAlert,
  TrendingDown,
  TrendingUp,
} from "lucide-react";
import {
  AudienceGrowthChart,
  ComparisonBarChart,
  EngagementTrendsChart,
  PlatformPerformanceChart,
} from "@/components/analytics/AnalyticsCharts";
import GenerateReportDialog from "@/components/analytics/GenerateReportDialog";
import PostAnalyticsDetailsDrawer from "@/components/analytics/PostAnalyticsDetailsDrawer";
import AppLayout from "@/components/layout/AppLayout";
import {
  useAccountAnalyticsDetail,
  useAccountAnalyticsList,
  useAnalyticsCapabilities,
  useAnalyticsOverview,
  useAnalyticsSyncStatus,
  useCampaignAnalytics,
  useHistoricalCoverage,
  useManualAnalyticsRefresh,
  usePerformanceComparison,
  usePlatformAnalytics,
  usePostAnalyticsList,
  usePublishingPerformance,
} from "@/hooks/useAnalytics";
import { useMyEffectivePermissions } from "@/hooks/usePermissions";
import { useAuthStore } from "@/stores/authStore";

const TABS = [
  { id: "overview", label: "Overview", permission: "analytics.organization.read" },
  { id: "platforms", label: "Platforms", permission: "analytics.platform.read" },
  { id: "accounts", label: "Accounts", permission: "analytics.account.read" },
  { id: "posts", label: "Posts", permission: "analytics.post.read" },
  { id: "campaigns", label: "Campaigns", permission: "analytics.campaign.read" },
  { id: "publishing", label: "Publishing", permission: "analytics.publishing.read" },
  { id: "compare", label: "Compare", permission: "analytics.compare" },
  { id: "sync", label: "Sync & Coverage", permission: "analytics.read" },
];

const PLATFORMS = ["LINKEDIN", "INSTAGRAM", "FACEBOOK", "TWITTER", "PINTEREST"];

function isoDaysAgo(days) {
  const d = new Date();
  d.setDate(d.getDate() - days);
  return d.toISOString().slice(0, 10);
}

function fmtMetric(val, suffix = "") {
  if (val === null || val === undefined) return "N/A";
  return `${Number(val).toLocaleString()}${suffix}`;
}

function SyncBadge({ status }) {
  const styles = {
    UP_TO_DATE: "bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300",
    QUEUED: "bg-secondary text-secondary-foreground",
    SYNCHRONIZING: "bg-info-bg text-info-foreground",
    PARTIALLY_SYNCHRONIZED: "bg-warning-bg text-warning-foreground",
    RATE_LIMITED: "bg-warning-bg text-warning-foreground",
    CONNECTION_REQUIRED: "bg-destructive-bg text-destructive-foreground",
    FAILED: "bg-destructive-bg text-destructive-foreground",
  };
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${styles[status] || styles.QUEUED}`}>
      {status}
    </span>
  );
}

function KpiCard({ title, metric, suffix = "" }) {
  const val = metric?.value;
  const change = metric?.change_percent;
  const isPositive = change !== null && change !== undefined && change >= 0;

  return (
    <div className="rounded-xl border border-border bg-card p-4 text-card-foreground shadow-xs">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-muted-foreground">{title}</span>
        {change !== null && change !== undefined && (
          <span
            className={`inline-flex items-center gap-0.5 text-xs font-medium ${
              isPositive ? "text-emerald-600 dark:text-emerald-400" : "text-rose-600 dark:text-rose-400"
            }`}
          >
            {isPositive ? <TrendingUp className="h-3 w-3" /> : <TrendingDown className="h-3 w-3" />}
            {change > 0 ? `+${change}%` : `${change}%`}
          </span>
        )}
      </div>
      <div className="mt-2 text-2xl font-bold tracking-tight text-card-foreground">
        {fmtMetric(val, suffix)}
      </div>
      {metric?.reason && val === null && (
        <p className="mt-1 text-[11px] text-muted-foreground" title={metric.reason}>
          {metric.reason}
        </p>
      )}
    </div>
  );
}

export default function AnalyticsPage() {
  const { organizationId } = useParams();
  const currentOrg = useAuthStore((s) => s.currentOrganization);
  const storePermissions = useAuthStore((s) => s.myPermissions);
  const { data: fetchedPermissions } = useMyEffectivePermissions(organizationId);
  const myPermissions = fetchedPermissions || storePermissions;
  const permSet = useMemo(() => new Set(myPermissions?.permissions || []), [myPermissions]);
  const isOwner = Boolean(myPermissions?.is_owner || myPermissions?.role === "OWNER");
  const can = (k) => isOwner || permSet.has(k);

  const visibleTabs = useMemo(
    () => TABS.filter((t) => isOwner || permSet.has(t.permission)),
    [isOwner, permSet]
  );

  const [activeTab, setActiveTab] = useState("overview");
  const [preset, setPreset] = useState("30d");
  const [dateFrom, setDateFrom] = useState(() => isoDaysAgo(29));
  const [dateTo, setDateTo] = useState(() => isoDaysAgo(0));
  const [selectedPlatform, setSelectedPlatform] = useState("");
  const [search, setSearch] = useState("");
  const [postsPage, setPostsPage] = useState(1);
  const [selectedPostId, setSelectedPostId] = useState(null);
  const [selectedAccountId, setSelectedAccountId] = useState(null);
  const [selectedCampaignId, setSelectedCampaignId] = useState(null);
  const [reportDialogOpen, setReportDialogOpen] = useState(false);

  // Comparison state
  const [compMode, setCompMode] = useState("period");
  const [compA, setCompA] = useState("LINKEDIN");
  const [compB, setCompB] = useState("INSTAGRAM");

  const applyPreset = (key) => {
    setPreset(key);
    const now = new Date();
    if (key === "7d") {
      setDateFrom(isoDaysAgo(6));
      setDateTo(isoDaysAgo(0));
    } else if (key === "30d") {
      setDateFrom(isoDaysAgo(29));
      setDateTo(isoDaysAgo(0));
    } else if (key === "90d") {
      setDateFrom(isoDaysAgo(89));
      setDateTo(isoDaysAgo(0));
    } else if (key === "this_month") {
      const first = new Date(now.getFullYear(), now.getMonth(), 1);
      setDateFrom(first.toISOString().slice(0, 10));
      setDateTo(isoDaysAgo(0));
    } else if (key === "prev_month") {
      const first = new Date(now.getFullYear(), now.getMonth() - 1, 1);
      const last = new Date(now.getFullYear(), now.getMonth(), 0);
      setDateFrom(first.toISOString().slice(0, 10));
      setDateTo(last.toISOString().slice(0, 10));
    }
  };

  const queryParams = useMemo(() => {
    const p = { date_from: dateFrom, date_to: dateTo };
    if (selectedPlatform) p.platforms = selectedPlatform;
    return p;
  }, [dateFrom, dateTo, selectedPlatform]);

  const effectiveTab = visibleTabs.some((t) => t.id === activeTab)
    ? activeTab
    : visibleTabs[0]?.id || "sync";

  const canReadAnalytics = can("analytics.read");
  const canOrgAnalytics = canReadAnalytics && can("analytics.organization.read");
  const canPlatformAnalytics = canReadAnalytics && can("analytics.platform.read");
  const canAccountAnalytics = canReadAnalytics && can("analytics.account.read");
  const canPostAnalytics = canReadAnalytics && can("analytics.post.read");
  const canCampaignAnalytics = canReadAnalytics && can("analytics.campaign.read");
  const canPublishingAnalytics = canReadAnalytics && can("analytics.publishing.read");

  const overview = useAnalyticsOverview(organizationId, queryParams, canOrgAnalytics);
  const platformsQuery = usePlatformAnalytics(
    organizationId,
    queryParams,
    effectiveTab === "platforms" && canPlatformAnalytics && !canOrgAnalytics
  );
  const accountsQuery = useAccountAnalyticsList(
    organizationId,
    queryParams,
    canAccountAnalytics && (effectiveTab === "accounts" || effectiveTab === "compare" || canOrgAnalytics)
  );
  const effectiveAccountId =
    selectedAccountId || accountsQuery.data?.[0]?.social_account_id || null;
  const accountDetail = useAccountAnalyticsDetail(
    organizationId,
    effectiveAccountId,
    { date_from: dateFrom, date_to: dateTo },
    effectiveTab === "accounts" && canAccountAnalytics && Boolean(effectiveAccountId)
  );
  const postsQuery = usePostAnalyticsList(
    organizationId,
    { ...queryParams, search: search || undefined, page: postsPage, page_size: 15 },
    effectiveTab === "posts" && canPostAnalytics
  );
  const campaignsQuery = useCampaignAnalytics(
    organizationId,
    { date_from: dateFrom, date_to: dateTo, campaign_id: selectedCampaignId || undefined },
    effectiveTab === "campaigns" && canCampaignAnalytics
  );
  const publishingQuery = usePublishingPerformance(
    organizationId,
    queryParams,
    effectiveTab === "publishing" && canPublishingAnalytics
  );
  const capabilitiesQuery = useAnalyticsCapabilities(
    organizationId,
    effectiveTab === "platforms" && canPlatformAnalytics
  );
  const syncStatusQuery = useAnalyticsSyncStatus(
    organizationId,
    canReadAnalytics && (effectiveTab === "sync" || effectiveTab === "overview")
  );
  const coverageQuery = useHistoricalCoverage(
    organizationId,
    90,
    effectiveTab === "sync" && canReadAnalytics
  );
  const refreshMutation = useManualAnalyticsRefresh(organizationId);
  const compareMutation = usePerformanceComparison(organizationId);

  if (!canReadAnalytics) {
    return (
      <AppLayout organizationId={organizationId}>
        <div className="mx-auto max-w-xl py-16 text-center">
          <ShieldAlert className="mx-auto h-10 w-10 text-amber-500" />
          <h1 className="font-heading mt-3 text-xl font-semibold text-foreground">
            Analytics Access Restricted
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            You do not have the <code>analytics.read</code> permission for this workspace.
          </p>
        </div>
      </AppLayout>
    );
  }

  return (
    <AppLayout organizationId={organizationId}>
      <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h1 className="font-heading text-2xl font-bold tracking-tight text-foreground">
            Analytics &amp; Performance
          </h1>
          <div className="mt-1 flex flex-wrap items-center gap-3 text-xs text-muted-foreground">
            <span className="inline-flex items-center gap-1">
              <Clock className="h-3.5 w-3.5" />
              Timezone: {overview.data?.timezone || currentOrg?.timezone || "UTC"}
            </span>
            {overview.data?.last_synced_at && (
              <span>
                Last synced: {new Date(overview.data.last_synced_at).toLocaleString()}
              </span>
            )}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {can("analytics.refresh") && (
            <button
              type="button"
              disabled={refreshMutation.isPending}
              onClick={() => refreshMutation.mutate({})}
              className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-card px-3 py-2 text-xs font-medium text-foreground hover:bg-muted disabled:opacity-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${refreshMutation.isPending ? "animate-spin" : ""}`} />
              Refresh Data
            </button>
          )}
          {can("reports.read") && can("reports.create") && (
            <button
              type="button"
              onClick={() => setReportDialogOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-3.5 py-2 text-xs font-medium text-primary-foreground hover:bg-primary-hover"
            >
              <FileDown className="h-3.5 w-3.5" />
              Export Report
            </button>
          )}
        </div>
      </div>

      {/* Filter Bar */}
      <div className="flex flex-col gap-3 rounded-xl border border-border bg-card text-card-foreground p-3.5  sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap items-center gap-1.5">
          {[
            { id: "7d", label: "7D" },
            { id: "30d", label: "30D" },
            { id: "90d", label: "90D" },
            { id: "this_month", label: "This Month" },
            { id: "prev_month", label: "Prev Month" },
          ].map((p) => (
            <button
              key={p.id}
              type="button"
              onClick={() => applyPreset(p.id)}
              className={`rounded-lg px-2.5 py-1.5 text-xs font-medium transition ${
                preset === p.id
                  ? "bg-primary text-primary-foreground"
                  : "bg-secondary text-secondary-foreground hover:bg-muted"
              }`}
            >
              {p.label}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex items-center gap-1.5 text-xs">
            <Calendar className="h-3.5 w-3.5 text-muted-foreground" />
            <input
              type="date"
              value={dateFrom}
              onChange={(e) => {
                setPreset("custom");
                setDateFrom(e.target.value);
              }}
              className="rounded-md border border-input bg-input-bg px-2 py-1 text-xs text-foreground"
            />
            <span className="text-muted-foreground">to</span>
            <input
              type="date"
              value={dateTo}
              onChange={(e) => {
                setPreset("custom");
                setDateTo(e.target.value);
              }}
              className="rounded-md border border-input bg-input-bg px-2 py-1 text-xs text-foreground"
            />
          </div>

          <div className="flex items-center gap-1.5">
            <Filter className="h-3.5 w-3.5 text-muted-foreground" />
            <select
              value={selectedPlatform}
              onChange={(e) => setSelectedPlatform(e.target.value)}
              className="rounded-md border border-input bg-input-bg px-2 py-1 text-xs text-foreground"
            >
              <option value="">All Platforms</option>
              {PLATFORMS.map((pl) => (
                <option key={pl} value={pl}>
                  {pl}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Stale Sync Warning */}
      {syncStatusQuery.data?.stale_warning && (
        <div className="flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-800 dark:border-amber-900/50 dark:bg-amber-950/30 dark:text-amber-300">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>{syncStatusQuery.data.stale_warning}</span>
        </div>
      )}

      {/* Navigation Tabs */}
      <div className="flex gap-1 overflow-x-auto border-b border-border">
        {visibleTabs.map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setActiveTab(tab.id)}
            className={`whitespace-nowrap border-b-2 px-4 py-2.5 text-xs font-semibold transition ${
              effectiveTab === tab.id
                ? "border-brand text-brand"
                : "border-transparent text-muted-foreground hover:text-foreground"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* OVERVIEW TAB */}
      {effectiveTab === "overview" && canOrgAnalytics && (
        <div className="space-y-6">
          {overview.isLoading ? (
            <div className="grid grid-cols-2 gap-4 lg:grid-cols-6">
              {[1, 2, 3, 4, 5, 6].map((i) => (
                <div key={i} className="h-24 animate-pulse rounded-xl bg-muted" />
              ))}
            </div>
          ) : overview.isError ? (
            <div className="rounded-xl border border-red-200 bg-red-50 p-6 text-sm text-red-700 dark:border-red-900/50 dark:bg-red-950/30 dark:text-red-300">
              Failed to load organization analytics overview.
            </div>
          ) : (
            <>
              <div className="grid grid-cols-2 gap-4 lg:grid-cols-6">
                <KpiCard title="Impressions" metric={overview.data?.kpis?.impressions} />
                <KpiCard title="Reach (Summed)" metric={overview.data?.kpis?.reach} />
                <KpiCard title="Engagements" metric={overview.data?.kpis?.engagements} />
                <KpiCard title="Engagement Rate" metric={overview.data?.kpis?.engagement_rate} suffix="%" />
                <KpiCard title="Follower Growth" metric={overview.data?.kpis?.follower_growth} />
                <KpiCard title="Published Posts" metric={overview.data?.kpis?.published_posts} />
              </div>

              <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
                <div className="rounded-xl border border-border bg-card text-card-foreground p-5 ">
                  <h2 className="mb-4 text-sm font-semibold text-foreground">
                    Engagement &amp; Visibility Trends
                  </h2>
                  <EngagementTrendsChart data={overview.data?.trends || []} />
                </div>
                <div className="rounded-xl border border-border bg-card text-card-foreground p-5 ">
                  <h2 className="mb-4 text-sm font-semibold text-foreground">
                    Platform Performance
                  </h2>
                  <PlatformPerformanceChart data={overview.data?.platform_breakdown || []} />
                </div>
              </div>

              <div className="rounded-xl border border-border bg-card text-card-foreground p-5 ">
                <h2 className="mb-3 text-sm font-semibold text-foreground">
                  Top-Performing Published Posts
                </h2>
                {overview.data?.top_posts?.length ? (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead className="border-b border-border text-muted-foreground">
                        <tr>
                          <th className="py-2 pr-4">Post</th>
                          <th className="py-2 pr-4">Platform</th>
                          <th className="py-2 pr-4">Account</th>
                          <th className="py-2 pr-4">Impressions</th>
                          <th className="py-2 pr-4">Engagements</th>
                          <th className="py-2">Eng. Rate</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-border">
                        {overview.data.top_posts.map((p) => (
                          <tr
                            key={`${p.post_id}-${p.social_account_id}`}
                            onClick={() => setSelectedPostId(p.post_id)}
                            className="cursor-pointer hover:bg-muted/50"
                          >
                            <td className="max-w-xs truncate py-2.5 pr-4 font-medium text-foreground">
                              {p.caption_preview || "Untitled Post"}
                            </td>
                            <td className="py-2.5 pr-4">{p.platform}</td>
                            <td className="py-2.5 pr-4">{p.account_name}</td>
                            <td className="py-2.5 pr-4">{fmtMetric(p.impressions)}</td>
                            <td className="py-2.5 pr-4">{fmtMetric(p.engagements)}</td>
                            <td className="py-2.5">
                              {p.engagement_rate !== null && p.engagement_rate !== undefined
                                ? `${p.engagement_rate}%`
                                : "N/A"}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <p className="text-xs text-muted-foreground">No published posts found in this date range.</p>
                )}
              </div>

              {overview.data?.coverage_notes?.length > 0 && (
                <div className="rounded-xl border border-border bg-muted/50 p-4 text-xs text-muted-foreground">
                  <div className="font-semibold text-foreground">
                    Data Coverage Notes
                  </div>
                  <ul className="mt-1 list-disc pl-4 space-y-0.5">
                    {overview.data.coverage_notes.map((n, i) => (
                      <li key={i}>{n}</li>
                    ))}
                  </ul>
                </div>
              )}
            </>
          )}
        </div>
      )}

      {/* PLATFORMS TAB */}
      {effectiveTab === "platforms" && canPlatformAnalytics && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
            {(overview.data?.platform_breakdown || platformsQuery.data || []).map((plat) => (
              <div
                key={plat.platform}
                className="rounded-xl border border-border bg-card text-card-foreground p-5 "
              >
                <div className="flex items-center justify-between">
                  <span className="text-sm font-bold text-foreground">
                    {plat.platform}
                  </span>
                  <span className="text-xs text-muted-foreground">
                    {plat.connected_accounts} account(s)
                  </span>
                </div>
                <div className="mt-4 grid grid-cols-2 gap-3 text-xs">
                  <div>
                    <div className="text-muted-foreground">Published Posts</div>
                    <div className="text-base font-semibold">{plat.published_posts}</div>
                  </div>
                  <div>
                    <div className="text-muted-foreground">Impressions</div>
                    <div className="text-base font-semibold">{fmtMetric(plat.impressions)}</div>
                  </div>
                  <div>
                    <div className="text-muted-foreground">Engagements</div>
                    <div className="text-base font-semibold">{fmtMetric(plat.engagements)}</div>
                  </div>
                  <div>
                    <div className="text-muted-foreground">Eng. Rate</div>
                    <div className="text-base font-semibold">
                      {plat.engagement_rate !== null && plat.engagement_rate !== undefined
                        ? `${plat.engagement_rate}%`
                        : "N/A"}
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>

          <div className="rounded-xl border border-border bg-card text-card-foreground p-5 ">
            <h2 className="mb-3 text-sm font-semibold text-foreground">
              Platform Metric Capability Matrix (Composio Integration)
            </h2>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-border text-muted-foreground">
                  <tr>
                    <th className="py-2 pr-4">Platform</th>
                    <th className="py-2 pr-4">Scope</th>
                    <th className="py-2 pr-4">Metric</th>
                    <th className="py-2 pr-4">Supported</th>
                    <th className="py-2 pr-4">Historical</th>
                    <th className="py-2">Provider Tool &amp; Limitations</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {(capabilitiesQuery.data || []).map((cap, idx) => (
                    <tr key={`${cap.platform}-${cap.scope}-${cap.metric_key}-${idx}`}>
                      <td className="py-2 pr-4 font-medium">{cap.platform}</td>
                      <td className="py-2 pr-4">{cap.scope}</td>
                      <td className="py-2 pr-4">{cap.display_name}</td>
                      <td className="py-2 pr-4">
                        {cap.is_supported ? (
                          <span className="text-emerald-600 font-medium">Supported</span>
                        ) : (
                          <span className="text-amber-600 font-medium">Unavailable</span>
                        )}
                      </td>
                      <td className="py-2 pr-4">
                        {cap.historical_supported ? `Up to ${cap.max_historical_days || 30}d` : "No"}
                      </td>
                      <td className="py-2 text-muted-foreground">
                        {cap.provider_tool_slug || "—"}
                        {cap.limitation_note ? ` • ${cap.limitation_note}` : ""}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* ACCOUNTS TAB */}
      {effectiveTab === "accounts" && canAccountAnalytics && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center gap-3">
            <label className="text-xs font-medium text-foreground">
              Select Account:
            </label>
            <select
              value={effectiveAccountId || ""}
              onChange={(e) => setSelectedAccountId(e.target.value)}
              className="rounded-lg border border-input bg-input-bg px-3 py-1.5 text-sm text-foreground"
            >
              {(accountsQuery.data || []).map((acct) => (
                <option key={acct.social_account_id} value={acct.social_account_id}>
                  {acct.account_name} ({acct.platform})
                </option>
              ))}
            </select>
          </div>

          {accountDetail.data ? (
            <div className="space-y-6">
              <div className="grid grid-cols-2 gap-4 lg:grid-cols-5">
                <div className="rounded-xl border border-border bg-card text-card-foreground p-4 ">
                  <div className="text-xs text-muted-foreground">Followers</div>
                  <div className="mt-1 text-xl font-bold">{fmtMetric(accountDetail.data.account.followers)}</div>
                </div>
                <div className="rounded-xl border border-border bg-card text-card-foreground p-4 ">
                  <div className="text-xs text-muted-foreground">Follower Growth</div>
                  <div className="mt-1 text-xl font-bold">{fmtMetric(accountDetail.data.account.follower_growth)}</div>
                </div>
                <div className="rounded-xl border border-border bg-card text-card-foreground p-4 ">
                  <div className="text-xs text-muted-foreground">Impressions</div>
                  <div className="mt-1 text-xl font-bold">{fmtMetric(accountDetail.data.account.impressions)}</div>
                </div>
                <div className="rounded-xl border border-border bg-card text-card-foreground p-4 ">
                  <div className="text-xs text-muted-foreground">Engagements</div>
                  <div className="mt-1 text-xl font-bold">{fmtMetric(accountDetail.data.account.engagements)}</div>
                </div>
                <div className="rounded-xl border border-border bg-card text-card-foreground p-4 ">
                  <div className="text-xs text-muted-foreground">Published Posts</div>
                  <div className="mt-1 text-xl font-bold">{accountDetail.data.account.published_posts}</div>
                </div>
              </div>
              <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
                <div className="rounded-xl border border-border bg-card text-card-foreground p-5 ">
                  <h3 className="mb-3 text-sm font-semibold">Engagement Trends</h3>
                  <EngagementTrendsChart data={accountDetail.data.trends || []} />
                </div>
                <div className="rounded-xl border border-border bg-card text-card-foreground p-5 ">
                  <h3 className="mb-3 text-sm font-semibold">Audience Growth</h3>
                  <AudienceGrowthChart data={accountDetail.data.trends || []} />
                </div>
              </div>
            </div>
          ) : (
            <div className="rounded-xl border border-dashed border-border p-8 text-center text-sm text-muted-foreground">
              No authorized social accounts available.
            </div>
          )}
        </div>
      )}

      {/* POSTS TAB */}
      {effectiveTab === "posts" && canPostAnalytics && (
        <div className="space-y-4 rounded-xl border border-border bg-card text-card-foreground p-5 ">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <h2 className="text-sm font-semibold">Post Performance Table</h2>
            <input
              type="search"
              placeholder="Search captions or accounts..."
              value={search}
              onChange={(e) => {
                setPostsPage(1);
                setSearch(e.target.value);
              }}
              className="rounded-lg border border-input bg-input-bg px-3 py-1.5 text-xs text-foreground"
            />
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-border text-muted-foreground">
                <tr>
                  <th className="py-2 pr-4">Post Preview</th>
                  <th className="py-2 pr-4">Platform</th>
                  <th className="py-2 pr-4">Account</th>
                  <th className="py-2 pr-4">Campaign</th>
                  <th className="py-2 pr-4">Impressions</th>
                  <th className="py-2 pr-4">Reach</th>
                  <th className="py-2 pr-4">Engagements</th>
                  <th className="py-2">Eng. Rate</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {(postsQuery.data?.items || []).map((row) => (
                  <tr
                    key={`${row.post_id}-${row.publishing_target_id}`}
                    onClick={() => setSelectedPostId(row.post_id)}
                    className="cursor-pointer hover:bg-muted/50"
                  >
                    <td className="max-w-xs truncate py-2.5 pr-4 font-medium">{row.caption_preview}</td>
                    <td className="py-2.5 pr-4">{row.platform}</td>
                    <td className="py-2.5 pr-4">{row.account_name}</td>
                    <td className="py-2.5 pr-4">{row.campaign_name || "—"}</td>
                    <td className="py-2.5 pr-4">{fmtMetric(row.impressions)}</td>
                    <td className="py-2.5 pr-4">{fmtMetric(row.reach)}</td>
                    <td className="py-2.5 pr-4">{fmtMetric(row.engagements)}</td>
                    <td className="py-2.5">
                      {row.engagement_rate !== null && row.engagement_rate !== undefined
                        ? `${row.engagement_rate}%`
                        : "N/A"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* CAMPAIGNS TAB */}
      {effectiveTab === "campaigns" && canCampaignAnalytics && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
            {(campaignsQuery.data?.campaigns || []).map((camp) => (
              <button
                key={camp.campaign_id}
                type="button"
                onClick={() => setSelectedCampaignId(camp.campaign_id)}
                className={`rounded-xl border p-4 text-left transition ${
                  campaignsQuery.data?.selected_campaign?.campaign_id === camp.campaign_id
                    ? "border-brand bg-accent/60"
                    : "border-border bg-card text-card-foreground "
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-sm">{camp.name}</span>
                  <span className="text-[11px] rounded bg-secondary px-2 py-0.5 text-secondary-foreground">
                    {camp.status}
                  </span>
                </div>
                <div className="mt-2 grid grid-cols-3 gap-2 text-xs text-muted-foreground">
                  <div>Posts: {camp.published_posts}/{camp.total_posts}</div>
                  <div>Impr: {fmtMetric(camp.impressions)}</div>
                  <div>Eng: {fmtMetric(camp.engagements)}</div>
                </div>
              </button>
            ))}
          </div>
          {campaignsQuery.data?.selected_campaign && (
            <div className="rounded-xl border border-border bg-card text-card-foreground p-5 ">
              <h3 className="mb-4 text-sm font-semibold">
                {campaignsQuery.data.selected_campaign.name} — Performance Trends
              </h3>
              <EngagementTrendsChart data={campaignsQuery.data.trends || []} />
            </div>
          )}
        </div>
      )}

      {/* PUBLISHING TAB */}
      {effectiveTab === "publishing" && canPublishingAnalytics && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <div className="rounded-xl border border-border bg-card text-card-foreground p-4 ">
              <div className="text-xs text-muted-foreground">Publishing Success Rate</div>
              <div className="mt-1 text-2xl font-bold">
                {publishingQuery.data?.success_rate !== null && publishingQuery.data?.success_rate !== undefined
                  ? `${publishingQuery.data.success_rate}%`
                  : "N/A"}
              </div>
            </div>
            <div className="rounded-xl border border-border bg-card text-card-foreground p-4 ">
              <div className="text-xs text-muted-foreground">Successful Targets</div>
              <div className="mt-1 text-2xl font-bold text-emerald-600">
                {publishingQuery.data?.successful_targets ?? 0}
              </div>
            </div>
            <div className="rounded-xl border border-border bg-card text-card-foreground p-4 ">
              <div className="text-xs text-muted-foreground">Failed Targets</div>
              <div className="mt-1 text-2xl font-bold text-rose-600">
                {publishingQuery.data?.failed_targets ?? 0}
              </div>
            </div>
            <div className="rounded-xl border border-border bg-card text-card-foreground p-4 ">
              <div className="text-xs text-muted-foreground">Total Retries</div>
              <div className="mt-1 text-2xl font-bold">{publishingQuery.data?.total_retries ?? 0}</div>
            </div>
          </div>

          <div className="rounded-xl border border-border bg-card text-card-foreground p-5 ">
            <h3 className="mb-3 text-sm font-semibold">Failure Reason Breakdown</h3>
            {publishingQuery.data?.failure_reasons?.length ? (
              <ul className="space-y-2 text-xs">
                {publishingQuery.data.failure_reasons.map((fr, idx) => (
                  <li key={idx} className="flex items-center justify-between rounded-lg bg-muted/60 px-3 py-2 ">
                    <span>{fr.reason}</span>
                    <span className="font-semibold">{fr.count}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-muted-foreground">No publishing failures recorded in this period.</p>
            )}
          </div>
        </div>
      )}

      {/* COMPARE TAB */}
      {effectiveTab === "compare" && can("analytics.compare") && (
        <div className="space-y-6 rounded-xl border border-border bg-card text-card-foreground p-5 ">
          <div className="flex flex-wrap items-end gap-3">
            <div>
              <label className="mb-1 block text-xs font-medium">Comparison Mode</label>
              <select
                value={compMode}
                onChange={(e) => setCompMode(e.target.value)}
                className="rounded-lg border border-input bg-input-bg px-3 py-1.5 text-xs text-foreground"
              >
                <option value="period">Current Period vs Previous Period</option>
                <option value="platform">Platform vs Platform</option>
                <option value="account">Account vs Account</option>
                <option value="campaign">Campaign vs Campaign</option>
              </select>
            </div>
            {compMode === "platform" && (
              <>
                <select
                  value={compA}
                  onChange={(e) => setCompA(e.target.value)}
                  className="rounded-lg border border-input bg-input-bg px-3 py-1.5 text-xs text-foreground"
                >
                  {PLATFORMS.map((p) => (
                    <option key={p} value={p}>{p}</option>
                  ))}
                </select>
                <select
                  value={compB}
                  onChange={(e) => setCompB(e.target.value)}
                  className="rounded-lg border border-input bg-input-bg px-3 py-1.5 text-xs text-foreground"
                >
                  {PLATFORMS.map((p) => (
                    <option key={p} value={p}>{p}</option>
                  ))}
                </select>
              </>
            )}
            <button
              type="button"
              disabled={!can("analytics.compare") || compareMutation.isPending}
              onClick={() =>
                compareMutation.mutate({
                  mode: compMode,
                  entity_a_id: compMode === "period" ? null : compA,
                  entity_b_id: compMode === "period" ? null : compB,
                  date_from: dateFrom,
                  date_to: dateTo,
                })
              }
              className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-1.5 text-xs font-medium text-primary-foreground hover:bg-primary-hover disabled:opacity-50"
            >
              <GitCompare className="h-3.5 w-3.5" />
              Run Comparison
            </button>
          </div>

          {compareMutation.data && (
            <div className="space-y-4">
              {compareMutation.data.insufficient_data_reason && (
                <p className="text-xs text-amber-600">{compareMutation.data.insufficient_data_reason}</p>
              )}
              <ComparisonBarChart
                entityA={compareMutation.data.entity_a}
                entityB={compareMutation.data.entity_b}
              />
            </div>
          )}
        </div>
      )}

      {/* SYNC & COVERAGE TAB */}
      {effectiveTab === "sync" && canReadAnalytics && (
        <div className="space-y-6">
          <div className="rounded-xl border border-border bg-card text-card-foreground p-5 ">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h2 className="text-sm font-semibold">Synchronization Status</h2>
                <p className="text-xs text-muted-foreground">
                  Automatic sync runs every 6 hours. Manual refresh cooldown: {Math.round((syncStatusQuery.data?.cooldown_seconds || 900) / 60)} min.
                </p>
              </div>
              {syncStatusQuery.data && <SyncBadge status={syncStatusQuery.data.overall_status} />}
            </div>
            <div className="space-y-2">
              {(syncStatusQuery.data?.accounts || []).map((acct) => (
                <div
                  key={acct.social_account_id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-border p-3 text-xs "
                >
                  <div>
                    <span className="font-semibold">{acct.account_name}</span>
                    <span className="ml-2 text-muted-foreground">({acct.platform})</span>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="text-muted-foreground">
                      {acct.last_synced_at ? new Date(acct.last_synced_at).toLocaleString() : "Never synced"}
                    </span>
                    <SyncBadge status={acct.sync_status} />
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-border bg-card text-card-foreground p-5 ">
            <h2 className="mb-3 text-sm font-semibold">Historical Data Coverage (Last 90 Days)</h2>
            <div className="space-y-2 text-xs">
              {(coverageQuery.data || []).map((cov) => (
                <div key={cov.social_account_id} className="rounded-lg bg-muted/60 p-3 ">
                  <div className="flex items-center justify-between font-medium">
                    <span>{cov.account_name} ({cov.platform})</span>
                    <span>{cov.covered_days} / {cov.requested_days} days</span>
                  </div>
                  {cov.partial_availability_note && (
                    <p className="mt-1 text-muted-foreground">{cov.partial_availability_note}</p>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      <PostAnalyticsDetailsDrawer
        organizationId={organizationId}
        postId={selectedPostId}
        onClose={() => setSelectedPostId(null)}
      />

      <GenerateReportDialog
        organizationId={organizationId}
        open={reportDialogOpen}
        onClose={() => setReportDialogOpen(false)}
        defaultDateFrom={dateFrom}
        defaultDateTo={dateTo}
      />
      </div>
    </AppLayout>
  );
}
