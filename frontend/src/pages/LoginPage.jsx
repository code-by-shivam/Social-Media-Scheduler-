import { zodResolver } from "@hookform/resolvers/zod";
import { AlertCircle, Loader2 } from "lucide-react";
import { useForm } from "react-hook-form";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { toast } from "sonner";
import { z } from "zod";
import AuthLayout from "@/components/auth/AuthLayout";
import GoogleAuthButton from "@/components/auth/GoogleAuthButton";
import PasswordInput from "@/components/auth/PasswordInput";
import PublishingWorkflowDiagram from "@/components/auth/PublishingWorkflowDiagram";
import { useLoginMutation } from "@/hooks/useAuth";
import { getApiErrorMessage } from "@/services/api";
import { resolvePostAuthDestination } from "@/utils/postAuthNavigation";

const loginSchema = z.object({
  email: z.string().trim().email("Please enter a valid email address."),
  password: z
    .string()
    .min(1, "Password is required.")
    .max(128, "Password must not exceed 128 characters."),
});

const OAUTH_ERROR_MESSAGES = {
  account_exists_link_required:
    "An account with this email already exists. Sign in with your email and password first to link Google.",
};

export default function LoginPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const loginMutation = useLoginMutation();

  const oauthErrorParam = searchParams.get("error");
  const oauthErrorMessage = oauthErrorParam
    ? OAUTH_ERROR_MESSAGES[oauthErrorParam] || oauthErrorParam
    : null;

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(loginSchema),
    defaultValues: {
      email: "",
      password: "",
    },
  });

  const serverError = loginMutation.isError
    ? getApiErrorMessage(loginMutation.error, "Unable to sign in. Please check your credentials.")
    : oauthErrorMessage;

  const onSubmit = async (values) => {
    try {
      await loginMutation.mutateAsync(values);
      toast.success("Signed in successfully.");
      const destination = await resolvePostAuthDestination();
      navigate(destination, { replace: true });
    } catch {
      // Error is displayed inline via loginMutation.error
    }
  };

  return (
    <AuthLayout
      illustration={<PublishingWorkflowDiagram />}
      heading="Create once. Publish everywhere."
      description="Manage your social accounts, automate content publishing, and track campaign performance from one workspace."
    >
      <div className="space-y-6">
        <div className="space-y-1.5">
          <h1 className="font-heading text-2xl font-semibold tracking-tight text-foreground">
            Welcome back
          </h1>
          <p className="text-sm text-muted-foreground">
            Sign in to your SocialPilot account to continue.
          </p>
        </div>

        <GoogleAuthButton disabled={loginMutation.isPending} />

        <div className="relative flex items-center py-1">
          <div className="grow border-t border-border" />
          <span className="mx-3 shrink text-xs font-medium uppercase tracking-wider text-muted-foreground">
            or continue with email
          </span>
          <div className="grow border-t border-border" />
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
          <div className="space-y-1.5">
            <label htmlFor="email" className="block text-sm font-medium text-foreground">
              Email address
            </label>
            <input
              id="email"
              type="email"
              autoComplete="email"
              placeholder="you@company.com"
              aria-invalid={Boolean(errors.email)}
              aria-describedby={errors.email ? "email-error" : undefined}
              className={`w-full rounded-lg border bg-input-bg px-3.5 py-2.5 text-sm text-foreground placeholder:text-muted-foreground focus:outline-2 focus:outline-offset-0 ${
                errors.email
                  ? "border-destructive focus:outline-destructive"
                  : "border-input focus:border-ring focus:outline-ring"
              }`}
              {...register("email")}
            />
            {errors.email && (
              <p id="email-error" role="alert" className="text-xs text-destructive">
                {errors.email.message}
              </p>
            )}
          </div>

          <PasswordInput
            id="password"
            label="Password"
            autoComplete="current-password"
            placeholder="Enter your password"
            error={errors.password?.message}
            registerProps={register("password")}
          />

          <button
            type="submit"
            disabled={loginMutation.isPending}
            className="flex w-full items-center justify-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-primary-foreground shadow-xs transition-colors hover:bg-primary-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loginMutation.isPending && <Loader2 className="h-4 w-4 animate-spin" />}
            <span>{loginMutation.isPending ? "Signing in..." : "Sign in"}</span>
          </button>
        </form>

        <p className="text-center text-sm text-muted-foreground">
          Creating a new workspace?{" "}
          <Link to="/register" className="font-medium text-brand hover:underline">
            Create an account
          </Link>
        </p>
      </div>
    </AuthLayout>
  );
}
