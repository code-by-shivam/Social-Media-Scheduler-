import { Link } from "react-router-dom";
import RevealOnScroll from "@/components/public/RevealOnScroll";
import { useAuthStore } from "@/stores/authStore";

export default function CallToAction() {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);

  return (
    <section className="border-t border-border py-16 sm:py-20">
      <div className="mx-auto max-w-4xl px-5 text-center sm:px-6">
        <RevealOnScroll>
          <h2 className="font-heading text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
            Bring your social media workflow together.
          </h2>
          <p className="mx-auto mt-4 max-w-xl text-sm leading-relaxed text-muted-foreground sm:text-base">
            Create your organization workspace to start connecting accounts, organizing campaigns,
            and collaborating with your team.
          </p>

          <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
            {isAuthenticated ? (
              <Link
                to="/workspaces"
                className="inline-flex h-11 w-full items-center justify-center rounded-lg bg-primary px-6 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary-hover sm:w-auto"
              >
                Go to Workspace
              </Link>
            ) : (
              <>
                <Link
                  to="/register"
                  className="inline-flex h-11 w-full items-center justify-center rounded-lg bg-primary px-6 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary-hover sm:w-auto"
                >
                  Create Your Organization
                </Link>
                <Link
                  to="/login"
                  className="inline-flex h-11 w-full items-center justify-center rounded-lg border border-border bg-card px-6 text-sm font-medium text-foreground transition-colors hover:bg-secondary sm:w-auto"
                >
                  Sign In
                </Link>
              </>
            )}
          </div>
        </RevealOnScroll>
      </div>
    </section>
  );
}
