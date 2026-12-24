import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  CheckCircle2,
  Clock,
  Eye,
  FileText,
  Files,
  Loader2,
  Plus,
  Search,
  Send,
  XCircle,
} from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";
import PermissionGuard from "@/components/permissions/PermissionGuard";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import WorkspaceShell from "@/components/workspace/WorkspaceShell";
import { useHasPermission } from "@/hooks/usePermissions";
import { getApiErrorMessage } from "@/services/api";
import { postService } from "@/services/postService";

const STATUS_BADGE_MAP = {
  DRAFT: "bg-secondary text-secondary-foreground",
  PENDING_APPROVAL: "bg-warning-bg text-warning-foreground",
  APPROVED: "bg-info-bg text-info-foreground",
  SCHEDULED: "bg-accent text-accent-foreground",
  PUBLISHED: "bg-success-bg text-success-foreground",
  PARTIALLY_PUBLISHED: "bg-warning-bg text-warning-foreground",
  FAILED: "bg-destructive-bg text-destructive-foreground",
  REJECTED: "bg-destructive-bg text-destructive-foreground",
  CANCELLED: "bg-muted text-muted-foreground",
};

function PostStatusBadge({ status }) {
  const cls = STATUS_BADGE_MAP[status] || "bg-secondary text-secondary-foreground";
  return (
    <span className={`inline-flex rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${cls}`}>
      {String(status || "DRAFT").replaceAll("_", " ")}
    </span>
  );
}

