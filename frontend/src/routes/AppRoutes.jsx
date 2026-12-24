import { Navigate, Route, Routes } from "react-router-dom";
import { ProtectedRoute, PublicOnlyRoute } from "@/components/auth/RouteGuards";
import AboutPage from "@/pages/public/AboutPage";
import FAQPage from "@/pages/public/FAQPage";
import LandingPage from "@/pages/public/LandingPage";
import AccountPage from "@/pages/AccountPage";
import AllPostsPage from "@/pages/AllPostsPage";
import AnalyticsPage from "@/pages/AnalyticsPage";
import CampaignDetailsPage from "@/pages/CampaignDetailsPage";
import CampaignFormPage from "@/pages/CampaignFormPage";
import CampaignsDashboardPage from "@/pages/CampaignsDashboardPage";
import ComingSoonPage from "@/pages/ComingSoonPage";
import ComposioCallbackPage from "@/pages/ComposioCallbackPage";
import ContentCalendarPage from "@/pages/ContentCalendarPage";
import CreateWorkspacePage from "@/pages/CreateWorkspacePage";
import GoogleCompleteRegistrationPage from "@/pages/GoogleCompleteRegistrationPage";
import LoginPage from "@/pages/LoginPage";
import NotificationCenterPage from "@/pages/NotificationCenterPage";
import OAuthCallbackPage from "@/pages/OAuthCallbackPage";
import OnboardingPage from "@/pages/OnboardingPage";
import PostComposerPage from "@/pages/PostComposerPage";
import PublishingHistoryPage from "@/pages/PublishingHistoryPage";
import PublishingQueuePage from "@/pages/PublishingQueuePage";
import RealTimePublishingProgressPage from "@/pages/RealTimePublishingProgressPage";
import RecurringPostsPage from "@/pages/RecurringPostsPage";
import RegisterPage from "@/pages/RegisterPage";
import ReportsPage from "@/pages/ReportsPage";
import SocialAccountDetailPage from "@/pages/SocialAccountDetailPage";
import SocialAccountsPage from "@/pages/SocialAccountsPage";
import WorkspaceAuditLogsPage from "@/pages/WorkspaceAuditLogsPage";
import WorkspaceMembersPage from "@/pages/WorkspaceMembersPage";
import WorkspaceOverviewPage from "@/pages/WorkspaceOverviewPage";
import WorkspaceSettingsPage from "@/pages/WorkspaceSettingsPage";
import WorkspacesPage from "@/pages/WorkspacesPage";

export default function AppRoutes() {
  return (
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
  );
}
