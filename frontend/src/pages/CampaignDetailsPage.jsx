import { useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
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
  Archive,
  ArrowLeft,
  Calendar,
  Pause,
  Pencil,
  Play,
  Plus,
  Share2,
  Trash2,
  Users,
} from "lucide-react";
import { toast } from "sonner";
import WorkspaceShell from "@/components/workspace/WorkspaceShell";
import CampaignStatusBadge, { OBJECTIVE_LABELS } from "@/components/campaigns/CampaignStatusBadge";
import {
  AddExistingPostsDialog,
  ArchiveCampaignDialog,
  AssignMembersDialog,
  ManageTargetAccountsDialog,
  PauseCampaignDialog,
  ResumeCampaignDialog,
} from "@/components/campaigns/CampaignDialogs";
import { PLATFORM_COLORS, PlatformDot, PlatformTag } from "@/components/calendar/PlatformAccents";
import { useCalendarEvents } from "@/hooks/useCalendar";
import {
  useCampaign,
  useCampaignActivity,
  useCampaignMutations,
  useCampaignPendingImpact,
  useCampaignPosts,
} from "@/hooks/useCampaigns";
import { useOrganizationMembers } from "@/hooks/useOrganizations";
import { useMyEffectivePermissions } from "@/hooks/usePermissions";
import { usePosts } from "@/hooks/usePublishing";
import { useSocialAccounts } from "@/hooks/useSocialAccounts";
import { getApiErrorMessage } from "@/services/api";

const TABS = ["Overview", "Posts", "Calendar", "Team", "Activity"];

