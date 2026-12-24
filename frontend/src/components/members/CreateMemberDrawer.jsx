import { useEffect, useMemo, useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import {
  ChevronDown,
  ChevronUp,
  KeyRound,
  Loader2,
  UserPlus,
} from "lucide-react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";
import { z } from "zod";
import PasswordInput from "@/components/auth/PasswordInput";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetFooter,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import { MEMBER_CLASSIFICATIONS } from "@/constants/organization";
import { useCreateMemberMutation } from "@/hooks/useOrganizations";
import {
  useHasPermission,
  useMyEffectivePermissions,
  usePermissionCatalog,
  usePermissionTemplates,
} from "@/hooks/usePermissions";
import { getApiErrorMessage } from "@/services/api";

const createMemberSchema = z
  .object({
    full_name: z
      .string()
      .trim()
      .min(2, "Full name must be at least 2 characters.")
      .max(120, "Full name must not exceed 120 characters."),
    email: z.string().trim().email("Please enter a valid email address."),
    password: z
      .string()
      .min(8, "Password must be at least 8 characters.")
      .max(128)
      .regex(/[A-Z]/, "Must include an uppercase letter.")
      .regex(/[a-z]/, "Must include a lowercase letter.")
      .regex(/\d/, "Must include a digit.")
      .regex(/[^A-Za-z0-9]/, "Must include a special character.")
      .or(z.literal("")),
    confirm_password: z.string().optional(),
    role: z.enum(["ADMIN", "MEMBER"]),
    member_type: z
      .enum(["", "CONTENT_CREATOR", "MARKETING_TEAM", "BUSINESS_USER"])
      .optional(),
  })
  .refine(
    (data) => {
      if (!data.password && !data.confirm_password) return true;
      return data.password === data.confirm_password;
    },
    {
      message: "Passwords do not match.",
      path: ["confirm_password"],
    }
  );

export default function CreateMemberDrawer({
  organizationId,
  open,
  onOpenChange,
}) {
  const { data: myPerms } = useMyEffectivePermissions(organizationId);
  const { allowed: canManagePerms } = useHasPermission(
    organizationId,
    "members.permissions.manage"
  );
  const isOwner = Boolean(myPerms?.is_owner || myPerms?.role === "OWNER");
  const canCustomizePermissions = isOwner || canManagePerms;

  const { data: catalogData } = usePermissionCatalog(open);
  const { data: templates = [] } = usePermissionTemplates({}, open);
  const createMutation = useCreateMemberMutation(organizationId);

  const [selectedTemplateId, setSelectedTemplateId] = useState("");
  const [selectedPermissionKeys, setSelectedPermissionKeys] = useState([]);
  const [showCustomPerms, setShowCustomPerms] = useState(false);
  const [hasCustomizedPerms, setHasCustomizedPerms] = useState(false);

  const {
    register,
    handleSubmit,
    watch,
    reset,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(createMemberSchema),
    defaultValues: {
      full_name: "",
      email: "",
      password: "",
      confirm_password: "",
      role: "MEMBER",
      member_type: "",
    },
  });

  const watchedRole = watch("role");
  const watchedMemberType = watch("member_type");

  const myPermSet = useMemo(
    () => new Set(myPerms?.permissions || []),
    [myPerms]
  );

  const delegablePermissions = useMemo(() => {
    const perms = catalogData?.permissions || [];
    return perms.filter((p) => {
      if (!p.is_delegable || p.is_owner_only) return false;
      if (!p.applicable_roles.includes(watchedRole)) return false;
      if (!isOwner && !myPermSet.has(p.permission_key)) return false;
      return true;
    });
  }, [catalogData, watchedRole, isOwner, myPermSet]);

  const delegableSet = useMemo(
    () => new Set(delegablePermissions.map((p) => p.permission_key)),
    [delegablePermissions]
  );

  const matchingTemplates = useMemo(
    () => templates.filter((t) => t.applicable_role === watchedRole),
    [templates, watchedRole]
  );

  useEffect(() => {
    if (!templates.length) return;
    let autoTemplate = null;
    if (watchedRole === "ADMIN") {
      autoTemplate = templates.find((t) => t.slug === "admin");
    } else if (watchedMemberType) {
      autoTemplate = templates.find(
        (t) =>
          t.applicable_role === "MEMBER" &&
          t.applicable_member_type === watchedMemberType
      );
    }
    if (autoTemplate) {
      setSelectedTemplateId(autoTemplate.id);
      setSelectedPermissionKeys(
        autoTemplate.permission_keys.filter((k) => delegableSet.has(k))
      );
    } else {
      setSelectedTemplateId("");
      setSelectedPermissionKeys(
        ["organization.view", "audit.self.view"].filter((k) =>
          delegableSet.has(k)
        )
      );
    }
    setHasCustomizedPerms(false);
  }, [watchedRole, watchedMemberType, templates, delegableSet]);

  const handleTemplateSelect = (templateId) => {
    setSelectedTemplateId(templateId);
    setHasCustomizedPerms(true);
    if (!templateId) {
      setSelectedPermissionKeys([]);
      return;
    }
    const tmpl = templates.find((t) => t.id === templateId);
    if (tmpl) {
      setSelectedPermissionKeys(
        tmpl.permission_keys.filter((k) => delegableSet.has(k))
      );
    }
  };

  const handleTogglePerm = (key) => {
    setHasCustomizedPerms(true);
    setSelectedPermissionKeys((prev) =>
      prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key]
    );
  };

  const onSubmit = async (values) => {
    try {
      const payload = {
        full_name: values.full_name.trim(),
        email: values.email.trim(),
        role: isOwner ? values.role : "MEMBER",
        member_type: values.member_type || null,
        ...(values.password
          ? {
              password: values.password,
              confirm_password: values.confirm_password,
            }
          : {}),
      };
      if (canCustomizePermissions && hasCustomizedPerms) {
        payload.template_id = selectedTemplateId || null;
        payload.permission_keys = selectedPermissionKeys;
      }
      await createMutation.mutateAsync(payload);
      toast.success("User provisioned and added to workspace.");
      reset();
      setHasCustomizedPerms(false);
      onOpenChange(false);
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Unable to provision user."));
    }
  };

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent onClose={() => onOpenChange(false)}>
        <SheetHeader>
          <SheetTitle>Create User</SheetTitle>
          <SheetDescription>
            Provision a new user account with email and password, or add an existing SocialPilot
            user directly to this workspace.
          </SheetDescription>
        </SheetHeader>

        <form
          id="create-member-form"
          onSubmit={handleSubmit(onSubmit)}
          noValidate
          className="flex-1 space-y-4 overflow-y-auto px-6 py-5"
        >
          <div className="space-y-1.5">
            <label
              htmlFor="provision_full_name"
              className="block text-xs font-medium text-foreground"
            >
              Full name
            </label>
            <input
              id="provision_full_name"
              type="text"
              placeholder="Jane Creator"
              className="w-full rounded-lg border border-input bg-input-bg px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground focus:border-ring focus:outline-2 focus:outline-ring"
              {...register("full_name")}
            />
            {errors.full_name && (
              <p role="alert" className="text-xs text-destructive">
                {errors.full_name.message}
              </p>
            )}
          </div>

          <div className="space-y-1.5">
            <label
              htmlFor="provision_email"
              className="block text-xs font-medium text-foreground"
            >
              Email address
            </label>
            <input
              id="provision_email"
              type="email"
              placeholder="teammate@company.com"
              className="w-full rounded-lg border border-input bg-input-bg px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground focus:border-ring focus:outline-2 focus:outline-ring"
              {...register("email")}
            />
            {errors.email && (
              <p role="alert" className="text-xs text-destructive">
                {errors.email.message}
              </p>
            )}
          </div>

          <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
            <PasswordInput
              id="provision_password"
              label="Password (for new users)"
              autoComplete="new-password"
              placeholder="Strong password"
              error={errors.password?.message}
              registerProps={register("password")}
            />

            <PasswordInput
              id="provision_confirm_password"
              label="Confirm password"
              autoComplete="new-password"
              placeholder="Repeat password"
              error={errors.confirm_password?.message}
              registerProps={register("confirm_password")}
            />
          </div>

          <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
            <div className="space-y-1.5">
              <label
                htmlFor="provision_role"
                className="block text-xs font-medium text-foreground"
              >
                Authorization role
              </label>
              <select
                id="provision_role"
                className="w-full rounded-lg border border-input bg-input-bg px-3 py-2 text-sm text-foreground focus:border-ring focus:outline-2 focus:outline-ring"
                {...register("role")}
              >
                <option value="MEMBER">Member</option>
                {isOwner && <option value="ADMIN">Admin</option>}
              </select>
            </div>

            <div className="space-y-1.5">
              <label
                htmlFor="provision_member_type"
                className="block text-xs font-medium text-foreground"
              >
                Classification
              </label>
              <select
                id="provision_member_type"
                className="w-full rounded-lg border border-input bg-input-bg px-3 py-2 text-sm text-foreground focus:border-ring focus:outline-2 focus:outline-ring"
                {...register("member_type")}
              >
                {MEMBER_CLASSIFICATIONS.map((c) => (
                  <option key={c.value} value={c.value}>
                    {c.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {canCustomizePermissions && delegablePermissions.length > 0 && (
            <div className="rounded-lg border border-border bg-muted/50 p-3.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2 text-xs">
                  <KeyRound className="h-4 w-4 text-brand" />
                  <span className="font-semibold text-foreground">
                    Initial Permissions ({selectedPermissionKeys.length})
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  <select
                    aria-label="Permission template"
                    value={selectedTemplateId}
                    onChange={(e) => handleTemplateSelect(e.target.value)}
                    className="rounded-md border border-input bg-input-bg px-2.5 py-1 text-xs text-foreground"
                  >
                    <option value="">Custom / Baseline</option>
                    {matchingTemplates.map((t) => (
                      <option key={t.id} value={t.id}>
                        {t.name}
                      </option>
                    ))}
                  </select>
                  <button
                    type="button"
                    onClick={() => setShowCustomPerms((v) => !v)}
                    className="inline-flex items-center gap-1 rounded-md border border-border bg-card px-2.5 py-1 text-xs font-medium text-foreground hover:bg-muted"
                  >
                    <span>{showCustomPerms ? "Hide" : "Customize"}</span>
                    {showCustomPerms ? (
                      <ChevronUp className="h-3.5 w-3.5" />
                    ) : (
                      <ChevronDown className="h-3.5 w-3.5" />
                    )}
                  </button>
                </div>
              </div>

              {showCustomPerms && (
                <div className="mt-3 grid grid-cols-1 gap-2 border-t border-border pt-3 sm:grid-cols-2">
                  {delegablePermissions.map((perm) => (
                    <label
                      key={perm.permission_key}
                      className="flex cursor-pointer items-start gap-2 rounded-md border border-border bg-card p-2 text-xs shadow-2xs"
                    >
                      <input
                        type="checkbox"
                        checked={selectedPermissionKeys.includes(perm.permission_key)}
                        onChange={() => handleTogglePerm(perm.permission_key)}
                        className="mt-0.5 h-3.5 w-3.5 rounded border-input text-brand"
                      />
                      <div>
                        <p className="font-medium text-foreground">{perm.display_name}</p>
                        <p className="text-[10px] text-muted-foreground">{perm.category}</p>
                      </div>
                    </label>
                  ))}
                </div>
              )}
            </div>
          )}
        </form>

        <SheetFooter>
          <button
            type="button"
            onClick={() => onOpenChange(false)}
            className="rounded-lg border border-border bg-card px-3.5 py-2 text-xs font-medium text-foreground hover:bg-muted"
          >
            Cancel
          </button>
          <button
            type="submit"
            form="create-member-form"
            disabled={createMutation.isPending}
            className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-xs font-medium text-primary-foreground shadow-xs hover:bg-primary-hover disabled:opacity-50"
          >
            {createMutation.isPending ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <UserPlus className="h-3.5 w-3.5" />
            )}
            <span>Create User</span>
          </button>
        </SheetFooter>
      </SheetContent>
    </Sheet>
  );
}
