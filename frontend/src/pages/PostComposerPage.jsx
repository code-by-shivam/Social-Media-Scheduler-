import { useEffect, useMemo, useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router-dom";
import {
  CalendarClock,
  CheckCircle2,
  ImagePlus,
  Repeat,
  Send,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { toast } from "sonner";
import WorkspaceShell from "@/components/workspace/WorkspaceShell";
import PublishNowConfirmationDialog from "@/components/publishing/PublishNowConfirmationDialog";
import SchedulePostDialog from "@/components/publishing/SchedulePostDialog";
import RecurringPostConfigDialog from "@/components/publishing/RecurringPostConfigDialog";
import { useCampaign, useCampaigns } from "@/hooks/useCampaigns";
import { useOrganization } from "@/hooks/useOrganizations";
import { useMyEffectivePermissions } from "@/hooks/usePermissions";
import { useMediaLibrary, usePublishingMutations } from "@/hooks/usePublishing";
import { useSocialAccounts } from "@/hooks/useSocialAccounts";
import { getApiErrorMessage } from "@/services/api";
import { postService } from "@/services/postService";

export default function PostComposerPage() {
  const { organizationId } = useParams();
  const [searchParams] = useSearchParams();
  const prefillDate = searchParams.get("scheduled_date");
  const prefillTime = searchParams.get("scheduled_time");
  const prefillPostId = searchParams.get("post_id");
  const prefillCampaignId = searchParams.get("campaign_id");
  const navigate = useNavigate();
  const { data: org } = useOrganization(organizationId);
  const { data: myPerms } = useMyEffectivePermissions(organizationId);
  const { data: accountsData } = useSocialAccounts(organizationId);
  const { data: campaignsData } = useCampaigns(organizationId, { page_size: 100 });
  const { data: mediaList = [], refetch: refetchMedia } = useMediaLibrary(organizationId);
  const { publishNow, schedulePost, createRecurrence } = usePublishingMutations(organizationId);

  const [campaignId, setCampaignId] = useState(prefillCampaignId || "");
  const { data: activeCampaign } = useCampaign(organizationId, campaignId || null);

  const allAccounts = useMemo(
    () => (Array.isArray(accountsData) ? accountsData : accountsData?.items || []),
    [accountsData]
  );
  const accounts = useMemo(() => {
    if (!campaignId || !activeCampaign?.social_accounts?.length) return allAccounts;
    const allowedSet = new Set(activeCampaign.social_accounts.map((a) => a.social_account_id));
    return allAccounts.filter((a) => allowedSet.has(a.id));
  }, [allAccounts, campaignId, activeCampaign]);
  const campaignsList = campaignsData?.items || [];

  const permSet = useMemo(() => new Set(myPerms?.permissions || []), [myPerms]);
  const isOwner = Boolean(myPerms?.is_owner || myPerms?.role === "OWNER");
  const canPublish = isOwner || permSet.has("posts.publish");
  const canSchedule = isOwner || permSet.has("posts.schedule");
  const canRecurring = isOwner || permSet.has("posts.recurring");
  const canUploadMedia = isOwner || permSet.has("media.upload");

  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [linkUrl, setLinkUrl] = useState("");
  const [selectedAccountIds, setSelectedAccountIds] = useState([]);
  const [selectedMediaIds, setSelectedMediaIds] = useState([]);
  const [pinterestBoardId, setPinterestBoardId] = useState("");
  const [savedPost, setSavedPost] = useState(null);
  const [saving, setSaving] = useState(false);
  const [uploading, setUploading] = useState(false);

  const [publishDialogOpen, setPublishDialogOpen] = useState(false);
  const [scheduleDialogOpen, setScheduleDialogOpen] = useState(Boolean(prefillDate));
  const [recurringDialogOpen, setRecurringDialogOpen] = useState(false);
  const [scheduleError, setScheduleError] = useState(null);

  useEffect(() => {
    if (!prefillPostId || !organizationId) return;
    postService
      .getPost(organizationId, prefillPostId)
      .then((p) => {
        setSavedPost(p);
        setTitle(p.title || "");
        setContent(p.base_content || "");
        setLinkUrl(p.link_url || "");
        if (p.campaign_id) setCampaignId(p.campaign_id);
        setSelectedAccountIds((p.targets || []).map((t) => t.social_account_id));
        setSelectedMediaIds((p.media_assets || []).map((m) => m.id));
      })
      .catch(() => {});
  }, [prefillPostId, organizationId]);

  const selectedAccounts = useMemo(
    () => accounts.filter((a) => selectedAccountIds.includes(a.id)),
    [accounts, selectedAccountIds]
  );

  const toggleAccount = (id) => {
    setSelectedAccountIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  };

  const toggleMedia = (id) => {
    setSelectedMediaIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  };

  const handleUploadFile = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const uploaded = await postService.uploadMedia(organizationId, file);
      await refetchMedia();
      setSelectedMediaIds((prev) => [...prev, uploaded.id]);
      toast.success("Media uploaded to Cloudinary.");
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Media upload failed."));
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const ensureSavedPost = async () => {
    if (selectedAccountIds.length === 0) {
      toast.error("Select at least one social account.");
      return null;
    }
    setSaving(true);
    try {
      const targets = selectedAccountIds.map((id) => {
        const acc = accounts.find((a) => a.id === id);
        const meta = {};
        if (acc?.platform === "PINTEREST" && pinterestBoardId.trim()) {
          meta.board_id = pinterestBoardId.trim();
        }
        return { social_account_id: id, target_metadata: meta };
      });
      const payload = {
        title: title.trim() || null,
        base_content: content,
        link_url: linkUrl.trim() || null,
        campaign_id: campaignId || null,
        media_asset_ids: selectedMediaIds,
        targets,
      };
      const post = savedPost
        ? await postService.updatePost(organizationId, savedPost.id, payload)
        : await postService.createPost(organizationId, payload);
      setSavedPost(post);
      return post;
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Unable to save post draft."));
      return null;
    } finally {
      setSaving(false);
    }
  };

  const handlePublishNow = async () => {
    const post = await ensureSavedPost();
    if (!post) return;
    try {
      const job = await publishNow.mutateAsync({
        post_id: post.id,
        social_account_ids: selectedAccountIds,
        idempotency_key: `pubnow-${post.id}-${Date.now()}`,
      });
      setPublishDialogOpen(false);
      toast.success("Publishing job queued for immediate execution.");
      navigate(`/workspace/${organizationId}/publishing/jobs/${job.id}`);
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Publish Now failed."));
    }
  };

  const handleScheduleConfirm = async ({ scheduled_date, scheduled_time }) => {
    setScheduleError(null);
    const post = await ensureSavedPost();
    if (!post) return;
    try {
      await schedulePost.mutateAsync({
        post_id: post.id,
        scheduled_date,
        scheduled_time,
        social_account_ids: selectedAccountIds,
        idempotency_key: `sched-${post.id}-${scheduled_date}-${scheduled_time}-${Date.now()}`,
      });
      setScheduleDialogOpen(false);
      toast.success("Post scheduled successfully.");
      navigate(`/workspace/${organizationId}/publishing`);
    } catch (err) {
      setScheduleError(getApiErrorMessage(err, "Failed to schedule post."));
    }
  };

  const handleRecurringConfirm = async (rulePayload) => {
    const post = await ensureSavedPost();
    if (!post) return;
    try {
      await createRecurrence.mutateAsync({
        ...rulePayload,
        post_id: post.id,
        social_account_ids: selectedAccountIds,
      });
      setRecurringDialogOpen(false);
      toast.success("Recurring post rule created.");
      navigate(`/workspace/${organizationId}/publishing/recurring`);
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Failed to create recurring rule."));
    }
  };

  const handleSubmitApproval = async () => {
    const post = await ensureSavedPost();
    if (!post) return;
    try {
      const updated = await postService.submitForApproval(organizationId, post.id);
      setSavedPost(updated);
      toast.success("Post submitted for approval.");
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Failed to submit for approval."));
    }
  };

  const hasPinterest = selectedAccounts.some((a) => a.platform === "PINTEREST");

  return (
    <WorkspaceShell organizationId={organizationId}>
      <div className="mx-auto max-w-5xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="font-heading text-2xl font-bold tracking-tight text-[#302E28] dark:text-slate-100">
              Post Composer
            </h1>
            <p className="text-sm text-muted-foreground">
              Compose multi-channel content, attach Cloudinary media, and publish or schedule.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={ensureSavedPost}
              disabled={saving}
              className="rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:bg-sidebar dark:text-slate-200"
            >
              {saving ? "Saving..." : "Save Draft"}
            </button>
            {savedPost?.approval_status === "PENDING" && (
              <button
                type="button"
                onClick={handleSubmitApproval}
                className="inline-flex items-center gap-1.5 rounded-lg border border-amber-300 bg-amber-50 px-3.5 py-2 text-sm font-medium text-amber-800 hover:bg-amber-100"
              >
                <ShieldCheck className="h-4 w-4" />
                Submit for Approval
              </button>
            )}
            <button
              type="button"
              disabled={!canRecurring || selectedAccountIds.length === 0}
              onClick={() => setRecurringDialogOpen(true)}
              title={!canRecurring ? "Requires posts.recurring permission" : "Configure recurring schedule"}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50 dark:border-border dark:bg-sidebar dark:text-slate-200"
            >
              <Repeat className="h-4 w-4" />
              Recurring
            </button>
            <button
              type="button"
              disabled={!canSchedule || selectedAccountIds.length === 0}
              onClick={() => setScheduleDialogOpen(true)}
              title={!canSchedule ? "Requires posts.schedule permission" : "Schedule for later"}
              className="inline-flex items-center gap-1.5 rounded-lg border border-brand bg-white px-3.5 py-2 text-sm font-medium text-brand hover:bg-[#F1F5FF] disabled:opacity-50 dark:bg-sidebar dark:text-[#D0AC80]"
            >
              <CalendarClock className="h-4 w-4" />
              Schedule Post
            </button>
            <button
              type="button"
              disabled={!canPublish || selectedAccountIds.length === 0}
              onClick={() => setPublishDialogOpen(true)}
              title={!canPublish ? "Requires posts.publish permission" : "Publish immediately"}
              className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary-hover disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
              Publish Now
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          <div className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 dark:border-border dark:bg-sidebar lg:col-span-2">
            <div>
              <label className="mb-1 block text-xs font-medium text-muted-foreground">
                Campaign (Optional)
              </label>
              <select
                value={campaignId}
                onChange={(e) => {
                  setCampaignId(e.target.value);
                  setSelectedAccountIds([]);
                }}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-border dark:bg-card dark:text-slate-100"
              >
                <option value="">No Campaign (Standalone Post)</option>
                {campaignsList
                  .filter((c) => c.status !== "ARCHIVED")
                  .map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name} ({c.status})
                    </option>
                  ))}
              </select>
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-muted-foreground">
                Internal Title (Optional)
              </label>
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Q1 Product Launch Announcement"
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-border dark:bg-card dark:text-slate-100"
              />
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between">
                <label className="text-xs font-medium text-muted-foreground">
                  Post Content
                </label>
                <span className="font-mono text-xs text-slate-400 tabular-nums">
                  {content.length} chars
                </span>
              </div>
              <textarea
                rows={6}
                value={content}
                onChange={(e) => setContent(e.target.value)}
                placeholder="Write your social post content..."
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-border dark:bg-card dark:text-slate-100"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-muted-foreground">
                Link URL (Optional)
              </label>
              <input
                type="url"
                value={linkUrl}
                onChange={(e) => setLinkUrl(e.target.value)}
                placeholder="https://example.com/launch"
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-border dark:bg-card dark:text-slate-100"
              />
            </div>

            {hasPinterest && (
              <div>
                <label className="mb-1 block text-xs font-medium text-muted-foreground">
                  Pinterest Board ID (Optional override)
                </label>
                <input
                  type="text"
                  value={pinterestBoardId}
                  onChange={(e) => setPinterestBoardId(e.target.value)}
                  placeholder="Numeric Pinterest board ID"
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-border dark:bg-card dark:text-slate-100"
                />
              </div>
            )}

            <div className="border-t border-slate-200 pt-4 dark:border-border">
              <div className="mb-2 flex items-center justify-between">
                <span className="text-xs font-medium text-foreground">
                  Media Attachments (Cloudinary)
                </span>
                {canUploadMedia && (
                  <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-brand hover:bg-slate-50 dark:border-border dark:hover:bg-[#302E28]">
                    <ImagePlus className="h-3.5 w-3.5" />
                    <span>{uploading ? "Uploading..." : "Upload Media"}</span>
                    <input
                      type="file"
                      accept="image/*,video/mp4,video/quicktime"
                      className="hidden"
                      onChange={handleUploadFile}
                      disabled={uploading}
                    />
                  </label>
                )}
              </div>
              {mediaList.length === 0 ? (
                <p className="text-xs text-slate-400">
                  No media assets uploaded yet. Upload an image or video for Instagram/Pinterest.
                </p>
              ) : (
                <div className="grid grid-cols-3 gap-2 sm:grid-cols-4">
                  {mediaList.map((m) => {
                    const selected = selectedMediaIds.includes(m.id);
                    return (
                      <button
                        key={m.id}
                        type="button"
                        onClick={() => toggleMedia(m.id)}
                        className={`relative overflow-hidden rounded-lg border text-left ${
                          selected
                            ? "border-brand ring-2 ring-[#705B44] dark:ring-[#D0AC80]/30"
                            : "border-slate-200 dark:border-border"
                        }`}
                      >
                        <img
                          src={m.secure_url}
                          alt={m.original_filename}
                          className="h-20 w-full object-cover"
                        />
                        {selected && (
                          <span className="absolute right-1 top-1 rounded-full bg-primary text-primary-foreground p-0.5 text-white">
                            <CheckCircle2 className="h-3.5 w-3.5" />
                          </span>
                        )}
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
          </div>

          <div className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 dark:border-border dark:bg-sidebar">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-[#302E28] dark:text-slate-100">
                Target Social Accounts
              </h2>
              <span className="text-xs text-slate-400 tabular-nums">
                {selectedAccountIds.length} selected
              </span>
            </div>
            {accounts.length === 0 ? (
              <p className="text-xs text-slate-500">
                No social accounts connected yet. Connect accounts from Social Accounts first.
              </p>
            ) : (
              <div className="space-y-2">
                {accounts.map((acc) => {
                  const checked = selectedAccountIds.includes(acc.id);
                  return (
                    <label
                      key={acc.id}
                      className={`flex cursor-pointer items-center justify-between gap-2 rounded-lg border p-3 text-xs transition-colors ${
                        checked
                          ? "border-brand bg-[#F1F5FF] dark:border-brand dark:bg-[#3A3730]"
                          : "border-slate-200 hover:bg-slate-50 dark:border-border dark:hover:bg-[#302E28]"
                      }`}
                    >
                      <div className="flex items-center gap-2.5 min-w-0">
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={() => toggleAccount(acc.id)}
                          className="h-4 w-4 rounded border-slate-300 text-brand"
                        />
                        <div className="min-w-0">
                          <p className="truncate font-medium text-foreground">
                            {acc.account_name}
                          </p>
                          <p className="text-[11px] text-slate-500">
                            {acc.platform} · {acc.status}
                          </p>
                        </div>
                      </div>
                    </label>
                  );
                })}
              </div>
            )}
            <div className="rounded-lg bg-slate-50 p-3 text-xs text-slate-500 dark:bg-[#302E28] dark:text-slate-400">
              <div className="flex items-center gap-1.5 font-medium text-foreground">
                <Sparkles className="h-3.5 w-3.5 text-brand" />
                <span>Queue Execution Policy</span>
              </div>
              <p className="mt-1">
                Different social accounts publish in parallel. Posts targeting the same social
                account execute sequentially.
              </p>
            </div>
          </div>
        </div>
      </div>

      <PublishNowConfirmationDialog
        open={publishDialogOpen}
        onClose={() => setPublishDialogOpen(false)}
        onConfirm={handlePublishNow}
        isSubmitting={saving || publishNow.isPending}
        postTitle={title}
        postContent={content}
        selectedAccounts={selectedAccounts}
        approvalStatus={savedPost?.approval_status || "NOT_REQUIRED"}
        mediaCount={selectedMediaIds.length}
      />

      <SchedulePostDialog
        open={scheduleDialogOpen}
        onClose={() => {
          setScheduleDialogOpen(false);
          setScheduleError(null);
        }}
        onConfirm={handleScheduleConfirm}
        isSubmitting={saving || schedulePost.isPending}
        organizationTimezone={org?.timezone || "UTC"}
        postContent={content}
        selectedAccounts={selectedAccounts}
        approvalStatus={savedPost?.approval_status || "NOT_REQUIRED"}
        serverError={scheduleError}
        initialDate={prefillDate}
        initialTime={prefillTime}
      />

      <RecurringPostConfigDialog
        open={recurringDialogOpen}
        onClose={() => setRecurringDialogOpen(false)}
        onConfirm={handleRecurringConfirm}
        isSubmitting={saving || createRecurrence.isPending}
        organizationId={organizationId}
        organizationTimezone={org?.timezone || "UTC"}
      />
    </WorkspaceShell>
  );
}
