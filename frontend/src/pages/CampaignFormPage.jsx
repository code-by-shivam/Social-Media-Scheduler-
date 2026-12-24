import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, Globe, ImagePlus, Save, Sparkles } from "lucide-react";
import { toast } from "sonner";
import WorkspaceShell from "@/components/workspace/WorkspaceShell";
import { OBJECTIVE_LABELS } from "@/components/campaigns/CampaignStatusBadge";
import { useCampaign, useCampaignMutations } from "@/hooks/useCampaigns";
import { useOrganization, useOrganizationMembers } from "@/hooks/useOrganizations";
import { useSocialAccounts } from "@/hooks/useSocialAccounts";
import { getApiErrorMessage } from "@/services/api";
import { postService } from "@/services/postService";

export default function CampaignFormPage({ mode = "create" }) {
  const { organizationId, campaignId } = useParams();
  const navigate = useNavigate();
  const isEdit = mode === "edit" && Boolean(campaignId);

  const { data: org } = useOrganization(organizationId);
  const { data: existing } = useCampaign(organizationId, isEdit ? campaignId : null);
  const { data: membersData } = useOrganizationMembers(organizationId);
  const { data: accountsData } = useSocialAccounts(organizationId);
  const { createCampaign, updateCampaign } = useCampaignMutations(organizationId);

  const members = useMemo(
    () => (Array.isArray(membersData) ? membersData : membersData?.items || []),
    [membersData]
  );
  const accounts = useMemo(
    () => (Array.isArray(accountsData) ? accountsData : accountsData?.items || []),
    [accountsData]
  );

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [objective, setObjective] = useState("BRAND_AWARENESS");
  const [customObjective, setCustomObjective] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [coverMediaId, setCoverMediaId] = useState(null);
  const [coverUrl, setCoverUrl] = useState(null);
  const [selectedAccounts, setSelectedAccounts] = useState([]);
  const [selectedMembers, setSelectedMembers] = useState([]);
  const [uploading, setUploading] = useState(false);

  useEffect(() => {
    if (isEdit && existing) {
      setName(existing.name || "");
      setDescription(existing.description || "");
      setObjective(existing.objective || "BRAND_AWARENESS");
      setCustomObjective(existing.custom_objective || "");
      setStartDate(existing.start_date || "");
      setEndDate(existing.end_date || "");
      setCoverMediaId(existing.cover_media_asset_id || null);
      setCoverUrl(existing.cover_image_url || null);
      setSelectedAccounts((existing.social_accounts || []).map((a) => a.social_account_id));
      setSelectedMembers((existing.members || []).map((m) => m.membership_id));
    }
  }, [isEdit, existing]);

  const toggleItem = (setter, id) => {
    setter((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  const handleCoverUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const uploaded = await postService.uploadMedia(organizationId, file);
      setCoverMediaId(uploaded.id);
      setCoverUrl(uploaded.secure_url);
      toast.success("Cover image uploaded.");
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Cover upload failed."));
    } finally {
      setUploading(false);
    }
  };

  const handleSubmit = async (saveAsDraft = false) => {
    if (!name.trim()) {
      toast.error("Campaign name is required.");
      return;
    }
    if (objective === "CUSTOM" && !customObjective.trim()) {
      toast.error("Please enter a custom objective.");
      return;
    }
    if (!saveAsDraft && (!startDate || !endDate)) {
      toast.error("Start date and end date are required.");
      return;
    }
    if (startDate && endDate && endDate < startDate) {
      toast.error("End date cannot be earlier than start date.");
      return;
    }

    const payload = {
      name: name.trim(),
      description: description.trim() || null,
      objective,
      custom_objective: objective === "CUSTOM" ? customObjective.trim() : null,
      cover_media_asset_id: coverMediaId,
      start_date: startDate || null,
      end_date: endDate || null,
      save_as_draft: saveAsDraft,
      social_account_ids: selectedAccounts,
      member_membership_ids: selectedMembers,
      ...(isEdit && existing ? { expected_version: existing.version } : {}),
    };

    try {
      const res = isEdit
        ? await updateCampaign.mutateAsync({ campaignId, payload })
        : await createCampaign.mutateAsync(payload);
      toast.success(isEdit ? "Campaign updated." : "Campaign created.");
      navigate(`/workspace/${organizationId}/campaigns/${res.id}`);
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Unable to save campaign."));
    }
  };

  const isBusy = createCampaign.isPending || updateCampaign.isPending;

  return (
    <WorkspaceShell organizationId={organizationId}>
      <div className="mx-auto max-w-4xl space-y-6">
        <div className="flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Link
              to={`/workspace/${organizationId}/campaigns`}
              className="inline-flex items-center gap-1 text-xs font-medium text-slate-500 hover:text-slate-900 dark:text-slate-400"
            >
              <ArrowLeft className="h-4 w-4" />
              Campaigns
            </Link>
            <h1 className="font-heading text-2xl font-bold tracking-tight text-[#302E28] dark:text-slate-100">
              {isEdit ? "Edit Campaign" : "Create Campaign"}
            </h1>
          </div>
          <span className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 font-mono text-xs text-slate-600 dark:border-border dark:bg-sidebar dark:text-slate-300">
            <Globe className="h-3.5 w-3.5 text-brand" />
            {org?.timezone || "UTC"}
          </span>
        </div>

        <div className="space-y-5 rounded-xl border border-slate-200 bg-white p-6 dark:border-border dark:bg-sidebar">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs font-medium text-foreground">
                Campaign Name *
              </label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g., Q1 Product Launch — SocialPilot 4.0"
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-border dark:bg-card dark:text-slate-100"
              />
            </div>

            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs font-medium text-foreground">
                Description
              </label>
              <textarea
                rows={3}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Campaign goals, messaging pillars, and deliverables..."
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-border dark:bg-card dark:text-slate-100"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-foreground">
                Objective
              </label>
              <select
                value={objective}
                onChange={(e) => setObjective(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-border dark:bg-card dark:text-slate-100"
              >
                {Object.entries(OBJECTIVE_LABELS).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v}
                  </option>
                ))}
              </select>
            </div>

            {objective === "CUSTOM" && (
              <div>
                <label className="mb-1 block text-xs font-medium text-foreground">
                  Custom Objective *
                </label>
                <input
                  type="text"
                  value={customObjective}
                  onChange={(e) => setCustomObjective(e.target.value)}
                  placeholder="Describe custom campaign objective"
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-border dark:bg-card dark:text-slate-100"
                />
              </div>
            )}

            <div>
              <label className="mb-1 block text-xs font-medium text-foreground">
                Start Date
              </label>
              <input
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm tabular-nums dark:border-border dark:bg-card dark:text-slate-100"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-foreground">
                End Date
              </label>
              <input
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm tabular-nums dark:border-border dark:bg-card dark:text-slate-100"
              />
            </div>
          </div>

          {/* Optional Cover Image */}
          <div className="border-t border-slate-200 pt-4 dark:border-border">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-foreground">
                Cover Image (Optional)
              </span>
              <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-brand hover:bg-slate-50 dark:border-border">
                <ImagePlus className="h-3.5 w-3.5" />
                <span>{uploading ? "Uploading..." : "Upload Cover"}</span>
                <input
                  type="file"
                  accept="image/*"
                  className="hidden"
                  onChange={handleCoverUpload}
                  disabled={uploading}
                />
              </label>
            </div>
            {coverUrl && (
              <img
                src={coverUrl}
                alt="Campaign cover"
                className="mt-3 h-32 w-full rounded-lg object-cover"
              />
            )}
          </div>

          {/* Target Accounts & Members */}
          <div className="grid grid-cols-1 gap-5 border-t border-slate-200 pt-4 md:grid-cols-2 dark:border-border">
            <div>
              <p className="mb-2 text-xs font-medium text-foreground">
                Target Social Accounts ({selectedAccounts.length})
              </p>
              <div className="max-h-48 space-y-1.5 overflow-y-auto rounded-lg border border-slate-200 p-2.5 dark:border-border">
                {accounts.length === 0 ? (
                  <p className="text-xs text-slate-400">No social accounts connected.</p>
                ) : (
                  accounts.map((acc) => (
                    <label key={acc.id} className="flex cursor-pointer items-center gap-2 text-xs">
                      <input
                        type="checkbox"
                        checked={selectedAccounts.includes(acc.id)}
                        onChange={() => toggleItem(setSelectedAccounts, acc.id)}
                        className="h-4 w-4 rounded border-slate-300 text-brand"
                      />
                      <span className="truncate font-medium text-foreground">
                        {acc.platform} · {acc.account_name}
                      </span>
                    </label>
                  ))
                )}
              </div>
            </div>

            <div>
              <p className="mb-2 text-xs font-medium text-foreground">
                Assigned Team Members ({selectedMembers.length})
              </p>
              <div className="max-h-48 space-y-1.5 overflow-y-auto rounded-lg border border-slate-200 p-2.5 dark:border-border">
                {members.length === 0 ? (
                  <p className="text-xs text-slate-400">No organization members found.</p>
                ) : (
                  members.map((m) => (
                    <label key={m.id} className="flex cursor-pointer items-center gap-2 text-xs">
                      <input
                        type="checkbox"
                        checked={selectedMembers.includes(m.id)}
                        onChange={() => toggleItem(setSelectedMembers, m.id)}
                        className="h-4 w-4 rounded border-slate-300 text-brand"
                      />
                      <span className="truncate font-medium text-foreground">
                        {m.full_name || m.user?.full_name || m.email} ({m.role})
                      </span>
                    </label>
                  ))
                )}
              </div>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-end gap-2 border-t border-slate-200 pt-4 dark:border-border">
            <Link
              to={`/workspace/${organizationId}/campaigns`}
              className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:text-slate-300"
            >
              Cancel
            </Link>
            <button
              type="button"
              disabled={isBusy}
              onClick={() => handleSubmit(true)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50 dark:border-border dark:text-slate-200"
            >
              <Save className="h-4 w-4" />
              Save as Draft
            </button>
            <button
              type="button"
              disabled={isBusy}
              onClick={() => handleSubmit(false)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary-hover disabled:opacity-50"
            >
              <Sparkles className="h-4 w-4" />
              {isEdit ? "Save Changes" : "Create Campaign"}
            </button>
          </div>
        </div>
      </div>
    </WorkspaceShell>
  );
}
