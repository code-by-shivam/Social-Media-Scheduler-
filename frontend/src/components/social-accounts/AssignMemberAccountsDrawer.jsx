import { useEffect, useMemo, useState } from "react";
import { Loader2 } from "lucide-react";
import { toast } from "sonner";
import {
  AccountStatusBadge,
  PLATFORM_META,
  PlatformIcon,
} from "@/components/social-accounts/PlatformBadge";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetFooter,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import { ROLE_LABELS } from "@/constants/organization";
import {
  useMemberSocialAccounts,
  useUpdateMemberSocialAccountsMutation,
} from "@/hooks/useSocialAccounts";
import { getApiErrorMessage } from "@/services/api";

export default function AssignMemberAccountsDrawer({
  open,
  onOpenChange,
  organizationId,
  membershipId,
}) {
  const [selectedIds, setSelectedIds] = useState(() => new Set());
  const { data, isLoading, isError, error } = useMemberSocialAccounts(
    organizationId,
    membershipId,
    open
  );
  const updateMutation = useUpdateMemberSocialAccountsMutation(organizationId, membershipId);

  useEffect(() => {
    if (data?.accounts) {
      setSelectedIds(
        new Set(data.accounts.filter((item) => item.assigned).map((item) => item.account.id))
      );
    }
  }, [data]);

  const groupedAccounts = useMemo(() => {
    const groups = new Map();
    for (const item of data?.accounts || []) {
      const key = item.account.platform;
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(item);
    }
    return Array.from(groups.entries());
  }, [data]);

  const toggleAccount = (item) => {
    if (!item.can_modify || item.is_inherent) return;
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(item.account.id)) {
        next.delete(item.account.id);
      } else {
        next.add(item.account.id);
      }
      return next;
    });
  };

  const handleSave = async () => {
    try {
      await updateMutation.mutateAsync(Array.from(selectedIds));
      toast.success("Member social account assignments saved.");
      onOpenChange(false);
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Failed to update social account assignments."));
    }
  };

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent onClose={() => onOpenChange(false)}>
        <SheetHeader>
          <SheetTitle>Assign Social Accounts</SheetTitle>
          <SheetDescription>
            {data
              ? `Select social accounts accessible to ${data.full_name} (${ROLE_LABELS[data.role] || data.role}).`
              : "Select social accounts for this team member."}
          </SheetDescription>
        </SheetHeader>

        <div className="flex-1 overflow-y-auto px-6 py-4 space-y-5">
          <div className="flex items-center justify-between rounded-md bg-muted/60 px-3 py-2 text-xs text-muted-foreground">
            <span>Selected accounts</span>
            <span className="font-semibold tabular-nums text-foreground">{selectedIds.size}</span>
          </div>

          {isLoading ? (
            <div className="flex items-center justify-center py-10 text-sm text-muted-foreground">
              <Loader2 className="mr-2 h-4 w-4 animate-spin text-brand" />
              Loading social accounts...
            </div>
          ) : isError ? (
            <div className="rounded-lg border border-destructive/30 bg-destructive-bg p-4 text-sm text-destructive-foreground">
              {getApiErrorMessage(error, "Unable to load social accounts for this member.")}
            </div>
          ) : groupedAccounts.length === 0 ? (
            <p className="py-8 text-center text-sm text-muted-foreground">
              No social accounts connected in this organization yet.
            </p>
          ) : (
            groupedAccounts.map(([platform, items]) => (
              <section key={platform} className="space-y-2">
                <div className="flex items-center gap-2">
                  <PlatformIcon platform={platform} className="h-4 w-4" />
                  <h3 className="text-xs font-semibold uppercase tracking-wide text-foreground">
                    {PLATFORM_META[platform]?.label || platform} ({items.length})
                  </h3>
                </div>
                <ul className="divide-y divide-slate-200 rounded-lg border border-slate-200 dark:divide-[#454139] dark:border-border">
                  {items.map((item) => {
                    const checked = item.is_inherent || selectedIds.has(item.account.id);
                    return (
                      <li key={item.account.id}>
                        <label className="flex cursor-pointer items-center justify-between gap-3 px-4 py-3 hover:bg-slate-50 dark:hover:bg-[#292722]">
                          <div className="flex items-center gap-3 min-w-0">
                            <input
                              type="checkbox"
                              checked={checked}
                              disabled={!item.can_modify || item.is_inherent}
                              onChange={() => toggleAccount(item)}
                              className="h-4 w-4 rounded border-slate-300 text-brand focus:ring-[#705B44] dark:focus:ring-[#D0AC80]"
                            />
                            <div className="min-w-0">
                              <p className="truncate text-sm font-medium text-foreground">
                                {item.account.account_name}
                              </p>
                              <p className="truncate text-xs text-muted-foreground">
                                {item.account.username
                                  ? `@${item.account.username}`
                                  : item.account.account_type}
                              </p>
                            </div>
                          </div>
                          <AccountStatusBadge status={item.account.status} />
                        </label>
                      </li>
                    );
                  })}
                </ul>
              </section>
            ))
          )}
        </div>

        <SheetFooter>
          <button
            type="button"
            onClick={() => onOpenChange(false)}
            className="rounded-md border border-border bg-card px-4 py-2 text-xs font-medium text-foreground hover:bg-muted"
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
            <span>Save Assignments</span>
          </button>
        </SheetFooter>
      </SheetContent>
    </Sheet>
  );
}
