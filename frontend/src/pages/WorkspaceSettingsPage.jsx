import { useEffect } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { AlertCircle, Loader2, Save } from "lucide-react";
import { Controller, useForm } from "react-hook-form";
import { useParams } from "react-router-dom";
import { toast } from "sonner";
import { z } from "zod";
import OrganizationLogoUpload from "@/components/common/OrganizationLogoUpload";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import WorkspaceShell from "@/components/workspace/WorkspaceShell";
import {
  ORGANIZATION_TYPES,
  ORGANIZATION_TYPE_VALUES,
  getTimezoneOptions,
} from "@/constants/organization";
import {
  useAuthenticatedLogoUrl,
  useOrganization,
  useRemoveOrganizationLogoMutation,
  useUpdateOrganizationMutation,
  useUploadOrganizationLogoMutation,
} from "@/hooks/useOrganizations";
import { useHasPermission } from "@/hooks/usePermissions";
import { getApiErrorMessage } from "@/services/api";

const settingsSchema = z.object({
  name: z.string().trim().min(2, "Organization name must be at least 2 characters.").max(120),
  organization_type: z.enum(ORGANIZATION_TYPE_VALUES),
  industry: z.string().trim().max(120).optional(),
  timezone: z.string().trim().min(1, "Timezone is required."),
  description: z.string().trim().max(1000).optional(),
  website_url: z.string().trim().max(512).optional(),
  status: z.enum(["ACTIVE", "ARCHIVED"]),
});