export default function AllPostsPage() {
  const { organizationId } = useParams();
  const queryClient = useQueryClient();

  const { allowed: canViewPosts } = useHasPermission(organizationId, "posts.view");
  const { allowed: canCreatePosts } = useHasPermission(organizationId, "posts.create");
  const { allowed: canSubmitApproval } = useHasPermission(
    organizationId,
    "posts.submit_for_approval"
  );
  const { allowed: canApprove } = useHasPermission(organizationId, "posts.approve");
  const { allowed: canReject } = useHasPermission(organizationId, "posts.reject");

  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [selectedPost, setSelectedPost] = useState(null);
  const [rejectReason, setRejectReason] = useState("");

  const postsQuery = useQuery({
    queryKey: ["posts", organizationId],
    queryFn: () => postService.listPosts(organizationId),
    enabled: Boolean(organizationId && canViewPosts),
  });

  const submitMutation = useMutation({
    mutationFn: (postId) => postService.submitForApproval(organizationId, postId),
    onSuccess: (updated) => {
      toast.success("Post submitted for approval.");
      setSelectedPost(updated);
      queryClient.invalidateQueries({ queryKey: ["posts", organizationId] });
    },
    onError: (err) => toast.error(getApiErrorMessage(err, "Unable to submit post for approval.")),
  });

  const approveMutation = useMutation({
    mutationFn: (postId) => postService.approvePost(organizationId, postId),
    onSuccess: (updated) => {
      toast.success("Post approved.");
      setSelectedPost(updated);
      queryClient.invalidateQueries({ queryKey: ["posts", organizationId] });
    },
    onError: (err) => toast.error(getApiErrorMessage(err, "Unable to approve post.")),
  });

  const rejectMutation = useMutation({
    mutationFn: ({ postId, reason }) => postService.rejectPost(organizationId, postId, reason),
    onSuccess: (updated) => {
      toast.success("Post rejected.");
      setRejectReason("");
      setSelectedPost(updated);
      queryClient.invalidateQueries({ queryKey: ["posts", organizationId] });
    },
    onError: (err) => toast.error(getApiErrorMessage(err, "Unable to reject post.")),
  });

  const posts = useMemo(() => postsQuery.data || [], [postsQuery.data]);

  const filteredPosts = useMemo(() => {
    const q = search.trim().toLowerCase();
    return posts.filter((post) => {
      if (statusFilter && post.status !== statusFilter) return false;
      if (!q) return true;
      const title = (post.title || "").toLowerCase();
      const caption = (post.caption || "").toLowerCase();
      return title.includes(q) || caption.includes(q);
    });
  }, [posts, search, statusFilter]);

  const summary = useMemo(() => {
    return {
      total: posts.length,
      drafts: posts.filter((p) => p.status === "DRAFT").length,
      pending: posts.filter((p) => p.status === "PENDING_APPROVAL").length,
      scheduled: posts.filter((p) => p.status === "SCHEDULED").length,
      published: posts.filter((p) => p.status === "PUBLISHED").length,
    };
  }, [posts]);

  return (
    <WorkspaceShell organizationId={organizationId}>
      {({ organization }) => {
        if (!organization) return null;

        return (
          <PermissionGuard
            organizationId={organizationId}
            permission="posts.view"
            showForbiddenBanner
          >
            <div className="space-y-6">
              {/* Header */}
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <h1 className="font-heading text-xl font-semibold text-foreground">
                    All Posts
                  </h1>
                  <p className="mt-1 text-sm text-muted-foreground">
                    Browse drafts, approval requests, scheduled posts, and published content.
                  </p>
                </div>

                {canCreatePosts && (
                  <Link
                    to={`/workspace/${organizationId}/posts/new`}
                    className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground shadow-xs transition-colors hover:bg-primary-hover"
                  >
                    <Plus className="h-4 w-4" />
                    <span>Create Post</span>
                  </Link>
                )}
              </div>

              {/* Summary Cards */}
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
                {[
                  { label: "Total Posts", val: summary.total, icon: Files },
                  { label: "Drafts", val: summary.drafts, icon: FileText },
                  { label: "Pending Approval", val: summary.pending, icon: Clock },
                  { label: "Scheduled", val: summary.scheduled, icon: Send },
                  { label: "Published", val: summary.published, icon: CheckCircle2 },
                ].map((card) => {
                  const Icon = card.icon;
                  return (
                    <div
                      key={card.label}
                      className="rounded-xl border border-border bg-card p-4 text-card-foreground shadow-2xs"
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-medium text-muted-foreground">
                          {card.label}
                        </span>
                        <Icon className="h-4 w-4 text-brand" />
                      </div>
                      <p className="mt-2 text-2xl font-bold tabular-nums text-foreground">
                        {card.val}
                      </p>
                    </div>
                  );
                })}
              </div>

              {/* Search & Filter */}
              <div className="flex flex-col gap-3 rounded-xl border border-border bg-card p-4 text-card-foreground shadow-2xs sm:flex-row sm:items-center">
                <div className="relative flex-1">
                  <Search className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-muted-foreground" />
                  <input
                    type="search"
                    aria-label="Search posts"
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    placeholder="Search post title or caption..."
                    className="w-full rounded-lg border border-input bg-input-bg py-2 pr-3 pl-9 text-sm text-foreground placeholder:text-muted-foreground focus:border-ring focus:outline-2 focus:outline-ring"
                  />
                </div>

                <select
                  aria-label="Filter by post status"
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}
                  className="rounded-lg border border-input bg-input-bg px-3 py-2 text-sm text-foreground focus:border-ring focus:outline-2 focus:outline-ring"
                >
                  <option value="">All Statuses</option>
                  <option value="DRAFT">Draft</option>
                  <option value="PENDING_APPROVAL">Pending Approval</option>
                  <option value="APPROVED">Approved</option>
                  <option value="SCHEDULED">Scheduled</option>
                  <option value="PUBLISHED">Published</option>
                  <option value="FAILED">Failed</option>
                  <option value="REJECTED">Rejected</option>
                </select>
              </div>

              {/* Posts List */}
              {postsQuery.isLoading ? (
                <div className="flex items-center gap-2 text-sm text-muted-foreground">
                  <Loader2 className="h-4 w-4 animate-spin text-brand" />
                  <span>Loading posts...</span>
                </div>
              ) : postsQuery.isError ? (
                <div className="rounded-xl border border-destructive/30 bg-destructive-bg p-6 text-center text-sm text-destructive-foreground">
                  Unable to load posts.
                </div>
              ) : filteredPosts.length === 0 ? (
                <div className="rounded-xl border border-border bg-card p-10 text-center text-card-foreground">
                  <Files className="mx-auto h-9 w-9 text-muted-foreground" />
                  <h2 className="mt-3 text-sm font-semibold text-foreground">No posts found</h2>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {posts.length === 0
                      ? "Create your first post to start drafting and scheduling content."
                      : "Try adjusting your search or status filter."}
                  </p>
                </div>
              ) : (
                <div className="overflow-x-auto rounded-xl border border-border bg-card text-card-foreground shadow-xs">
                  <table className="w-full text-left text-sm">
                    <thead className="border-b border-border bg-muted/60 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                      <tr>
                        <th className="px-4 py-3">Post</th>
                        <th className="px-4 py-3">Status</th>
                        <th className="px-4 py-3">Targets</th>
                        <th className="px-4 py-3">Created</th>
                        <th className="px-4 py-3 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border">
                      {filteredPosts.map((post) => (
                        <tr key={post.id} className="hover:bg-muted/40">
                          <td className="max-w-md px-4 py-3">
                            <p className="truncate font-medium text-foreground">
                              {post.title || "Untitled Post"}
                            </p>
                            <p className="mt-0.5 truncate text-xs text-muted-foreground">
                              {post.caption || "No caption"}
                            </p>
                          </td>
                          <td className="px-4 py-3">
                            <PostStatusBadge status={post.status} />
                          </td>
                          <td className="px-4 py-3 text-xs text-muted-foreground">
                            {Array.isArray(post.targets) ? post.targets.length : 0} account(s)
                          </td>
                          <td className="px-4 py-3 text-xs whitespace-nowrap text-muted-foreground">
                            {post.created_at
                              ? new Date(post.created_at).toLocaleDateString()
                              : "—"}
                          </td>
                          <td className="px-4 py-3 text-right">
                            <button
                              type="button"
                              onClick={() => {
                                setRejectReason("");
                                setSelectedPost(post);
                              }}
                              className="inline-flex items-center gap-1 rounded-md border border-border bg-card px-2.5 py-1 text-xs font-medium text-foreground hover:bg-muted"
                            >
                              <Eye className="h-3.5 w-3.5" />
                              <span>View</span>
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

            {/* Post Details Sheet */}
            <Sheet
              open={Boolean(selectedPost)}
              onOpenChange={(open) => {
                if (!open) setSelectedPost(null);
              }}
            >
              <SheetContent onClose={() => setSelectedPost(null)}>
                <SheetHeader>
                  <SheetTitle>{selectedPost?.title || "Untitled Post"}</SheetTitle>
                  <SheetDescription>Post content and approval workflow status.</SheetDescription>
                </SheetHeader>

                {selectedPost && (
                  <div className="space-y-5 px-6 py-5 text-xs">
                    <div className="flex items-center justify-between">
                      <PostStatusBadge status={selectedPost.status} />
                      <span className="text-muted-foreground">
                        {selectedPost.created_at
                          ? new Date(selectedPost.created_at).toLocaleString()
                          : ""}
                      </span>
                    </div>

                    <div className="rounded-xl border border-border bg-muted/50 p-4">
                      <p className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                        Caption
                      </p>
                      <p className="mt-2 whitespace-pre-wrap text-sm leading-relaxed text-foreground">
                        {selectedPost.caption || "No caption"}
                      </p>
                    </div>

                    {selectedPost.rejection_reason && (
                      <div className="rounded-xl border border-destructive/30 bg-destructive-bg p-3 text-destructive-foreground">
                        <p className="font-semibold">Rejection Reason</p>
                        <p className="mt-1">{selectedPost.rejection_reason}</p>
                      </div>
                    )}

                    {/* Workflow Actions */}
                    <div className="space-y-3 border-t border-border pt-4">
                      {canSubmitApproval &&
                        (selectedPost.status === "DRAFT" ||
                          selectedPost.status === "REJECTED") && (
                          <button
                            type="button"
                            disabled={submitMutation.isPending}
                            onClick={() => submitMutation.mutate(selectedPost.id)}
                            className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-3.5 py-2 text-xs font-medium text-primary-foreground hover:bg-primary-hover disabled:opacity-50"
                          >
                            <Send className="h-3.5 w-3.5" />
                            <span>Submit for Approval</span>
                          </button>
                        )}

                      {selectedPost.status === "PENDING_APPROVAL" && (canApprove || canReject) && (
                        <div className="space-y-2.5">
                          {canReject && (
                            <input
                              type="text"
                              value={rejectReason}
                              onChange={(e) => setRejectReason(e.target.value)}
                              placeholder="Optional rejection reason..."
                              className="w-full rounded-lg border border-input bg-input-bg px-3 py-2 text-xs text-foreground placeholder:text-muted-foreground"
                            />
                          )}
                          <div className="flex flex-wrap gap-2">
                            {canApprove && (
                              <button
                                type="button"
                                disabled={approveMutation.isPending}
                                onClick={() => approveMutation.mutate(selectedPost.id)}
                                className="inline-flex items-center gap-1.5 rounded-lg border border-success/30 bg-success-bg px-3 py-2 text-xs font-medium text-success-foreground hover:opacity-90 disabled:opacity-50"
                              >
                                <CheckCircle2 className="h-3.5 w-3.5" />
                                <span>Approve</span>
                              </button>
                            )}
                            {canReject && (
                              <button
                                type="button"
                                disabled={rejectMutation.isPending}
                                onClick={() =>
                                  rejectMutation.mutate({
                                    postId: selectedPost.id,
                                    reason: rejectReason.trim() || "Needs revision",
                                  })
                                }
                                className="inline-flex items-center gap-1.5 rounded-lg border border-destructive/30 bg-destructive-bg px-3 py-2 text-xs font-medium text-destructive-foreground hover:opacity-90 disabled:opacity-50"
                              >
                                <XCircle className="h-3.5 w-3.5" />
                                <span>Reject</span>
                              </button>
                            )}
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </SheetContent>
            </Sheet>
          </PermissionGuard>
        );
      }}
    </WorkspaceShell>
  );
}
