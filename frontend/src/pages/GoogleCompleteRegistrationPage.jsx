import { useEffect, useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { AlertCircle, Building2, Loader2 } from "lucide-react";
import { Controller, useForm } from "react-hook-form";
import { Link, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { z } from "zod";
import AuthLayout from "@/components/auth/AuthLayout";
import OrganizationLogoUpload from "@/components/common/OrganizationLogoUpload";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  ORGANIZATION_TYPES,
  ORGANIZATION_TYPE_VALUES,
  getDefaultTimezone,
  getTimezoneOptions,
} from "@/constants/organization";
import { useGoogleCompleteRegistrationMutation } from "@/hooks/useAuth";
import { getApiErrorMessage } from "@/services/api";
import { authService } from "@/services/authService";

const completeSchema = z.object({
  organization_name: z
    .string()
    .trim()
    .min(2, "Organization name must be at least 2 characters.")
    .max(120, "Organization name must not exceed 120 characters."),
  organization_type: z.enum(ORGANIZATION_TYPE_VALUES),
  industry: z.string().trim().max(120).optional(),
  timezone: z.string().trim().min(1, "Please select a timezone."),
});

export default function GoogleCompleteRegistrationPage() {
  const navigate = useNavigate();
  const completeMutation = useGoogleCompleteRegistrationMutation();
  const [pendingUser, setPendingUser] = useState(null);
  const [loadError, setLoadError] = useState(null);
  const [logoFile, setLogoFile] = useState(null);
  const timezoneOptions = getTimezoneOptions();

  useEffect(() => {
    let active = true;
    authService
      .getGooglePendingInfo()
      .then((info) => {
        if (active) setPendingUser(info);
      })
      .catch((err) => {
        if (active) {
          setLoadError(
            getApiErrorMessage(err, "Your Google registration session has expired. Please try again.")
          );
        }
      });
    return () => {
      active = false;
    };
  }, []);

  const {
    register,
    control,
    handleSubmit,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(completeSchema),
    defaultValues: {
      organization_name: "",
      organization_type: "MARKETING_AGENCY",
      industry: "",
      timezone: getDefaultTimezone(),
    },
  });

  const serverError = completeMutation.isError
    ? getApiErrorMessage(completeMutation.error, "Unable to complete registration.")
    : null;

  const onSubmit = async (values) => {
    try {
      const data = await completeMutation.mutateAsync({
        organization_name: values.organization_name,
        organization_type: values.organization_type,
        industry: values.industry?.trim() || null,
        timezone: values.timezone,
        ...(logoFile ? { logo: logoFile } : {}),
      });
      toast.success("Account and organization created!");
      navigate(data.organization?.id ? `/workspace/${data.organization.id}` : "/workspaces", {
        replace: true,
      });
    } catch {
      // Handled via completeMutation.error
    }
  };

  return (
    <AuthLayout>
      <div className="space-y-5">
        <div className="space-y-1.5">
          <h1 className="font-heading text-2xl font-semibold tracking-tight text-foreground">
            Complete your setup
          </h1>
          <p className="text-sm text-muted-foreground">
            Create your organization workspace to finish signing up with Google.
          </p>
        </div>

        {loadError ? (
          <div className="space-y-4">
            <div
              role="alert"
              className="flex items-start gap-2.5 rounded-lg border border-destructive/30 bg-destructive-bg px-3.5 py-3 text-sm text-destructive-foreground"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-destructive" />
              <span>{loadError}</span>
            </div>
            <Link
              to="/register"
              className="inline-flex w-full items-center justify-center rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary-hover"
            >
              Return to registration
            </Link>
          </div>
        ) : !pendingUser ? (
          <div className="flex items-center gap-2.5 py-6 text-sm text-muted-foreground">
            <Loader2 className="h-4 w-4 animate-spin text-brand" />
            <span>Loading Google profile...</span>
          </div>
        ) : (
          <>
            <div className="rounded-lg border border-border bg-muted/60 px-3.5 py-3 text-sm">
              <p className="font-medium text-foreground">{pendingUser.full_name}</p>
              <p className="text-muted-foreground">{pendingUser.email}</p>
            </div>

            {serverError && (
              <div
                role="alert"
                className="flex items-start gap-2.5 rounded-lg border border-destructive/30 bg-destructive-bg px-3.5 py-3 text-sm text-destructive-foreground"
              >
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-destructive" />
                <span>{serverError}</span>
              </div>
            )}

            <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-4">
              <OrganizationLogoUpload
                file={logoFile}
                onFileChange={setLogoFile}
                onRemove={() => setLogoFile(null)}
                disabled={completeMutation.isPending}
              />

              <div className="space-y-1.5">
                <label
                  htmlFor="organization_name"
                  className="block text-sm font-medium text-foreground"
                >
                  Organization name
                </label>
                <input
                  id="organization_name"
                  type="text"
                  placeholder="Acme Marketing"
                  className="w-full rounded-lg border border-input bg-input-bg px-3.5 py-2.5 text-sm text-foreground placeholder:text-muted-foreground focus:border-ring focus:outline-2 focus:outline-ring"
                  {...register("organization_name")}
                />
                {errors.organization_name && (
                  <p role="alert" className="text-xs text-destructive">
                    {errors.organization_name.message}
                  </p>
                )}
              </div>

              <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <label
                    htmlFor="organization_type"
                    className="block text-sm font-medium text-foreground"
                  >
                    Organization type
                  </label>
                  <Controller
                    name="organization_type"
                    control={control}
                    render={({ field }) => (
                      <Select value={field.value} onValueChange={field.onChange}>
                        <SelectTrigger id="organization_type" aria-label="Organization type">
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
                  <label htmlFor="timezone" className="block text-sm font-medium text-foreground">
                    Timezone
                  </label>
                  <select
                    id="timezone"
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
                <label htmlFor="industry" className="block text-sm font-medium text-foreground">
                  Industry <span className="font-normal text-muted-foreground">(optional)</span>
                </label>
                <input
                  id="industry"
                  type="text"
                  placeholder="SaaS, E-commerce, Media..."
                  className="w-full rounded-lg border border-input bg-input-bg px-3.5 py-2.5 text-sm text-foreground placeholder:text-muted-foreground focus:border-ring focus:outline-2 focus:outline-ring"
                  {...register("industry")}
                />
              </div>

              <button
                type="submit"
                disabled={completeMutation.isPending}
                className="flex w-full items-center justify-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-primary-foreground shadow-xs transition-colors hover:bg-primary-hover disabled:opacity-60"
              >
                {completeMutation.isPending ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Building2 className="h-4 w-4" />
                )}
                <span>Create Account &amp; Workspace</span>
              </button>
            </form>
          </>
        )}
      </div>
    </AuthLayout>
  );
}
