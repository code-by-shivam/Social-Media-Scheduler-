import { useEffect, useMemo, useState } from "react";
import { CheckCircle2, Crown, Loader2, Lock, RotateCcw, Shield, Sparkles } from "lucide-react";
import { toast } from "sonner";
import ConfirmDialog from "@/components/ui/confirm-dialog";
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
  useMemberPermissions,
  usePermissionCatalog,
  usePermissionTemplates,
  useUpdateMemberPermissionsMutation,
} from "@/hooks/usePermissions";
import { getApiErrorMessage } from "@/services/api";

const CATEGORY_ORDER = [
  "User Management",
  "Organization Management",
  "Social Accounts",
  "Content Management",
  "Campaign Management",
  "Media Management",
  "Analytics and Reports",
  "Notifications",
  "Audit Logs",
];

function getInitials(name = "") {
  return name
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join("") || "?";
}

export default function PermissionDrawer({
  organizationId,
  membershipId,
  open,
  onOpenChange,
}) {
  const { data: catalogData, isLoading: catalogLoading } = usePermissionCatalog(open);
  const { data: templates = [] } = usePermissionTemplates({}, open);
  const {
    data: memberPermData,
    isLoading: memberLoading,
    isError: memberError,
    error: memberErrorObj,
  } = useMemberPermissions(organizationId, membershipId, Boolean(open && membershipId));

  const updateMutation = useUpdateMemberPermissionsMutation(organizationId);

  const [selectedKeys, setSelectedKeys] = useState([]);
  const [selectedTemplateId, setSelectedTemplateId] = useState("");
  const [confirmOpen, setConfirmOpen] = useState(false);

  useEffect(() => {
    if (memberPermData?.permissions) {
      setSelectedKeys(memberPermData.permissions);
      setSelectedTemplateId("");
    }
  }, [memberPermData]);

  const delegableSet = useMemo(
    () => new Set(memberPermData?.delegable_permissions || []),
    [memberPermData]
  );
  const initialSet = useMemo(
    () => new Set(memberPermData?.permissions || []),
    [memberPermData]
  );
  const selectedSet = useMemo(() => new Set(selectedKeys), [selectedKeys]);

  const hasChanges = useMemo(() => {
    if (selectedSet.size !== initialSet.size) return true;
    for (const k of selectedSet) {
      if (!initialSet.has(k)) return true;
    }
    return false;
  }, [selectedSet, initialSet]);

  const applicableTemplates = useMemo(() => {
    if (!memberPermData) return [];
    return templates.filter((t) => t.applicable_role === memberPermData.role);
  }, [templates, memberPermData]);

  const groupedPermissions = useMemo(() => {
    const perms = catalogData?.permissions || [];
    const groups = new Map();
    for (const cat of CATEGORY_ORDER) {
      groups.set(cat, []);
    }
    for (const perm of perms) {
      if (
        memberPermData &&
        !memberPermData.is_owner &&
        !memberPermData.editable &&
        !initialSet.has(perm.permission_key)
      ) {
        continue;
      }
      if (
        memberPermData &&
        !memberPermData.is_owner &&
        !delegableSet.has(perm.permission_key) &&
        !initialSet.has(perm.permission_key)
      ) {
        continue;
      }
      if (!groups.has(perm.category)) {
        groups.set(perm.category, []);
      }
      groups.get(perm.category).push(perm);
    }
    return Array.from(groups.entries()).filter(([, items]) => items.length > 0);
  }, [catalogData, memberPermData, delegableSet, initialSet]);

  const handleTogglePermission = (key) => {
    if (!memberPermData?.editable || !delegableSet.has(key)) return;
    setSelectedKeys((prev) =>
      prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key]
    );
  };

  const handleSelectAllCategory = (permsInCategory) => {
    if (!memberPermData?.editable) return;
    const delegableInCategory = permsInCategory
      .map((p) => p.permission_key)
      .filter((k) => delegableSet.has(k));
    setSelectedKeys((prev) => Array.from(new Set([...prev, ...delegableInCategory])));
  };

  const handleDeselectAllCategory = (permsInCategory) => {
    if (!memberPermData?.editable) return;
    const delegableInCategory = new Set(
      permsInCategory
        .map((p) => p.permission_key)
        .filter((k) => delegableSet.has(k))
    );
    setSelectedKeys((prev) => prev.filter((k) => !delegableInCategory.has(k)));
  };

  const handleApplyTemplate = (templateId) => {
    setSelectedTemplateId(templateId);
    if (!templateId) return;
    const tmpl = templates.find((t) => t.id === templateId);
    if (!tmpl) return;
    const allowedFromTemplate = tmpl.permission_keys.filter((k) => delegableSet.has(k));
    const skippedCount = tmpl.permission_keys.length - allowedFromTemplate.length;
    setSelectedKeys(allowedFromTemplate);
    if (skippedCount > 0) {
      toast.info(
        `Applied ${allowedFromTemplate.length} permissions from template (${skippedCount} outside your delegation scope were excluded).`
      );
    } else {
      toast.success(`Applied "${tmpl.name}" template.`);
    }
  };

  const handleReset = () => {
    if (memberPermData?.permissions) {
      setSelectedKeys(memberPermData.permissions);
      setSelectedTemplateId("");
    }
  };

  const handleSaveConfirmed = async () => {
    try {
      await updateMutation.mutateAsync({
        membershipId,
        payload: {
          permission_keys: selectedKeys,
          template_id: selectedTemplateId || null,
        },
      });
      setConfirmOpen(false);
      toast.success("Member permissions updated.");
      onOpenChange(false);
    } catch (err) {
      setConfirmOpen(false);
      toast.error(getApiErrorMessage(err, "Failed to update permissions."));
    }
  };

  const isLoading = catalogLoading || memberLoading;

  return (
    <>
      <Sheet open={open} onOpenChange={onOpenChange}>
        <SheetContent onClose={() => onOpenChange(false)}>
          <SheetHeader>
            <SheetTitle>Permission Management</SheetTitle>
            <SheetDescription>
              Review and customize explicit workspace permissions for this membership.
            </SheetDescription>
          </SheetHeader>

          <div className="flex-1 overflow-y-auto px-6 py-5">
            {isLoading ? (
              <div className="flex items-center gap-2.5 text-sm text-muted-foreground">
                <Loader2 className="h-4 w-4 animate-spin text-brand" />
                <span>Loading permissions...</span>
              </div>
            ) : memberError ? (
              <div className="rounded-xl border border-destructive/30 bg-destructive-bg p-4 text-sm text-destructive-foreground">
                {getApiErrorMessage(memberErrorObj, "Unable to load member permissions.")}
              </div>
            ) : memberPermData ? (
              <div className="space-y-6">
                {/* Member Header Card */}
                <div className="flex items-center justify-between gap-3 rounded-xl border border-border bg-muted/60 p-4">
                  <div className="flex items-center gap-3">
                    <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-primary text-sm font-semibold text-primary-foreground">
                      {getInitials(memberPermData.full_name)}
                    </div>
                    <div>
                      <p className="text-sm font-semibold text-foreground">
                        {memberPermData.full_name}
                      </p>
                      <p className="text-xs text-muted-foreground">{memberPermData.email}</p>
                      <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
                        <span className="rounded bg-accent px-2 py-0.5 text-[11px] font-semibold text-brand">
                          {ROLE_LABELS[memberPermData.role] || memberPermData.role}
                        </span>
                        {memberPermData.member_type && (
                          <span className="rounded bg-secondary px-2 py-0.5 text-[11px] font-medium text-secondary-foreground">
                            {MEMBER_CLASSIFICATION_LABELS[memberPermData.member_type]}
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="text-xs text-muted-foreground">Selected</p>
                    <p className="text-lg font-bold text-foreground">{selectedKeys.length}</p>
                  </div>
                </div>

                {/* Owner Read-Only Summary */}
                {memberPermData.is_owner ? (
                  <div className="rounded-xl border border-brand/30 bg-accent/70 p-4">
                    <div className="flex items-start gap-3">
                      <Crown className="mt-0.5 h-5 w-5 shrink-0 text-brand" />
                      <div>
                        <p className="text-sm font-semibold text-foreground">
                          Inherent Owner Authority
                        </p>
                        <p className="mt-1 text-xs text-muted-foreground">
                          Organization Owners hold complete authority across all current and
                          upcoming workspace capabilities while their membership remains active.
                          Owner permissions cannot be restricted or delegated away.
                        </p>
                      </div>
                    </div>
                  </div>
                ) : (
                  <>
                    {/* Template Selector */}
                    {memberPermData.editable && applicableTemplates.length > 0 && (
                      <div className="space-y-1.5">
                        <label
                          htmlFor="permission-template-select"
                          className="block text-xs font-semibold text-foreground"
                        >
                          Apply Default Permission Template
                        </label>
                        <select
                          id="permission-template-select"
                          value={selectedTemplateId}
                          onChange={(e) => handleApplyTemplate(e.target.value)}
                          className="w-full rounded-lg border border-input bg-input-bg px-3 py-2 text-sm text-foreground focus:border-ring focus:outline-2 focus:outline-ring"
                        >
                          <option value="">Select a template to prefill permissions...</option>
                          {applicableTemplates.map((tmpl) => (
                            <option key={tmpl.id} value={tmpl.id}>
                              {tmpl.name} ({tmpl.permission_keys.length} permissions)
                            </option>
                          ))}
                        </select>
                        <p className="text-[11px] text-muted-foreground">
                          Templates prefill suggested permissions. You can customize individual
                          checkboxes before saving.
                        </p>
                      </div>
                    )}

                    {!memberPermData.editable && (
                      <div className="flex items-center gap-2 rounded-lg border border-border bg-muted/60 px-3.5 py-2.5 text-xs text-muted-foreground">
                        <Lock className="h-4 w-4 shrink-0 text-muted-foreground" />
                        <span>Read-only view. You do not have permission to edit these rights.</span>
                      </div>
                    )}
                  </>
                )}

                {/* Categorized Permission Checkboxes */}
                <div className="space-y-5">
                  {groupedPermissions.map(([category, perms]) => {
                    const categoryDelegable = perms.filter((p) =>
                      delegableSet.has(p.permission_key)
                    );
                    return (
                      <div
                        key={category}
                        className="rounded-xl border border-border bg-card p-4 text-card-foreground shadow-2xs"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border pb-2.5">
                          <div className="flex items-center gap-2">
                            <Shield className="h-4 w-4 text-brand" />
                            <h3 className="text-xs font-semibold uppercase tracking-wider text-foreground">
                              {category}
                            </h3>
                          </div>
                          {memberPermData.editable && categoryDelegable.length > 0 && (
                            <div className="flex items-center gap-2 text-[11px]">
                              <button
                                type="button"
                                onClick={() => handleSelectAllCategory(perms)}
                                className="font-medium text-brand hover:underline"
                              >
                                Select all
                              </button>
                              <span className="text-border">|</span>
                              <button
                                type="button"
                                onClick={() => handleDeselectAllCategory(perms)}
                                className="font-medium text-muted-foreground hover:text-foreground hover:underline"
                              >
                                Deselect all
                              </button>
                            </div>
                          )}
                        </div>

                        <div className="mt-3 space-y-2.5">
                          {perms.map((perm) => {
                            const checked = memberPermData.is_owner
                              ? true
                              : selectedSet.has(perm.permission_key);
                            const canToggle =
                              memberPermData.editable && delegableSet.has(perm.permission_key);

                            return (
                              <label
                                key={perm.permission_key}
                                className={`flex items-start gap-3 rounded-lg p-2 transition-colors ${
                                  canToggle
                                    ? "cursor-pointer hover:bg-muted/60"
                                    : "cursor-default opacity-85"
                                }`}
                              >
                                <input
                                  type="checkbox"
                                  checked={checked}
                                  disabled={!canToggle}
                                  onChange={() => handleTogglePermission(perm.permission_key)}
                                  className="mt-0.5 h-4 w-4 rounded border-input text-brand focus:ring-ring disabled:opacity-60"
                                />
                                <div className="flex-1">
                                  <div className="flex flex-wrap items-center gap-1.5">
                                    <span className="text-xs font-medium text-foreground">
                                      {perm.display_name}
                                    </span>
                                    {perm.is_future && (
                                      <span className="inline-flex items-center gap-0.5 rounded bg-violet-50 px-1.5 py-0.5 text-[10px] font-medium text-violet-700 dark:bg-violet-950/60 dark:text-violet-300">
                                        <Sparkles className="h-2.5 w-2.5" />
                                        Upcoming
                                      </span>
                                    )}
                                    {perm.is_owner_only && (
                                      <span className="rounded bg-warning-bg px-1.5 py-0.5 text-[10px] font-medium text-warning-foreground">
                                        Owner Only
                                      </span>
                                    )}
                                  </div>
                                  <p className="mt-0.5 text-[11px] text-muted-foreground">
                                    {perm.description}
                                  </p>
                                </div>
                              </label>
                            );
                          })}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            ) : null}
          </div>

          <SheetFooter>
            {memberPermData?.editable && (
              <button
                type="button"
                onClick={handleReset}
                disabled={!hasChanges || updateMutation.isPending}
                className="mr-auto inline-flex items-center gap-1.5 rounded-lg border border-border bg-card px-3 py-2 text-xs font-medium text-foreground hover:bg-muted disabled:opacity-50"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                <span>Reset</span>
              </button>
            )}
            <button
              type="button"
              onClick={() => onOpenChange(false)}
              className="rounded-lg border border-border bg-card px-3.5 py-2 text-xs font-medium text-foreground hover:bg-muted"
            >
              Cancel
            </button>
            {memberPermData?.editable && (
              <button
                type="button"
                onClick={() => setConfirmOpen(true)}
                disabled={!hasChanges || updateMutation.isPending}
                className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-xs font-medium text-primary-foreground shadow-xs hover:bg-primary-hover disabled:opacity-50"
              >
                <CheckCircle2 className="h-3.5 w-3.5" />
                <span>Save Permissions</span>
              </button>
            )}
          </SheetFooter>
        </SheetContent>
      </Sheet>

      <ConfirmDialog
        open={confirmOpen}
        title="Confirm Permission Update"
        description={`Save ${selectedKeys.length} explicit permissions for ${
          memberPermData?.full_name || "this member"
        }? Changes take effect immediately and are recorded in the organization audit log.`}
        confirmLabel="Save Permissions"
        isPending={updateMutation.isPending}
        onConfirm={handleSaveConfirmed}
        onCancel={() => setConfirmOpen(false)}
      />
    </>
  );
}
