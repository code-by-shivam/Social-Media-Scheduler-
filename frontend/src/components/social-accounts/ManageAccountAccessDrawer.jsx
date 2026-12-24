import { useEffect, useMemo, useState } from "react";
import { Loader2, Lock, Search } from "lucide-react";
import { toast } from "sonner";
import { AccountAvatar } from "@/components/social-accounts/PlatformBadge";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetFooter,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import { MEMBER_CLASSIFICATION_LABELS, ROLE_LABELS } from "@/constants/organization";
import {
  useAccountAssignments,
  useUpdateAccountAssignmentsMutation,
} from "@/hooks/useSocialAccounts";
import { getApiErrorMessage } from "@/services/api";

export default function ManageAccountAccessDrawer({
  open,
  onOpenChange,
  organizationId,
  accountId,
}) {
  const [search, setSearch] = useState("");
  const [selectedIds, setSelectedIds] = useState(() => new Set());

  const { data, isLoading } = useAccountAssignments(organizationId, accountId, open);
  const updateMutation = useUpdateAccountAssignmentsMutation(organizationId, accountId);

  useEffect(() => {
    if (data?.members) {
      const next = new Set(
        data.members.filter((m) => m.assigned && !m.is_inherent).map((m) => m.membership_id)
      );
      setSelectedIds(next);
    }
  }, [data]);

  const filteredMembers = useMemo(() => {
    const list = data?.members || [];
    const term = search.trim().toLowerCase();
    if (!term) return list;
    return list.filter(
      (m) =>
        m.full_name.toLowerCase().includes(term) ||
        m.email.toLowerCase().includes(term) ||
        (m.role || "").toLowerCase().includes(term)
    );
  }, [data, search]);

  const toggleMember = (member) => {
    if (!member.can_modify || member.is_inherent) return;
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(member.membership_id)) {
        next.delete(member.membership_id);
      } else {
        next.add(member.membership_id);
      }
      return next;
    });
  };

  const handleSave = async () => {
    try {
      await updateMutation.mutateAsync(Array.from(selectedIds));
      toast.success("Account access updated.");
      onOpenChange(false);
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Failed to update account access."));
    }
  };

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent onClose={() => onOpenChange(false)}>
        <SheetHeader>
          <SheetTitle>Manage Account Access</SheetTitle>
          <SheetDescription>
            Control which team members can view and work with this social account.
          </SheetDescription>
        </SheetHeader>

        <div className="flex-1 overflow-y-auto px-6 py-4 space-y-4">
          {data?.account && (
            <div className="flex items-center gap-3 rounded-lg border border-border bg-muted/60 p-3 ">
              <AccountAvatar account={data.account} />
              <div className="min-w-0">
                <p className="truncate text-sm font-semibold text-foreground">
                  {data.account.account_name}
                </p>
                <p className="truncate text-xs text-muted-foreground">
                  {data.account.username ? `@${data.account.username}` : data.account.account_type}
                </p>
              </div>
            </div>
          )}

          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search team members..."
              className="w-full rounded-md border border-slate-200 bg-white py-2 pl-9 pr-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-ring focus:outline-none dark:border-border dark:bg-[#24231F] dark:text-slate-100"
            />
          </div>

          {isLoading ? (
            <div className="flex items-center justify-center py-10 text-sm text-slate-500">
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              Loading team members...
            </div>
          ) : filteredMembers.length === 0 ? (
            <p className="py-8 text-center text-sm text-muted-foreground">
              No matching team members found.
            </p>
          ) : (
            <ul className="divide-y divide-slate-200 rounded-lg border border-slate-200 dark:divide-[#454139] dark:border-border">
              {filteredMembers.map((member) => {
                const checked = member.is_inherent || selectedIds.has(member.membership_id);
                return (
                  <li key={member.membership_id}>
                    <label
                      className={`flex items-center justify-between gap-3 px-4 py-3 ${
                        member.can_modify
                          ? "cursor-pointer hover:bg-slate-50 dark:hover:bg-[#292722]"
                          : "cursor-not-allowed opacity-80"
                      }`}
                    >
                      <div className="flex items-center gap-3 min-w-0">
                        <input
                          type="checkbox"
                          checked={checked}
                          disabled={!member.can_modify || member.is_inherent}
                          onChange={() => toggleMember(member)}
                          className="h-4 w-4 rounded border-slate-300 text-brand focus:ring-[#705B44] dark:focus:ring-[#D0AC80]"
                        />
                        <div className="min-w-0">
                          <p className="truncate text-sm font-medium text-foreground">
                            {member.full_name}
                          </p>
                          <p className="truncate text-xs text-muted-foreground">
                            {member.email}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-center gap-1.5 shrink-0">
                        <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700 dark:bg-secondary dark:text-slate-300">
                          {ROLE_LABELS[member.role] || member.role}
                        </span>
                        {member.member_type && (
                          <span className="hidden sm:inline rounded bg-accent px-2 py-0.5 text-[11px] font-medium text-accent-foreground">
                            {MEMBER_CLASSIFICATION_LABELS[member.member_type] || member.member_type}
                          </span>
                        )}
                        {member.is_inherent && (
                          <span
                            title="Owner access is inherent"
                            className="inline-flex items-center gap-1 text-[11px] text-slate-500"
                          >
                            <Lock className="h-3 w-3" />
                            Inherent
                          </span>
                        )}
                      </div>
                    </label>
                  </li>
                );
              })}
            </ul>
          )}
        </div>

        <SheetFooter>
          <button
            type="button"
            onClick={() => onOpenChange(false)}
            className="rounded-md border border-slate-200 bg-white px-4 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:bg-secondary dark:text-slate-200"
          >
            Cancel
          </button>
          <button
            type="button"
            disabled={updateMutation.isPending || isLoading}
            onClick={handleSave}
            className="inline-flex items-center gap-1.5 rounded-md bg-primary px-4 py-2 text-xs font-medium text-primary-foreground hover:bg-primary-hover disabled:opacity-60"
          >
            {updateMutation.isPending && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
            <span>Save Changes</span>
          </button>
        </SheetFooter>
      </SheetContent>
    </Sheet>
  );
}