export default function CampaignDetailsPage() {
  const { organizationId, campaignId } = useParams();
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState("Overview");
  const [pauseOpen, setPauseOpen] = useState(false);
  const [resumeOpen, setResumeOpen] = useState(false);
  const [archiveOpen, setArchiveOpen] = useState(false);
  const [addPostsOpen, setAddPostsOpen] = useState(false);
  const [assignMembersOpen, setAssignMembersOpen] = useState(false);
  const [manageAccountsOpen, setManageAccountsOpen] = useState(false);

  const { data: campaign, isLoading, isError } = useCampaign(organizationId, campaignId);
  const { data: postsData } = useCampaignPosts(organizationId, campaignId);
  const { data: activity = [] } = useCampaignActivity(organizationId, campaignId);
  const { data: impact } = useCampaignPendingImpact(
    organizationId,
    campaignId,
    pauseOpen || resumeOpen || archiveOpen
  );
  const { data: orgPosts = [] } = usePosts(organizationId);
  const { data: membersData } = useOrganizationMembers(organizationId);
  const { data: accountsData } = useSocialAccounts(organizationId);
  const { data: myPerms } = useMyEffectivePermissions(organizationId);

  const {
    pauseCampaign,
    resumeCampaign,
    archiveCampaign,
    associatePosts,
    removePost,
    assignMembers,
    removeMember,
    updateAccounts,
  } = useCampaignMutations(organizationId);

  const allMembers = useMemo(
    () => (Array.isArray(membersData) ? membersData : membersData?.items || []),
    [membersData]
  );
  const allAccounts = useMemo(
    () => (Array.isArray(accountsData) ? accountsData : accountsData?.items || []),
    [accountsData]
  );

  const permSet = useMemo(() => new Set(myPerms?.permissions || []), [myPerms]);
  const isOwner = Boolean(myPerms?.is_owner || myPerms?.role === "OWNER");
  const isArchived = campaign?.status === "ARCHIVED";
  const canEdit = !isArchived && (isOwner || permSet.has("campaigns.edit"));
  const canPause = !isArchived && (isOwner || permSet.has("campaigns.pause"));
  const canResume = !isArchived && (isOwner || permSet.has("campaigns.resume"));
  const canArchive = !isArchived && (isOwner || permSet.has("campaigns.archive"));
  const canAssignMembers = !isArchived && (isOwner || permSet.has("campaigns.assign_members"));
  const canManageAccounts = !isArchived && (isOwner || permSet.has("campaigns.manage_accounts"));
  const canManagePosts = !isArchived && (isOwner || permSet.has("campaigns.manage_posts"));
  const canCreatePost = !isArchived && (isOwner || permSet.has("posts.create"));

  const [calRange, setCalRange] = useState(() => {
    const now = new Date();
    return {
      start: new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), 1)).toISOString(),
      end: new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth() + 1, 7)).toISOString(),
    };
  });
  const { data: calEventsData } = useCalendarEvents(
    organizationId,
    activeTab === "Calendar" ? { ...calRange, campaign_id: campaignId } : {}
  );
  const calEvents = useMemo(() => calEventsData?.events || [], [calEventsData]);
  const outOfRangeEvents = useMemo(() => {
    if (!campaign?.start_date || !campaign?.end_date) return [];
    return calEvents.filter(
      (ev) => ev.local_date < campaign.start_date || ev.local_date > campaign.end_date
    );
  }, [calEvents, campaign]);

  if (isLoading) {
    return (
      <WorkspaceShell organizationId={organizationId}>
        <div className="mx-auto max-w-6xl space-y-4">
          <div className="h-32 animate-pulse rounded-xl bg-white dark:bg-sidebar" />
          <div className="h-64 animate-pulse rounded-xl bg-white dark:bg-sidebar" />
        </div>
      </WorkspaceShell>
    );
  }

  if (isError || !campaign) {
    return (
      <WorkspaceShell organizationId={organizationId}>
        <div className="mx-auto max-w-xl rounded-xl border border-red-200 bg-red-50 p-8 text-center">
          <p className="text-sm font-medium text-red-700">Campaign not found or access denied.</p>
          <Link
            to={`/workspace/${organizationId}/campaigns`}
            className="mt-3 inline-block text-xs font-semibold text-brand underline"
          >
            Back to Campaigns
          </Link>
        </div>
      </WorkspaceShell>
    );
  }

  const stats = campaign.stats || {};
  const posts = postsData?.items || [];
  const objectiveLabel =
    campaign.objective === "CUSTOM" && campaign.custom_objective
      ? campaign.custom_objective
      : OBJECTIVE_LABELS[campaign.objective] || campaign.objective;

  return (
    <WorkspaceShell organizationId={organizationId}>
      <div className="mx-auto max-w-[1440px] space-y-6">
        {/* Header */}
        <header className="rounded-xl border border-slate-200 bg-white p-6 pb-0 dark:border-border dark:bg-sidebar">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="space-y-2">
              <div className="flex flex-wrap items-center gap-2">
                <Link
                  to={`/workspace/${organizationId}/campaigns`}
                  className="inline-flex items-center gap-1 text-xs font-medium text-slate-500 hover:text-slate-900 dark:text-slate-400"
                >
                  <ArrowLeft className="h-3.5 w-3.5" />
                  Campaigns
                </Link>
                <CampaignStatusBadge status={campaign.status} />
                <span className="rounded-full bg-[#EFE9DC] px-2.5 py-0.5 text-xs font-medium text-brand dark:bg-[#3A3730] dark:text-[#D0AC80]">
                  {objectiveLabel}
                </span>
              </div>
              <h1 className="font-heading text-2xl font-bold text-[#302E28] dark:text-slate-100">
                {campaign.name}
              </h1>
              <div className="flex flex-wrap items-center gap-4 text-xs text-muted-foreground">
                <span className="inline-flex items-center gap-1.5 font-mono tabular-nums">
                  <Calendar className="h-3.5 w-3.5" />
                  {campaign.start_date || "Unscheduled"} – {campaign.end_date || "Unscheduled"} (
                  {campaign.timezone})
                </span>
                <div className="flex items-center gap-1">
                  {Array.from(new Set((campaign.social_accounts || []).map((a) => a.platform))).map(
                    (p) => (
                      <PlatformDot key={p} platform={p} />
                    )
                  )}
                </div>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {canEdit && (
                <Link
                  to={`/workspace/${organizationId}/campaigns/${campaign.id}/edit`}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:text-slate-200"
                >
                  <Pencil className="h-3.5 w-3.5" />
                  Edit Campaign
                </Link>
              )}
              {canAssignMembers && (
                <button
                  type="button"
                  onClick={() => setAssignMembersOpen(true)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:text-slate-200"
                >
                  <Users className="h-3.5 w-3.5" />
                  Manage Members
                </button>
              )}
              {canPause && campaign.status !== "PAUSED" && campaign.status !== "COMPLETED" && (
                <button
                  type="button"
                  onClick={() => setPauseOpen(true)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-amber-300 bg-amber-50 px-3 py-1.5 text-xs font-medium text-amber-800 hover:bg-amber-100"
                >
                  <Pause className="h-3.5 w-3.5" />
                  Pause
                </button>
              )}
              {canResume && campaign.status === "PAUSED" && (
                <button
                  type="button"
                  onClick={() => setResumeOpen(true)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-300 bg-emerald-50 px-3 py-1.5 text-xs font-medium text-emerald-800 hover:bg-emerald-100"
                >
                  <Play className="h-3.5 w-3.5" />
                  Resume
                </button>
              )}
              {canArchive && (
                <button
                  type="button"
                  onClick={() => setArchiveOpen(true)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-red-200 px-3 py-1.5 text-xs font-medium text-red-700 hover:bg-red-50 dark:border-red-900 dark:text-red-300"
                >
                  <Archive className="h-3.5 w-3.5" />
                  Archive
                </button>
              )}
              {canCreatePost && (
                <button
                  type="button"
                  onClick={() =>
                    navigate(`/workspace/${organizationId}/posts/new?campaign_id=${campaign.id}`)
                  }
                  className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-3.5 py-1.5 text-xs font-medium text-primary-foreground hover:bg-primary-hover"
                >
                  <Plus className="h-3.5 w-3.5" />
                  Add Post
                </button>
              )}
            </div>
          </div>

          {/* Tabs */}
          <div role="tablist" className="mt-6 flex flex-wrap gap-6 border-t border-slate-100 pt-1 dark:border-border">
            {TABS.map((t) => (
              <button
                key={t}
                role="tab"
                aria-selected={activeTab === t}
                onClick={() => setActiveTab(t)}
                className={`border-b-2 py-3 text-sm font-medium transition-colors ${
                  activeTab === t
                    ? "border-brand text-brand dark:text-[#D0AC80]"
                    : "border-transparent text-slate-500 hover:text-slate-800 dark:text-slate-400"
                }`}
              >
                {t}
              </button>
            ))}
          </div>
        </header>

        {/* Tab: Overview */}
        {activeTab === "Overview" && (
          <div className="space-y-6">
            <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
              {[
                { label: "Total Posts", val: stats.total_posts ?? 0 },
                { label: "Draft Posts", val: stats.draft_posts ?? 0 },
                { label: "Scheduled Posts", val: stats.scheduled_posts ?? 0 },
                { label: "Published Posts", val: stats.published_posts ?? 0 },
                { label: "Failed Posts", val: stats.failed_posts ?? 0 },
              ].map((k) => (
                <div
                  key={k.label}
                  className="rounded-xl border border-slate-200 bg-white p-4 dark:border-border dark:bg-sidebar"
                >
                  <p className="text-xs text-slate-500">{k.label}</p>
                  <p className="mt-1 text-2xl font-bold tabular-nums text-[#302E28] dark:text-slate-100">
                    {k.val}
                  </p>
                </div>
              ))}
            </div>

            <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
              <div className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 lg:col-span-2 dark:border-border dark:bg-sidebar">
                <h2 className="text-sm font-semibold text-[#302E28] dark:text-slate-100">
                  Campaign Summary & Progress
                </h2>
                <p className="text-sm text-muted-foreground">
                  {campaign.description || "No description provided."}
                </p>
                <div className="space-y-1.5">
                  <div className="flex justify-between text-xs">
                    <span>Publication Completion</span>
                    <span className="font-mono font-semibold tabular-nums">
                      {stats.completion_percent ?? 0}%
                    </span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-[#292722]">
                    <div
                      className="h-full rounded-full bg-primary text-primary-foreground"
                      style={{ width: `${stats.completion_percent ?? 0}%` }}
                    />
                  </div>
                </div>
              </div>

              <div className="space-y-3 rounded-xl border border-slate-200 bg-white p-5 dark:border-border dark:bg-sidebar">
                <div className="flex items-center justify-between">
                  <h2 className="text-sm font-semibold text-[#302E28] dark:text-slate-100">
                    Target Accounts ({campaign.social_accounts?.length || 0})
                  </h2>
                  {canManageAccounts && (
                    <button
                      type="button"
                      onClick={() => setManageAccountsOpen(true)}
                      className="inline-flex items-center gap-1 text-xs font-medium text-brand hover:underline"
                    >
                      <Share2 className="h-3.5 w-3.5" />
                      Manage
                    </button>
                  )}
                </div>
                <div className="space-y-2">
                  {(campaign.social_accounts || []).length === 0 ? (
                    <p className="text-xs text-slate-400">No target accounts configured.</p>
                  ) : (
                    campaign.social_accounts.map((a) => (
                      <div
                        key={a.id}
                        className="flex items-center justify-between rounded-lg border border-slate-100 p-2 text-xs dark:border-border"
                      >
                        <span className="flex items-center gap-2 font-medium">
                          <PlatformDot platform={a.platform} />
                          {a.account_name}
                        </span>
                        <span className="text-[11px] text-slate-400">{a.status}</span>
                      </div>
                    ))
                  )}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Tab: Posts */}
        {activeTab === "Posts" && (
          <div className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 dark:border-border dark:bg-sidebar">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="text-sm font-semibold text-[#302E28] dark:text-slate-100">
                Campaign Posts ({postsData?.total ?? 0})
              </h2>
              <div className="flex gap-2">
                {canManagePosts && (
                  <button
                    type="button"
                    onClick={() => setAddPostsOpen(true)}
                    className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:text-slate-200"
                  >
                    Add Existing Posts
                  </button>
                )}
                {canCreatePost && (
                  <button
                    type="button"
                    onClick={() =>
                      navigate(`/workspace/${organizationId}/posts/new?campaign_id=${campaign.id}`)
                    }
                    className="rounded-lg bg-primary text-primary-foreground px-3 py-1.5 text-xs font-medium text-white"
                  >
                    Create New Post
                  </button>
                )}
              </div>
            </div>

            {posts.length === 0 ? (
              <p className="py-8 text-center text-xs text-slate-500">
                No posts associated with this campaign yet.
              </p>
            ) : (
              <div className="space-y-2">
                {posts.map((p) => (
                  <div
                    key={p.id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 p-3 text-xs dark:border-border"
                  >
                    <div className="min-w-0 flex-1 space-y-1">
                      <p className="truncate font-semibold text-[#302E28] dark:text-slate-100">
                        {p.title || p.caption_preview || "Untitled Post"}
                      </p>
                      <div className="flex flex-wrap items-center gap-2 text-slate-500">
                        <span>{p.status}</span>
                        <span>· Approval: {p.approval_status}</span>
                        <span>· {p.author_name || "Member"}</span>
                        <div className="flex gap-1">
                          {(p.platforms || []).map((pl) => (
                            <PlatformTag key={pl} platform={pl} />
                          ))}
                        </div>
                      </div>
                    </div>
                    {canManagePosts && (
                      <button
                        type="button"
                        onClick={async () => {
                          try {
                            await removePost.mutateAsync({ campaignId, postId: p.id });
                            toast.success("Post removed from campaign.");
                          } catch (err) {
                            toast.error(getApiErrorMessage(err, "Unable to remove post."));
                          }
                        }}
                        className="inline-flex items-center gap-1 rounded border border-red-200 px-2.5 py-1 text-red-700 hover:bg-red-50 dark:border-red-900 dark:text-red-300"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                        Remove
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Tab: Calendar */}
        {activeTab === "Calendar" && (
          <div className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 dark:border-border dark:bg-sidebar">
            {outOfRangeEvents.length > 0 && (
              <div
                role="alert"
                className="flex items-center gap-2 rounded-lg border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-200"
              >
                <AlertTriangle className="h-4 w-4 shrink-0" />
                <span>
                  {outOfRangeEvents.length} scheduled post(s) fall outside this campaign&apos;s date
                  window ({campaign.start_date} – {campaign.end_date}). Reschedule them within the
                  campaign dates.
                </span>
              </div>
            )}
            <FullCalendar
              plugins={[classicTheme, dayGridPlugin, timeGridPlugin, listPlugin, interactionPlugin]}
              initialView="dayGridMonth"
              headerToolbar={{
                left: "prev,next today",
                center: "title",
                right: "dayGridMonth,timeGridWeek,timeGridDay,listWeek",
              }}
              height="auto"
              datesSet={(arg) => {
                setCalRange({ start: arg.start.toISOString(), end: arg.end.toISOString() });
              }}
              events={calEvents.map((ev) => ({
                id: ev.event_id,
                title: ev.title,
                start: ev.scheduled_for,
                borderColor: PLATFORM_COLORS[ev.platforms?.[0]] || "#705B44",
              }))}
            />
          </div>
        )}

        {/* Tab: Team */}
        {activeTab === "Team" && (
          <div className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 dark:border-border dark:bg-sidebar">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-[#302E28] dark:text-slate-100">
                Assigned Team Members ({campaign.members?.length || 0})
              </h2>
              {canAssignMembers && (
                <button
                  type="button"
                  onClick={() => setAssignMembersOpen(true)}
                  className="rounded-lg bg-primary text-primary-foreground px-3 py-1.5 text-xs font-medium text-white"
                >
                  Assign Members
                </button>
              )}
            </div>
            {(campaign.members || []).length === 0 ? (
              <p className="py-6 text-center text-xs text-slate-500">No members assigned yet.</p>
            ) : (
              <div className="space-y-2">
                {campaign.members.map((m) => (
                  <div
                    key={m.id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 p-3 text-xs dark:border-border"
                  >
                    <div>
                      <p className="font-semibold text-[#302E28] dark:text-slate-100">
                        {m.full_name} ({m.role})
                      </p>
                      <p className="text-slate-500">
                        {m.email} · {m.member_type || "Standard"} · Assigned{" "}
                        {new Date(m.assigned_at).toLocaleDateString()}
                      </p>
                    </div>
                    {canAssignMembers && (
                      <button
                        type="button"
                        onClick={async () => {
                          await removeMember.mutateAsync({
                            campaignId,
                            membershipId: m.membership_id,
                          });
                          toast.success("Member removed from campaign.");
                        }}
                        className="rounded border border-red-200 px-2.5 py-1 text-red-700 hover:bg-red-50"
                      >
                        Remove
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Tab: Activity */}
        {activeTab === "Activity" && (
          <div className="space-y-3 rounded-xl border border-slate-200 bg-white p-5 dark:border-border dark:bg-sidebar">
            <h2 className="text-sm font-semibold text-[#302E28] dark:text-slate-100">
              Campaign Activity Timeline
            </h2>
            {activity.length === 0 ? (
              <p className="py-6 text-center text-xs text-slate-500">No activity recorded yet.</p>
            ) : (
              <div className="space-y-2">
                {activity.map((ev) => (
                  <div
                    key={ev.id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-100 p-3 text-xs dark:border-border"
                  >
                    <div>
                      <span className="font-semibold text-[#302E28] dark:text-slate-100">
                        {ev.action.replaceAll("_", " ")}
                      </span>{" "}
                      <span className="text-slate-500">by {ev.actor_name || "System"}</span>
                    </div>
                    <span className="font-mono text-[11px] text-slate-400">
                      {new Date(ev.created_at).toLocaleString()}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      <PauseCampaignDialog
        open={pauseOpen}
        campaign={campaign}
        impact={impact}
        isSubmitting={pauseCampaign.isPending}
        onClose={() => setPauseOpen(false)}
        onConfirm={async () => {
          try {
            await pauseCampaign.mutateAsync(campaign.id);
            setPauseOpen(false);
            toast.success("Campaign paused and pending publications held.");
          } catch (err) {
            toast.error(getApiErrorMessage(err, "Unable to pause campaign."));
          }
        }}
      />

      <ResumeCampaignDialog
        open={resumeOpen}
        campaign={campaign}
        impact={impact}
        isSubmitting={resumeCampaign.isPending}
        onClose={() => setResumeOpen(false)}
        onConfirm={async (missedPolicy) => {
          try {
            await resumeCampaign.mutateAsync({ campaignId: campaign.id, missedPolicy });
            setResumeOpen(false);
            toast.success("Campaign resumed.");
          } catch (err) {
            toast.error(getApiErrorMessage(err, "Unable to resume campaign."));
          }
        }}
      />

      <ArchiveCampaignDialog
        open={archiveOpen}
        campaign={campaign}
        impact={impact}
        isSubmitting={archiveCampaign.isPending}
        onClose={() => setArchiveOpen(false)}
        onConfirm={async () => {
          try {
            await archiveCampaign.mutateAsync(campaign.id);
            setArchiveOpen(false);
            toast.success("Campaign archived.");
          } catch (err) {
            toast.error(getApiErrorMessage(err, "Unable to archive campaign."));
          }
        }}
      />

      <AddExistingPostsDialog
        open={addPostsOpen}
        campaignId={campaign.id}
        posts={orgPosts}
        isSubmitting={associatePosts.isPending}
        onClose={() => setAddPostsOpen(false)}
        onConfirm={async (postIds) => {
          try {
            await associatePosts.mutateAsync({ campaignId: campaign.id, postIds });
            setAddPostsOpen(false);
            toast.success("Posts added to campaign.");
          } catch (err) {
            toast.error(getApiErrorMessage(err, "Unable to add posts."));
          }
        }}
      />

      <AssignMembersDialog
        open={assignMembersOpen}
        allMembers={allMembers}
        assignedIds={(campaign.members || []).map((m) => m.membership_id)}
        isSubmitting={assignMembers.isPending}
        onClose={() => setAssignMembersOpen(false)}
        onConfirm={async (membershipIds) => {
          try {
            await assignMembers.mutateAsync({ campaignId: campaign.id, membershipIds });
            setAssignMembersOpen(false);
            toast.success("Members assigned to campaign.");
          } catch (err) {
            toast.error(getApiErrorMessage(err, "Unable to assign members."));
          }
        }}
      />

      <ManageTargetAccountsDialog
        open={manageAccountsOpen}
        allAccounts={allAccounts}
        currentAccountIds={(campaign.social_accounts || []).map((a) => a.social_account_id)}
        isSubmitting={updateAccounts.isPending}
        onClose={() => setManageAccountsOpen(false)}
        onConfirm={async (socialAccountIds) => {
          try {
            await updateAccounts.mutateAsync({ campaignId: campaign.id, socialAccountIds });
            setManageAccountsOpen(false);
            toast.success("Target accounts updated.");
          } catch (err) {
            toast.error(getApiErrorMessage(err, "Unable to update target accounts."));
          }
        }}
      />
    </WorkspaceShell>
  );
}
