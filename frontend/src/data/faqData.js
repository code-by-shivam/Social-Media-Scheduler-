export const FAQ_CATEGORIES = [
  "All",
  "Getting Started",
  "Social Accounts",
  "Publishing",
  "Teams and Permissions",
  "Analytics",
  "Security",
];

export const FAQ_ITEMS = [
  // Getting Started
  {
    id: "what-is-socialpilot",
    category: "Getting Started",
    featuredOnLanding: true,
    question: "What is SocialPilot?",
    answer:
      "SocialPilot is a multi-tenant Social Media Scheduler and Campaign Management Platform that enables organizations to compose, approve, schedule, and analyze social media posts from a single centralized workspace.",
  },
  {
    id: "who-can-create-organization",
    category: "Getting Started",
    featuredOnLanding: false,
    question: "Who can create an organization?",
    answer:
      "Anyone signing up through the owner registration flow creates an organization workspace and becomes its Organization Owner. From there, the owner can create member accounts and assign roles and permissions.",
  },
  {
    id: "multiple-organizations",
    category: "Getting Started",
    featuredOnLanding: false,
    question: "Can an owner create multiple organizations?",
    answer:
      "Yes. Authenticated users can create and switch between multiple organization workspaces from the Workspaces page, with each workspace keeping its own social accounts, members, posts, and audit logs isolated.",
  },

  // Social Accounts
  {
    id: "supported-platforms",
    category: "Social Accounts",
    featuredOnLanding: true,
    question: "Which social platforms are supported?",
    answer:
      "SocialPilot supports connecting authorized accounts for LinkedIn, Instagram, Facebook, X / Twitter, and Pinterest. Available posting and analytics capabilities depend on each platform's authorized API scope and account permissions.",
  },
  {
    id: "connect-multiple-accounts",
    category: "Social Accounts",
    featuredOnLanding: true,
    question: "Can I connect multiple social accounts?",
    answer:
      "Yes. Within each organization workspace, authorized owners and admins can connect multiple social media accounts across supported platforms and explicitly assign which team members can access each account.",
  },
  {
    id: "how-accounts-authorized",
    category: "Social Accounts",
    featuredOnLanding: false,
    question: "How are accounts authorized?",
    answer:
      "Social media accounts are connected via OAuth authorization through Composio. Team members never need to share raw social media passwords with one another.",
  },

  // Publishing
  {
    id: "schedule-posts-automatically",
    category: "Publishing",
    featuredOnLanding: true,
    question: "Can I schedule posts automatically?",
    answer:
      "Yes. You can publish immediately, schedule one-time posts for a specific date and time, or configure recurring schedules. Scheduled tasks are dispatched via Celery Beat and executed asynchronously by Celery Workers.",
  },
  {
    id: "single-post-multiple-platforms",
    category: "Publishing",
    featuredOnLanding: false,
    question: "Can a single post target multiple platforms?",
    answer:
      "Yes. In the Post Composer, you write a master draft and can customize platform-specific copy, hashtags, and media overrides for each selected target account before publishing or scheduling.",
  },
  {
    id: "when-publishing-fails",
    category: "Publishing",
    featuredOnLanding: false,
    question: "What happens when publishing fails?",
    answer:
      "Publishing outcomes are tracked per target account in the Publishing Queue and Publishing History. If a target fails, the platform error details are recorded and authorized users can inspect or retry the failed target without affecting already-published targets.",
  },
  {
    id: "recurring-publications",
    category: "Publishing",
    featuredOnLanding: false,
    question: "Can recurring publications be configured?",
    answer:
      "Yes. Posts can be scheduled with recurring rules and managed from the Recurring Posts view, where authorized team members can pause, resume, or inspect upcoming occurrences.",
  },

  // Teams and Permissions
  {
    id: "team-collaboration",
    category: "Teams and Permissions",
    featuredOnLanding: true,
    question: "Can my team collaborate?",
    answer:
      "Yes. Organization Owners and authorized Admins can create team member accounts directly inside the workspace, organize work around campaigns, and route posts through content approval workflows before publication.",
  },
  {
    id: "owner-admin-member-roles",
    category: "Teams and Permissions",
    featuredOnLanding: false,
    question: "What are the Owner, Admin and Member roles?",
    answer:
      "Organization Owners hold full control over workspace settings, users, permissions, and social accounts. Admins handle delegated management operations according to their assigned permissions. Members hold classifications such as Content Creator, Marketing Team, or Business User—these classifications alone do not automatically grant extra permissions.",
  },
  {
    id: "how-members-created",
    category: "Teams and Permissions",
    featuredOnLanding: false,
    question: "How are members created?",
    answer:
      "Team member accounts are created directly by the Organization Owner or an authorized Admin from the Team Members section. There is no public member self-registration or open invitation link.",
  },
  {
    id: "content-approval-work",
    category: "Teams and Permissions",
    featuredOnLanding: false,
    question: "How does content approval work?",
    answer:
      "When organization approval policies require review, drafted posts enter a pending approval state and remain queued until an authorized reviewer approves or requests changes. Real-time notifications alert reviewers and authors as statuses change.",
  },

  // Analytics
  {
    id: "available-performance-metrics",
    category: "Analytics",
    featuredOnLanding: false,
    question: "Which performance metrics are available?",
    answer:
      "The Analytics Dashboard summarizes publishing success rates, post volume, engagement metrics returned by connected platforms, campaign-level performance, and per-account breakdowns.",
  },
  {
    id: "export-reports",
    category: "Analytics",
    featuredOnLanding: false,
    question: "Can reports be exported?",
    answer:
      "Yes. Performance reports can be generated and exported in PDF, CSV, and Excel formats from the Reports section, with report history preserved for your workspace.",
  },

  // Security
  {
    id: "social-account-permissions-managed",
    category: "Security",
    featuredOnLanding: true,
    question: "How are social account permissions managed?",
    answer:
      "Every social account connection belongs strictly to one organization tenant. Owners and authorized Admins explicitly assign which team members can view, draft for, approve, or publish to each connected social account.",
  },
  {
    id: "social-credentials-handled",
    category: "Security",
    featuredOnLanding: false,
    question: "How are social account credentials handled?",
    answer:
      "External social account connections are authorized via OAuth through Composio rather than storing raw social passwords in team settings. All workspace queries, media assets, and audit logs remain strictly scoped to the organization.",
  },
];

export const LANDING_FAQ_ITEMS = FAQ_ITEMS.filter((item) => item.featuredOnLanding);
