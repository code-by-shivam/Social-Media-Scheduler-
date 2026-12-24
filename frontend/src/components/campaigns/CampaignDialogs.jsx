import { useMemo, useState } from "react";
import { Archive, Info, PauseCircle, PlayCircle, Search, Share2, Users, X } from "lucide-react";

export function PauseCampaignDialog({ open, campaign, impact, isSubmitting, onClose, onConfirm }) {
  if (!open || !campaign) return null;
  return (
    <div role="alertdialog" aria-modal="true" className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-[1px]">
      <div className="w-full max-w-lg overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl dark:border-border dark:bg-sidebar">
        <header className="flex items-center justify-between border-b border-slate-200 px-6 py-4 dark:border-border">
          <div className="flex items-center gap-3">
            <span className="flex h-9 w-9 items-center justify-center rounded-full bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300">
              <PauseCircle className="h-5 w-5" />
            </span>
            <div>
              <h2 className="text-base font-semibold text-[#302E28] dark:text-slate-100">Pause Campaign?</h2>
              <p className="text-xs text-slate-500">{campaign.name}</p>
            </div>
          </div>
          <button type="button" onClick={onClose} className="rounded p-1 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800">
            <X className="h-4 w-4" />
          </button>
        </header>
        <div className="space-y-4 p-6 text-xs">
          <div className="grid grid-cols-2 gap-3">
            <div className="rounded-lg border border-border bg-muted/60 p-3 ">
              <p className="text-slate-500">Pending Publications Held</p>
              <p className="mt-1 text-xl font-bold text-amber-700 tabular-nums dark:text-amber-300">
                {impact?.held_or_pending_jobs ?? 0}
              </p>
            </div>
            <div className="rounded-lg border border-border bg-muted/60 p-3 ">
              <p className="text-slate-500">Currently Executing</p>
              <p className="mt-1 text-xl font-bold text-[#302E28] tabular-nums dark:text-slate-100">
                {impact?.in_flight_jobs ?? 0}
              </p>
            </div>
          </div>
          <div className="flex items-start gap-2 rounded-lg border border-border bg-muted/60 p-3 text-slate-600  dark:text-slate-300">
            <Info className="mt-0.5 h-4 w-4 shrink-0 text-brand" />
            <span>
              <strong>{impact?.published_jobs ?? 0} already published</strong> job(s) will remain live on social platforms. Pending jobs will be held without failing until resumed.
            </span>
          </div>
        </div>
        <footer className="flex justify-end gap-2 border-t border-slate-200 px-6 py-4 dark:border-border">
          <button type="button" onClick={onClose} className="rounded-lg border border-slate-200 px-4 py-2 text-xs font-medium text-slate-700 dark:border-border dark:text-slate-300">
            Cancel
          </button>
          <button type="button" disabled={isSubmitting} onClick={onConfirm} className="rounded-lg bg-amber-600 px-4 py-2 text-xs font-medium text-white hover:bg-amber-700 disabled:opacity-50">
            {isSubmitting ? "Pausing..." : "Confirm Pause"}
          </button>
        </footer>
      </div>
    </div>
  );
}

