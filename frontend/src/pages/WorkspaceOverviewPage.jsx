import { CalendarClock, CheckCircle2, Megaphone, Plus, Share2 } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import AppLayout from "@/components/layout/AppLayout";
import ConnectedAccountsPanel from "@/components/dashboard/ConnectedAccountsPanel";
import EngagementChart from "@/components/dashboard/EngagementChart";
import RecentActivityPanel from "@/components/dashboard/RecentActivityPanel";
import StatCard from "@/components/dashboard/StatCard";
import UpcomingPostsTable from "@/components/dashboard/UpcomingPostsTable";
import { ORGANIZATION_TYPE_LABELS } from "@/constants/organization";
import { useHasPermission } from "@/hooks/usePermissions";
import { useSocialAccounts, useSocialAccountsSummary } from "@/hooks/useSocialAccounts";

export default function WorkspaceOverviewPage() {
  const { organizationId } = useParams();
  const { allowed: canCreatePost } = useHasPermission(organizationId, "posts.create");
  const { allowed: canViewAnalytics } = useHasPermission(organizationId, "analytics.read");
  const { allowed: canViewSocialAccounts } = useHasPermission(
    organizationId,
    "social_accounts.view"
  );
  const { allowed: canViewPosts } = useHasPermission(organizationId, "posts.view");

  const { data: socialSummary } = useSocialAccountsSummary(
    organizationId,
    canViewSocialAccounts
  );
  const { data: socialAccountsData } = useSocialAccounts(
    organizationId,
    { page: 1, page_size: 5 },
    canViewSocialAccounts
  );
  const connectedAccountsCount = socialSummary?.connected_accounts ?? 0;
  const recentSocialAccounts = socialAccountsData?.items || [];

  return (
    <AppLayout organizationId={organizationId}>
      {({ organization }) => {
        if (!organization) return null;

        return (
          <div className="flex flex-col gap-6">
            {/* Dashboard Heading */}
            <section className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <h1 className="font-heading text-[22px] font-semibold tracking-tight text-foreground">
                    {organization.name}
                  </h1>
                  {organization.status === "ARCHIVED" && (
                    <span className="rounded bg-warning-bg px-2 py-0.5 text-xs font-semibold text-warning-foreground">
                      Archived
                    </span>
                  )}
                </div>
                <p className="mt-0.5 text-[13px] text-muted-foreground">
                  {ORGANIZATION_TYPE_LABELS[organization.organization_type] ||
                    organization.organization_type}{" "}
                  workspace overview
                </p>
              </div>

              {canCreatePost && (
                <Link
                  to={`/workspace/${organizationId}/posts/new`}
                  className="inline-flex shrink-0 items-center justify-center gap-2 rounded-lg bg-primary px-4 py-2 text-[13px] font-medium text-primary-foreground shadow-2xs transition-colors hover:bg-primary-hover"
                >
                  <Plus className="h-4 w-4" />
                  <span>Create Post</span>
                </Link>
              )}
            </section>

            {/* 4 KPI Cards */}
            <section
              aria-label="Key metrics"
              className="grid grid-cols-1 items-stretch gap-4 sm:grid-cols-2 lg:grid-cols-4"
            >
              <StatCard
                title="Connected Social Accounts"
                value={connectedAccountsCount}
                sublabel={
                  connectedAccountsCount > 0
                    ? `Across ${socialSummary?.platforms_count || 1} platforms`
                    : "Not connected yet"
                }
                icon={Share2}
              />
              <StatCard
                title="Scheduled Posts"
                value={0}
                sublabel="Queue empty"
                icon={CalendarClock}
              />
              <StatCard
                title="Published Posts"
                value={0}
                sublabel="No posts yet"
                icon={CheckCircle2}
              />
              <StatCard
                title="Active Campaigns"
                value={0}
                sublabel="No active campaigns"
                icon={Megaphone}
              />
            </section>

            {/* Middle Row: Engagement Overview (8 cols) + Connected Social Accounts (4 cols) */}
            {(canViewAnalytics || canViewSocialAccounts) && (
              <section className="grid grid-cols-1 items-stretch gap-4 lg:grid-cols-12">
                {canViewAnalytics && <EngagementChart data={[]} />}
                {canViewSocialAccounts && (
                  <ConnectedAccountsPanel
                    organizationId={organizationId}
                    accounts={recentSocialAccounts}
                  />
                )}
              </section>
            )}

            {/* Bottom Row: Upcoming Scheduled Posts (8 cols) + Recent Activity (4 cols) */}
            <section className="grid grid-cols-1 items-stretch gap-4 lg:grid-cols-12">
              {canViewPosts && <UpcomingPostsTable organizationId={organizationId} posts={[]} />}
              <RecentActivityPanel organizationId={organizationId} />
            </section>
          </div>
        );
      }}
    </AppLayout>
  );
}
