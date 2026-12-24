import { Calendar, CalendarClock, MoreHorizontal, Plus } from "lucide-react";
import { Link } from "react-router-dom";
import EmptyState from "@/components/dashboard/EmptyState";
import { useHasPermission } from "@/hooks/usePermissions";

export default function UpcomingPostsTable({ organizationId, posts = [] }) {
  const { allowed: canViewPosts } = useHasPermission(organizationId, "posts.view");
  const { allowed: canCreatePost } = useHasPermission(organizationId, "posts.create");
  const { allowed: canCreateCampaign } = useHasPermission(organizationId, "campaigns.create");

  return (
    <article className="flex flex-col gap-4 rounded-lg border border-border bg-card p-5 text-card-foreground shadow-2xs lg:col-span-8">
      <header className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-[15px] font-semibold text-card-foreground">
            Upcoming Scheduled Posts
          </h2>
          <p className="text-xs text-muted-foreground">
            Queued posts and campaign drafts
          </p>
        </div>
        {canViewPosts && (
          <Link
            to={`/workspace/${organizationId}/calendar`}
            className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-border bg-card px-2.5 py-1.5 text-xs font-medium text-foreground transition-colors hover:bg-muted"
          >
            <Calendar className="h-3.5 w-3.5" />
            <span>View Calendar</span>
          </Link>
        )}
      </header>

      {posts.length > 0 ? (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-border text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
              <tr>
                <th className="py-2.5 pr-4">Post Preview</th>
                <th className="px-3 py-2.5">Platforms</th>
                <th className="px-3 py-2.5">Scheduled</th>
                <th className="px-3 py-2.5">Campaign</th>
                <th className="px-3 py-2.5">Status</th>
                <th className="py-2.5 pl-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {posts.map((post) => (
                <tr key={post.id} className="transition-colors hover:bg-muted/40">
                  <td className="max-w-xs truncate py-3 pr-4 font-medium text-card-foreground">
                    {post.content}
                  </td>
                  <td className="px-3 py-3 text-muted-foreground">
                    {post.platforms?.join(", ") || "—"}
                  </td>
                  <td className="px-3 py-3 whitespace-nowrap text-muted-foreground">
                    {post.scheduled_at}
                  </td>
                  <td className="px-3 py-3 text-muted-foreground">
                    {post.campaign || "—"}
                  </td>
                  <td className="px-3 py-3">
                    <span className="rounded-full bg-accent px-2 py-0.5 text-[11px] font-medium text-accent-foreground">
                      {post.status}
                    </span>
                  </td>
                  <td className="py-3 pl-3 text-right">
                    <button
                      type="button"
                      aria-label="Post actions"
                      className="rounded p-1 text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
                    >
                      <MoreHorizontal className="h-4 w-4" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <EmptyState
          icon={CalendarClock}
          title="No scheduled posts"
          description="Post scheduling and publishing workflows will be available once content modules are enabled."
          minHeightClass="min-h-[180px]"
          actions={
            (canCreatePost || canCreateCampaign) && (
              <>
                {canCreatePost && (
                  <Link
                    to={`/workspace/${organizationId}/posts/new`}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-3 py-1.5 text-xs font-medium text-primary-foreground transition-colors hover:bg-primary-hover"
                  >
                    <Plus className="h-3.5 w-3.5" />
                    <span>Create Post</span>
                  </Link>
                )}
                {canCreateCampaign && (
                  <Link
                    to={`/workspace/${organizationId}/campaigns`}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-card px-3 py-1.5 text-xs font-medium text-foreground transition-colors hover:bg-muted"
                  >
                    <span>Create Campaign</span>
                  </Link>
                )}
              </>
            )
          }
        />
      )}
    </article>
  );
}