export function ResumeCampaignDialog({ open, campaign, impact, isSubmitting, onClose, onConfirm }) {
  const [missedPolicy, setMissedPolicy] = useState("return_to_draft");
  if (!open || !campaign) return null;
  return (
    <div role="alertdialog" aria-modal="true" className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-[1px]">
      <div className="w-full max-w-lg overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl dark:border-border dark:bg-sidebar">
        <header className="flex items-center justify-between border-b border-slate-200 px-6 py-4 dark:border-border">
          <div className="flex items-center gap-3">
            <span className="flex h-9 w-9 items-center justify-center rounded-full bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300">
              <PlayCircle className="h-5 w-5" />
            </span>
            <div>
              <h2 className="text-base font-semibold text-[#302E28] dark:text-slate-100">Resume Campaign?</h2>
              <p className="text-xs text-slate-500">{campaign.name}</p>
            </div>
          </div>
          <button type="button" onClick={onClose} className="rounded p-1 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800">
            <X className="h-4 w-4" />
          </button>
        </header>
        <div className="space-y-4 p-6 text-xs">
          <div className="grid grid-cols-2 gap-3">
            <div className="rounded-lg border border-border bg-muted/60 p-3 ">
              <p className="text-slate-500">Upcoming Held</p>
              <p className="mt-1 text-xl font-bold text-brand tabular-nums">{impact?.upcoming_held_jobs ?? 0}</p>
            </div>
            <div className="rounded-lg border border-red-200 bg-red-50 p-3 dark:border-red-900 dark:bg-red-950/30">
              <p className="text-red-700 dark:text-red-300">Missed Scheduled</p>
              <p className="mt-1 text-xl font-bold text-red-700 tabular-nums dark:text-red-300">{impact?.missed_held_jobs ?? 0}</p>
            </div>
          </div>
          <div className="space-y-2">
            <p className="font-medium text-foreground">How should missed publications be handled?</p>
            <label className="flex cursor-pointer items-start gap-2 rounded-lg border border-slate-200 p-3 dark:border-border">
              <input type="radio" checked={missedPolicy === "return_to_draft"} onChange={() => setMissedPolicy("return_to_draft")} className="mt-0.5 text-brand" />
              <div>
                <p className="font-medium text-foreground">Move missed posts to Drafts for manual rescheduling</p>
                <p className="text-slate-500">Recommended. Missed posts will not publish automatically at once.</p>
              </div>
            </label>
            <label className="flex cursor-pointer items-start gap-2 rounded-lg border border-slate-200 p-3 dark:border-border">
              <input type="radio" checked={missedPolicy === "keep_missed"} onChange={() => setMissedPolicy("keep_missed")} className="mt-0.5 text-brand" />
              <div>
                <p className="font-medium text-foreground">Keep missed posts marked as Missed</p>
                <p className="text-slate-500">Only future held publications will resume on their schedule.</p>
              </div>
            </label>
          </div>
        </div>
        <footer className="flex justify-end gap-2 border-t border-slate-200 px-6 py-4 dark:border-border">
          <button type="button" onClick={onClose} className="rounded-lg border border-slate-200 px-4 py-2 text-xs font-medium text-slate-700 dark:border-border dark:text-slate-300">
            Cancel
          </button>
          <button type="button" disabled={isSubmitting} onClick={() => onConfirm(missedPolicy)} className="rounded-lg bg-primary px-4 py-2 text-xs font-medium text-primary-foreground hover:bg-primary-hover disabled:opacity-50">
            {isSubmitting ? "Resuming..." : "Confirm Resume"}
          </button>
        </footer>
      </div>
    </div>
  );
}

export function ArchiveCampaignDialog({ open, campaign, impact, isSubmitting, onClose, onConfirm }) {
  if (!open || !campaign) return null;
  const blocked = (impact?.held_or_pending_jobs ?? 0) > 0 || (impact?.in_flight_jobs ?? 0) > 0 || (impact?.active_recurrences ?? 0) > 0;
  return (
    <div role="alertdialog" aria-modal="true" className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-[1px]">
      <div className="w-full max-w-md overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl dark:border-border dark:bg-sidebar">
        <header className="flex items-center justify-between border-b border-slate-200 px-6 py-4 dark:border-border">
          <div className="flex items-center gap-2 text-red-700 dark:text-red-400">
            <Archive className="h-5 w-5" />
            <h2 className="text-base font-semibold text-[#302E28] dark:text-slate-100">Archive Campaign?</h2>
          </div>
          <button type="button" onClick={onClose} className="rounded p-1 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800">
            <X className="h-4 w-4" />
          </button>
        </header>
        <div className="space-y-3 p-6 text-xs text-muted-foreground">
          <p>Archiving <strong>{campaign.name}</strong> places it into read-only mode. Campaign history and already published posts on social platforms are preserved.</p>
          {blocked && (
            <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-red-700 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300">
              Pending publications ({impact?.held_or_pending_jobs ?? 0}), in-flight jobs ({impact?.in_flight_jobs ?? 0}), or active recurrences ({impact?.active_recurrences ?? 0}) must be resolved before archiving.
            </div>
          )}
        </div>
        <footer className="flex justify-end gap-2 border-t border-slate-200 px-6 py-4 dark:border-border">
          <button type="button" onClick={onClose} className="rounded-lg border border-slate-200 px-4 py-2 text-xs font-medium text-slate-700 dark:border-border dark:text-slate-300">
            Keep Campaign
          </button>
          <button type="button" disabled={blocked || isSubmitting} onClick={onConfirm} className="rounded-lg bg-[#BF0715] px-4 py-2 text-xs font-medium text-white hover:bg-[#9E0611] disabled:opacity-50">
            {isSubmitting ? "Archiving..." : "Confirm Archive"}
          </button>
        </footer>
      </div>
    </div>
  );
}

