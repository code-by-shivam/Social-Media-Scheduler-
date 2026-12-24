import { zodResolver } from "@hookform/resolvers/zod";
import { AlertCircle, ArrowRight, Crown, Loader2 } from "lucide-react";
import { useForm } from "react-hook-form";
import { Link, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { z } from "zod";
import AuthLayout from "@/components/auth/AuthLayout";
import GoogleAuthButton from "@/components/auth/GoogleAuthButton";
import PasswordInput from "@/components/auth/PasswordInput";
import { useRegisterMutation } from "@/hooks/useAuth";
import { getApiErrorMessage } from "@/services/api";

const registerSchema = z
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
      .max(128, "Password must not exceed 128 characters.")
      .regex(/[a-z]/, "Password must include at least one lowercase letter.")
      .regex(/[A-Z]/, "Password must include at least one uppercase letter.")
      .regex(/[0-9]/, "Password must include at least one number."),
    confirm_password: z.string().min(1, "Please confirm your password."),
  })
  .refine((data) => data.password === data.confirm_password, {
    message: "Passwords do not match.",
    path: ["confirm_password"],
  });

export default function RegisterPage() {
  const navigate = useNavigate();
  const registerMutation = useRegisterMutation();

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      full_name: "",
      email: "",
      password: "",
      confirm_password: "",
    },
  });

  const serverError = registerMutation.isError
    ? getApiErrorMessage(registerMutation.error, "Unable to create account. Please try again.")
    : null;

  const onSubmit = async (values) => {
    try {
      await registerMutation.mutateAsync(values);
      toast.success("Owner account created! Now set up your organization.");
      navigate("/workspaces/new", { replace: true });
    } catch {
      // Error is displayed inline via registerMutation.error
    }
  };

  return (
    <AuthLayout>
      <div className="space-y-5">
        <div className="space-y-1.5">
          <div className="inline-flex items-center gap-1.5 rounded-full border border-brand/25 bg-accent px-2.5 py-0.5 text-[11px] font-semibold text-brand">
            <Crown className="h-3 w-3" />
            <span>Organization Owners Only</span>
          </div>
          <h1 className="font-heading text-2xl font-semibold tracking-tight text-foreground">
            Create your Owner account
          </h1>
          <p className="text-sm text-muted-foreground">
            Register your personal account first, then create your organization on the next step.
          </p>
        </div>

        <GoogleAuthButton disabled={registerMutation.isPending} />

        <div className="relative flex items-center py-0.5">
          <div className="grow border-t border-border" />
          <span className="mx-3 shrink text-xs font-medium uppercase tracking-wider text-muted-foreground">
            or register with email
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
            <label htmlFor="full_name" className="block text-sm font-medium text-foreground">
              Full name
            </label>
            <input
              id="full_name"
              type="text"
              autoComplete="name"
              placeholder="Alex Morgan"
              aria-invalid={Boolean(errors.full_name)}
              aria-describedby={errors.full_name ? "full_name-error" : undefined}
              className={`w-full rounded-lg border bg-input-bg px-3.5 py-2.5 text-sm text-foreground placeholder:text-muted-foreground focus:outline-2 focus:outline-offset-0 ${
                errors.full_name
                  ? "border-destructive focus:outline-destructive"
                  : "border-input focus:border-ring focus:outline-ring"
              }`}
              {...register("full_name")}
            />
            {errors.full_name && (
              <p id="full_name-error" role="alert" className="text-xs text-destructive">
                {errors.full_name.message}
              </p>
            )}
          </div>

          <div className="space-y-1.5">
            <label htmlFor="email" className="block text-sm font-medium text-foreground">
              Email address
            </label>
            <input
              id="email"
              type="email"
              autoComplete="email"
              placeholder="name@company.com"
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

          <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
            <PasswordInput
              id="password"
              label="Password"
              autoComplete="new-password"
              placeholder="8+ characters"
              error={errors.password?.message}
              registerProps={register("password")}
            />

            <PasswordInput
              id="confirm_password"
              label="Confirm password"
              autoComplete="new-password"
              placeholder="Repeat password"
              error={errors.confirm_password?.message}
              registerProps={register("confirm_password")}
            />
          </div>

          <p className="text-xs text-muted-foreground">
            Use at least 8 characters with uppercase, lowercase, and a number.
          </p>

          <button
            type="submit"
            disabled={registerMutation.isPending}
            className="flex w-full items-center justify-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-primary-foreground shadow-xs transition-colors hover:bg-primary-hover disabled:cursor-not-allowed disabled:opacity-60"
          >
            {registerMutation.isPending ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                <span>Creating Owner account...</span>
              </>
            ) : (
              <>
                <span>Create Owner Account &amp; Continue</span>
                <ArrowRight className="h-4 w-4" />
              </>
            )}
          </button>
        </form>

        <p className="text-center text-sm text-muted-foreground">
          Already have an account?{" "}
          <Link to="/login" className="font-medium text-brand hover:underline">
            Sign in
          </Link>
        </p>

        <p className="rounded-lg border border-border bg-muted/60 px-3 py-2 text-[11px] leading-relaxed text-muted-foreground">
          <strong className="font-semibold text-foreground">Note (Organization Owners Only):</strong>{" "}
          Sign up to create your Owner account and set up your organization next; Admins and team
          members are added directly inside your workspace.
        </p>
      </div>
    </AuthLayout>
  );
}
