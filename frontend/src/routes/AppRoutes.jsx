import { Suspense, lazy } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { ProtectedRoute, PublicOnlyRoute } from "@/components/auth/RouteGuards";
import LandingPage from "@/pages/public/LandingPage";
import CreateWorkspacePage from "@/pages/CreateWorkspacePage";
import LoginPage from "@/pages/LoginPage";
import RegisterPage from "@/pages/RegisterPage";
import SocialAccountsPage from "@/pages/SocialAccountsPage";
import WorkspaceAuditLogsPage from "@/pages/WorkspaceAuditLogsPage";
import WorkspaceMembersPage from "@/pages/WorkspaceMembersPage";
import WorkspaceOverviewPage from "@/pages/WorkspaceOverviewPage";
import WorkspaceSettingsPage from "@/pages/WorkspaceSettingsPage";
import WorkspacesPage from "@/pages/WorkspacesPage";

const AboutPage = lazy(() => import("@/pages/public/AboutPage"));
const FAQPage = lazy(() => import("@/pages/public/FAQPage"));
const AccountPage = lazy(() => import("@/pages/AccountPage"));
const AllPostsPage = lazy(() => import("@/pages/AllPostsPage"));
const AnalyticsPage = lazy(() => import("@/pages/AnalyticsPage"));
const CampaignDetailsPage = lazy(() => import("@/pages/CampaignDetailsPage"));
const CampaignFormPage = lazy(() => import("@/pages/CampaignFormPage"));
const CampaignsDashboardPage = lazy(() => import("@/pages/CampaignsDashboardPage"));
const ComposioCallbackPage = lazy(() => import("@/pages/ComposioCallbackPage"));
const ContentCalendarPage = lazy(() => import("@/pages/ContentCalendarPage"));
const GoogleCompleteRegistrationPage = lazy(() => import("@/pages/GoogleCompleteRegistrationPage"));
const NotificationCenterPage = lazy(() => import("@/pages/NotificationCenterPage"));
const OAuthCallbackPage = lazy(() => import("@/pages/OAuthCallbackPage"));
const OnboardingPage = lazy(() => import("@/pages/OnboardingPage"));
const PostComposerPage = lazy(() => import("@/pages/PostComposerPage"));
const PublishingHistoryPage = lazy(() => import("@/pages/PublishingHistoryPage"));
const PublishingQueuePage = lazy(() => import("@/pages/PublishingQueuePage"));
const RealTimePublishingProgressPage = lazy(() => import("@/pages/RealTimePublishingProgressPage"));
const RecurringPostsPage = lazy(() => import("@/pages/RecurringPostsPage"));
const ReportsPage = lazy(() => import("@/pages/ReportsPage"));
const SocialAccountDetailPage = lazy(() => import("@/pages/SocialAccountDetailPage"));

function RouteFallback() {
  return (
    <div className="flex min-h-[40vh] items-center justify-center text-sm text-muted-foreground">
      Loading...
    </div>
  );
}

export default function AppRoutes() {
  return (
    <Suspense fallback={<RouteFallback />}>
      <Routes>
      {/* Public marketing & informational pages */}
      <Route path="/" element={<LandingPage />} />
      <Route path="/about" element={<AboutPage />} />
      <Route path="/faq" element={<FAQPage />} />

      <Route element={<PublicOnlyRoute />}>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/oauth/complete-registration" element={<GoogleCompleteRegistrationPage />} />
      </Route>

      <Route path="/oauth/callback" element={<OAuthCallbackPage />} />

      <Route element={<ProtectedRoute />}>
        <Route path="/workspaces" element={<WorkspacesPage />} />
        <Route path="/workspaces/new" element={<CreateWorkspacePage />} />
        <Route path="/workspace/:organizationId" element={<WorkspaceOverviewPage />} />
        <Route path="/workspace/:organizationId/settings" element={<WorkspaceSettingsPage />} />
        <Route path="/workspace/:organizationId/members" element={<WorkspaceMembersPage />} />
        <Route
          path="/workspace/:organizationId/audit-logs"
          element={<WorkspaceAuditLogsPage />}
        />
        <Route
          path="/workspace/:organizationId/posts/new"
          element={<PostComposerPage />}
        />
        <Route
          path="/workspace/:organizationId/publishing"
          element={<PublishingQueuePage />}
        />
        <Route
          path="/workspace/:organizationId/publishing/jobs/:jobId"
          element={<RealTimePublishingProgressPage />}
        />
        <Route
          path="/workspace/:organizationId/publishing/history"
          element={<PublishingHistoryPage />}
        />
        <Route
          path="/workspace/:organizationId/publishing/recurring"
          element={<RecurringPostsPage />}
        />
        <Route
          path="/workspace/:organizationId/posts"
          element={<AllPostsPage />}
        />
        <Route
          path="/workspace/:organizationId/calendar"
          element={<ContentCalendarPage />}
        />
        <Route
          path="/workspace/:organizationId/social-accounts"
          element={<SocialAccountsPage />}
        />
        <Route
          path="/workspace/:organizationId/social-accounts/:accountId"
          element={<SocialAccountDetailPage />}
        />
        <Route
          path="/integrations/composio/callback"
          element={<ComposioCallbackPage />}
        />
        <Route
          path="/workspace/:organizationId/campaigns"
          element={<CampaignsDashboardPage />}
        />
        <Route
          path="/workspace/:organizationId/campaigns/new"
          element={<CampaignFormPage mode="create" />}
        />
        <Route
          path="/workspace/:organizationId/campaigns/:campaignId"
          element={<CampaignDetailsPage />}
        />
        <Route
          path="/workspace/:organizationId/campaigns/:campaignId/edit"
          element={<CampaignFormPage mode="edit" />}
        />
        <Route
          path="/workspace/:organizationId/analytics"
          element={<AnalyticsPage />}
        />
        <Route
          path="/workspace/:organizationId/reports"
          element={<ReportsPage />}
        />
        <Route
          path="/workspace/:organizationId/notifications"
          element={<NotificationCenterPage />}
        />
        <Route path="/notifications" element={<NotificationCenterPage />} />
        <Route path="/account/profile" element={<AccountPage />} />
        <Route path="/account/settings" element={<AccountPage />} />
        <Route path="/account/sessions" element={<AccountPage />} />
        <Route path="/onboarding" element={<OnboardingPage />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Suspense>
  );
}