export function AddExistingPostsDialog({ open, campaignId, posts = [], isSubmitting, onClose, onConfirm }) {
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState([]);
  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return posts.filter((p) => !q || (p.title || "").toLowerCase().includes(q) || (p.base_content || "").toLowerCase().includes(q));
  }, [posts, search]);

  if (!open) return null;

  const toggle = (id) => setSelected((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));

  return (
    <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-[1px]">
      <div className="w-full max-w-xl overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl dark:border-border dark:bg-sidebar">
        <header className="flex items-center justify-between border-b border-slate-200 px-6 py-4 dark:border-border">
          <h2 className="text-base font-semibold text-[#302E28] dark:text-slate-100">Add Existing Posts</h2>
          <button type="button" onClick={onClose} className="rounded p-1 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800">
            <X className="h-4 w-4" />
          </button>
        </header>
        <div className="space-y-3 p-6">
          <div className="relative">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input type="text" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search organization posts..." className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-xs dark:border-border dark:bg-card dark:text-slate-100" />
          </div>
          <div className="max-h-72 space-y-2 overflow-y-auto">
            {filtered.map((p) => {
              const otherCampaign = p.campaign_id && p.campaign_id !== campaignId;
              const alreadyHere = p.campaign_id === campaignId;
              const disabled = Boolean(otherCampaign || alreadyHere);
              return (
                <label key={p.id} className={`flex items-start gap-2.5 rounded-lg border p-3 text-xs ${disabled ? "opacity-55 cursor-not-allowed bg-slate-50 dark:bg-[#302E28]" : "cursor-pointer hover:bg-slate-50 dark:hover:bg-[#302E28]"} border-slate-200 dark:border-border`}>
                  <input type="checkbox" disabled={disabled} checked={selected.includes(p.id)} onChange={() => toggle(p.id)} className="mt-0.5 h-4 w-4 rounded text-brand" />
                  <div className="min-w-0 flex-1">
                    <p className="truncate font-semibold text-[#302E28] dark:text-slate-100">{p.title || p.base_content?.slice(0, 60) || "Untitled Post"}</p>
                    <p className="text-[11px] text-slate-500">
                      {p.status} · {otherCampaign ? "Already assigned to another campaign" : alreadyHere ? "Already in this campaign" : "Eligible"}
                    </p>
                  </div>
                </label>
              );
            })}
          </div>
        </div>
        <footer className="flex justify-end gap-2 border-t border-slate-200 px-6 py-4 dark:border-border">
          <button type="button" onClick={onClose} className="rounded-lg border border-slate-200 px-4 py-2 text-xs font-medium text-slate-700 dark:border-border dark:text-slate-300">Cancel</button>
          <button type="button" disabled={selected.length === 0 || isSubmitting} onClick={() => onConfirm(selected)} className="rounded-lg bg-primary px-4 py-2 text-xs font-medium text-primary-foreground hover:bg-primary-hover disabled:opacity-50">
            Add Selected Posts ({selected.length})
          </button>
        </footer>
      </div>
    </div>
  );
}