export default function WorkspaceSettingsPage() {
  const { organizationId } = useParams();
  const { data: organization } = useOrganization(organizationId);
  const { allowed: canManageWorkspace } = useHasPermission(organizationId, "organization.update");
  const updateMutation = useUpdateOrganizationMutation(organizationId);
  const uploadLogoMutation = useUploadOrganizationLogoMutation(organizationId);
  const removeLogoMutation = useRemoveOrganizationLogoMutation(organizationId);
  const existingLogoUrl = useAuthenticatedLogoUrl(organization?.id, organization?.logo_url);
  const timezoneOptions = getTimezoneOptions();

  const {
    register,
    control,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(settingsSchema),
    defaultValues: {
      name: "",
      organization_type: "MARKETING_AGENCY",
      industry: "",
      timezone: "UTC",
      description: "",
      website_url: "",
      status: "ACTIVE",
    },
  });

  useEffect(() => {
    if (organization) {
      reset({
        name: organization.name || "",
        organization_type: organization.organization_type || "MARKETING_AGENCY",
        industry: organization.industry || "",
        timezone: organization.timezone || "UTC",
        description: organization.description || "",
        website_url: organization.website_url || "",
        status: organization.status || "ACTIVE",
      });
    }
  }, [organization, reset]);

  const serverError = updateMutation.isError
    ? getApiErrorMessage(updateMutation.error, "Unable to update organization settings.")
    : null;

  const handleLogoUpload = async (file) => {
    try {
      await uploadLogoMutation.mutateAsync(file);
      toast.success("Organization logo updated.");
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Unable to upload organization logo."));
    }
  };

  const handleLogoRemove = async () => {
    try {
      await removeLogoMutation.mutateAsync();
      toast.success("Organization logo removed.");
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Unable to remove organization logo."));
    }
  };

  const onSubmit = async (values) => {
    try {
      await updateMutation.mutateAsync({
        name: values.name,
        organization_type: values.organization_type,
        industry: values.industry?.trim() || null,
        timezone: values.timezone,
        description: values.description?.trim() || null,
        website_url: values.website_url?.trim() || null,
        status: values.status,
      });
      toast.success("Organization settings updated.");
    } catch {
      // Displayed inline
    }
  };

  return (
    <WorkspaceShell organizationId={organizationId}>
      {({ organization: org }) => {
        if (!org) return null;
        const isOwner = org.current_role === "OWNER";
        if (!isOwner && !canManageWorkspace) {
          return (
            <div className="rounded-xl border border-warning/30 bg-warning-bg p-6 text-sm text-warning-foreground">
              You do not have the <code>organization.update</code> permission to modify workspace settings.
            </div>
          );
        }

        return (
          <div className="mx-auto max-w-2xl rounded-xl border border-border bg-card p-6 text-card-foreground shadow-xs">
            <h1 className="font-heading text-xl font-semibold text-foreground">Organization Settings</h1>
            <p className="mt-1 text-sm text-muted-foreground">
              Manage profile details, logo, timezone, and archive status for {org.name}.
            </p>

            {serverError && (
              <div
                role="alert"
                className="mt-4 flex items-start gap-2.5 rounded-lg border border-destructive/30 bg-destructive-bg px-3.5 py-3 text-sm text-destructive-foreground"
              >
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{serverError}</span>
              </div>
            )}

            <form onSubmit={handleSubmit(onSubmit)} noValidate className="mt-5 space-y-4">
              <OrganizationLogoUpload
                existingPreviewUrl={existingLogoUrl}
                onFileChange={handleLogoUpload}
                onRemove={handleLogoRemove}
                disabled={uploadLogoMutation.isPending || removeLogoMutation.isPending}
              />

              <div className="space-y-1.5">
                <label htmlFor="settings_name" className="block text-sm font-medium text-foreground">
                  Organization name
                </label>
                <input
                  id="settings_name"
                  type="text"
                  className="w-full rounded-lg border border-input bg-input-bg px-3.5 py-2.5 text-sm text-foreground focus:border-ring focus:outline-2 focus:outline-ring"
                  {...register("name")}
                />
                {errors.name && (
                  <p role="alert" className="text-xs text-destructive">
                    {errors.name.message}
                  </p>
                )}
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <label
                    htmlFor="settings_type"
                    className="block text-sm font-medium text-foreground"
                  >
                    Organization type
                  </label>
                  <Controller
                    name="organization_type"
                    control={control}
                    render={({ field }) => (
                      <Select value={field.value} onValueChange={field.onChange}>
                        <SelectTrigger id="settings_type" aria-label="Organization type">
                          <SelectValue placeholder="Select organization type" />
                        </SelectTrigger>
                        <SelectContent>
                          {ORGANIZATION_TYPES.map((t) => (
                            <SelectItem key={t.value} value={t.value}>
                              {t.label}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    )}
                  />
                </div>

                <div className="space-y-1.5">
                  <label
                    htmlFor="settings_timezone"
                    className="block text-sm font-medium text-foreground"
                  >
                    Timezone
                  </label>
                  <select
                    id="settings_timezone"
                    className="h-10 w-full rounded-lg border border-input bg-input-bg px-3 py-2 text-sm text-foreground focus:border-ring focus:outline-2 focus:outline-ring"
                    {...register("timezone")}
                  >
                    {timezoneOptions.map((tz) => (
                      <option key={tz} value={tz}>
                        {tz}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <label
                    htmlFor="settings_industry"
                    className="block text-sm font-medium text-foreground"
                  >
                    Industry
                  </label>
                  <input
                    id="settings_industry"
                    type="text"
                    className="w-full rounded-lg border border-input bg-input-bg px-3.5 py-2.5 text-sm text-foreground focus:border-ring focus:outline-2 focus:outline-ring"
                    {...register("industry")}
                  />
                </div>

                {isOwner && (
                  <div className="space-y-1.5">
                    <label
                      htmlFor="settings_status"
                      className="block text-sm font-medium text-foreground"
                    >
                      Organization status
                    </label>
                    <select
                      id="settings_status"
                      className="h-10 w-full rounded-lg border border-input bg-input-bg px-3 py-2 text-sm text-foreground focus:border-ring focus:outline-2 focus:outline-ring"
                      {...register("status")}
                    >
                      <option value="ACTIVE">Active</option>
                      <option value="ARCHIVED">Archived</option>
                    </select>
                  </div>
                )}
              </div>

              <div className="space-y-1.5">
                <label
                  htmlFor="settings_website"
                  className="block text-sm font-medium text-foreground"
                >
                  Website URL
                </label>
                <input
                  id="settings_website"
                  type="url"
                  placeholder="https://example.com"
                  className="w-full rounded-lg border border-input bg-input-bg px-3.5 py-2.5 text-sm text-foreground placeholder:text-muted-foreground focus:border-ring focus:outline-2 focus:outline-ring"
                  {...register("website_url")}
                />
              </div>

              <div className="space-y-1.5">
                <label
                  htmlFor="settings_description"
                  className="block text-sm font-medium text-foreground"
                >
                  Description
                </label>
                <textarea
                  id="settings_description"
                  rows={3}
                  className="w-full rounded-lg border border-input bg-input-bg px-3.5 py-2.5 text-sm text-foreground focus:border-ring focus:outline-2 focus:outline-ring"
                  {...register("description")}
                />
              </div>

              <button
                type="submit"
                disabled={updateMutation.isPending}
                className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-primary-foreground shadow-xs hover:bg-primary-hover disabled:opacity-60"
              >
                {updateMutation.isPending ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Save className="h-4 w-4" />
                )}
                <span>Save Settings</span>
              </button>
            </form>
          </div>
        );
      }}
    </WorkspaceShell>
  );
}
