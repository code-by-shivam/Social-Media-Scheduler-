import { useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { AlertCircle, ArrowLeft, Loader2 } from "lucide-react";
import { Controller, useForm } from "react-hook-form";
import { Link, Navigate, useNavigate } from "react-router-dom";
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
  getDefaultTimezone,
  getTimezoneOptions,
} from "@/constants/organization";
import { useCreateOrganizationMutation, useOrganizations } from "@/hooks/useOrganizations";
import { getApiErrorMessage } from "@/services/api";

const createOrgSchema = z.object({
  name: z
    .string()
    .trim()
    .min(2, "Organization name must be at least 2 characters.")
    .max(120, "Organization name must not exceed 120 characters."),
  organization_type: z.enum(ORGANIZATION_TYPE_VALUES),
  industry: z.string().trim().max(120).optional(),
  timezone: z.string().trim().min(1, "Timezone is required."),
  description: z.string().trim().max(1000).optional(),
});

export default function CreateWorkspacePage() {
  const navigate = useNavigate();
  const { data: organizations = [], isLoading: orgsLoading } = useOrganizations();
  const createMutation = useCreateOrganizationMutation();
  const timezoneOptions = getTimezoneOptions();
  const [logoFile, setLogoFile] = useState(null);

  const {
    register,
    control,
    handleSubmit,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(createOrgSchema),
    defaultValues: {
      name: "",
      organization_type: "MARKETING_AGENCY",
      industry: "",
      timezone: getDefaultTimezone(),
      description: "",
    },
  });

  const serverError = createMutation.isError
    ? getApiErrorMessage(createMutation.error, "Unable to create organization.")
    : null;

  const onSubmit = async (values) => {
    try {
      const org = await createMutation.mutateAsync({
        ...values,
        industry: values.industry?.trim() || null,
        description: values.description?.trim() || null,
        ...(logoFile ? { logo: logoFile } : {}),
      });
      toast.success(`Workspace "${org.name}" created!`);
      navigate(`/workspace/${org.id}`, { replace: true });
    } catch {
      // Displayed inline
    }
  };

  if (!orgsLoading && organizations.length > 0 && !organizations.some((org) => org.current_role === "OWNER")) {
    return <Navigate to="/workspaces" replace />;
  }

  return (
    <WorkspaceShell>
      <div className="mx-auto max-w-xl space-y-6">
        <Link
          to="/workspaces"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-muted-foreground transition-colors hover:text-foreground"
        >
          <ArrowLeft className="h-4 w-4" />
          <span>Back to Workspaces</span>
        </Link>

        <div className="rounded-xl border border-border bg-card p-6 text-card-foreground shadow-xs">
          <h1 className="font-heading text-xl font-semibold text-card-foreground">
            Create a new organization
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            You will be automatically assigned as the Owner of this organization.
          </p>

          {serverError && (
            <div
              role="alert"
              className="mt-4 flex items-start gap-2.5 rounded-lg border border-destructive/30 bg-destructive-bg px-3.5 py-3 text-sm text-destructive-foreground"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-destructive" />
              <span>{serverError}</span>
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} noValidate className="mt-5 space-y-4">
            <OrganizationLogoUpload
              file={logoFile}
              onFileChange={setLogoFile}
              onRemove={() => setLogoFile(null)}
              disabled={createMutation.isPending}
            />

            <div className="space-y-1.5">
              <label htmlFor="org_name" className="block text-sm font-medium text-foreground">
                Organization name
              </label>
              <input
                id="org_name"
                type="text"
                placeholder="Northstar Studio"
                className="w-full rounded-lg border border-input bg-input-bg px-3.5 py-2.5 text-sm text-foreground placeholder:text-muted-foreground focus:border-ring focus:outline-2 focus:outline-ring"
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
                <label htmlFor="org_type" className="block text-sm font-medium text-foreground">
                  Organization type
                </label>
                <Controller
                  name="organization_type"
                  control={control}
                  render={({ field }) => (
                    <Select value={field.value} onValueChange={field.onChange}>
                      <SelectTrigger id="org_type" aria-label="Organization type">
                        <SelectValue placeholder="Select organization type" />
                      </SelectTrigger>
                      <SelectContent>
                        {ORGANIZATION_TYPES.map((type) => (
                          <SelectItem key={type.value} value={type.value}>
                            {type.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  )}
                />
              </div>

              <div className="space-y-1.5">
                <label htmlFor="org_timezone" className="block text-sm font-medium text-foreground">
                  Timezone
                </label>
                <select
                  id="org_timezone"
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

            <div className="space-y-1.5">
              <label htmlFor="org_industry" className="block text-sm font-medium text-foreground">
                Industry <span className="font-normal text-muted-foreground">(optional)</span>
              </label>
              <input
                id="org_industry"
                type="text"
                placeholder="SaaS, E-commerce, Media..."
                className="w-full rounded-lg border border-input bg-input-bg px-3.5 py-2.5 text-sm text-foreground placeholder:text-muted-foreground focus:border-ring focus:outline-2 focus:outline-ring"
                {...register("industry")}
              />
            </div>

            <div className="space-y-1.5">
              <label htmlFor="org_description" className="block text-sm font-medium text-foreground">
                Description <span className="font-normal text-muted-foreground">(optional)</span>
              </label>
              <textarea
                id="org_description"
                rows={3}
                placeholder="Brief overview of this workspace..."
                className="w-full rounded-lg border border-input bg-input-bg px-3.5 py-2.5 text-sm text-foreground placeholder:text-muted-foreground focus:border-ring focus:outline-2 focus:outline-ring"
                {...register("description")}
              />
            </div>

            <button
              type="submit"
              disabled={createMutation.isPending}
              className="flex w-full items-center justify-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-primary-foreground shadow-xs transition-colors hover:bg-primary-hover disabled:opacity-60"
            >
              {createMutation.isPending && <Loader2 className="h-4 w-4 animate-spin" />}
              <span>Create Organization</span>
            </button>
          </form>
        </div>
      </div>
    </WorkspaceShell>
  );
}