export function AssignMembersDialog({ open, allMembers = [], assignedIds = [], isSubmitting, onClose, onConfirm }) {
  const [selected, setSelected] = useState([]);
  if (!open) return null;
  const available = allMembers.filter((m) => !assignedIds.includes(m.id));
  const toggle = (id) => setSelected((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  return (
    <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-[1px]">
      <div className="w-full max-w-md overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl dark:border-border dark:bg-sidebar">
        <header className="flex items-center justify-between border-b border-slate-200 px-6 py-4 dark:border-border">
          <div className="flex items-center gap-2"><Users className="h-4 w-4 text-brand" /><h2 className="text-base font-semibold">Assign Team Members</h2></div>
          <button type="button" onClick={onClose} className="rounded p-1 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"><X className="h-4 w-4" /></button>
        </header>
        <div className="max-h-72 space-y-2 overflow-y-auto p-6">
          {available.length === 0 ? <p className="text-xs text-slate-500">All active organization members are already assigned.</p> : available.map((m) => (
            <label key={m.id} className="flex cursor-pointer items-center gap-2.5 rounded-lg border border-slate-200 p-2.5 text-xs dark:border-border">
              <input type="checkbox" checked={selected.includes(m.id)} onChange={() => toggle(m.id)} className="h-4 w-4 rounded text-brand" />
              <span>{m.full_name || m.user?.full_name || m.email} ({m.role})</span>
            </label>
          ))}
        </div>
        <footer className="flex justify-end gap-2 border-t border-slate-200 px-6 py-4 dark:border-border">
          <button type="button" onClick={onClose} className="rounded-lg border border-slate-200 px-4 py-2 text-xs font-medium dark:border-border">Cancel</button>
          <button type="button" disabled={selected.length === 0 || isSubmitting} onClick={() => onConfirm(selected)} className="rounded-lg bg-primary text-primary-foreground px-4 py-2 text-xs font-medium text-white disabled:opacity-50">Assign ({selected.length})</button>
        </footer>
      </div>
    </div>
  );
}

export function ManageTargetAccountsDialog({ open, allAccounts = [], currentAccountIds = [], isSubmitting, onClose, onConfirm }) {
  const [selected, setSelected] = useState(currentAccountIds);
  if (!open) return null;
  const toggle = (id) => setSelected((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  return (
    <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-[1px]">
      <div className="w-full max-w-md overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl dark:border-border dark:bg-sidebar">
        <header className="flex items-center justify-between border-b border-slate-200 px-6 py-4 dark:border-border">
          <div className="flex items-center gap-2"><Share2 className="h-4 w-4 text-brand" /><h2 className="text-base font-semibold">Manage Target Accounts</h2></div>
          <button type="button" onClick={onClose} className="rounded p-1 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"><X className="h-4 w-4" /></button>
        </header>
        <div className="max-h-72 space-y-2 overflow-y-auto p-6">
          {allAccounts.map((a) => (
            <label key={a.id} className="flex cursor-pointer items-center justify-between gap-2 rounded-lg border border-slate-200 p-2.5 text-xs dark:border-border">
              <span className="flex items-center gap-2">
                <input type="checkbox" checked={selected.includes(a.id)} onChange={() => toggle(a.id)} className="h-4 w-4 rounded text-brand" />
                <span>{a.platform} · {a.account_name}</span>
              </span>
              <span className="text-[11px] text-slate-400">{a.status}</span>
            </label>
          ))}
        </div>
        <footer className="flex justify-end gap-2 border-t border-slate-200 px-6 py-4 dark:border-border">
          <button type="button" onClick={onClose} className="rounded-lg border border-slate-200 px-4 py-2 text-xs font-medium dark:border-border">Cancel</button>
          <button type="button" disabled={isSubmitting} onClick={() => onConfirm(selected)} className="rounded-lg bg-primary text-primary-foreground px-4 py-2 text-xs font-medium text-white disabled:opacity-50">Save Accounts</button>
        </footer>
      </div>
    </div>
  );
}
