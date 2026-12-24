# SocialPilot — REST & WebSocket API Reference

This reference is generated directly from the FastAPI OpenAPI schema (`app.main.app.openapi()`) and router definitions. It documents all **135** HTTP endpoints and **2** WebSocket channels under `/api/v1`.

---

## 1. Conventions, Authentication & Error Handling

- **Base URL:** `/api/v1` (e.g. `http://localhost:8088/api/v1` via Nginx or `http://localhost:8000/api/v1` directly)
- **Interactive Docs (Non-Production Only):** `/docs` (Swagger UI), `/redoc` (ReDoc), `/openapi.json` — automatically disabled when `APP_ENV=production`.
- **Authentication:** Bearer JWT (`Authorization: Bearer <access_token>`) for API requests; `HttpOnly` refresh cookie (`socialpilot_refresh_token`) for `/api/v1/auth/refresh` and `/api/v1/auth/logout`.
- **Standard Error Responses:**
  - `400 Bad Request` — Malformed JSON or invalid request syntax
  - `401 Unauthorized` — Missing, expired, or revoked JWT / session
  - `403 Forbidden` — Insufficient RBAC permission, cross-organization access, or invalid Origin
  - `409 Conflict` — Idempotency, state conflict, or reconnect identity mismatch
  - `415 Unsupported Media Type` — Unsupported `Content-Type` header
  - `422 Unprocessable Entity` — Pydantic validation error (`{"detail": "Validation error", "errors": [...]}` with sensitive `password`/`token`/`secret` inputs stripped)
  - `429 Too Many Requests` — Redis-backed rate limit exceeded (includes `Retry-After` header)

---

## 2. WebSocket Endpoints

| Protocol | Path | Auth & Origin | Purpose |
|---|---|---|---|
| `WS` | `/api/v1/ws/publishing` | Query `organization_id` + `token` (JWT); `Origin` validated against `CSRF_TRUSTED_ORIGINS`; `4096`-byte frame cap | Real-time publishing job & target progress updates (`publishing:org:{org_id}` Redis Pub/Sub) |
| `WS` | `/api/v1/ws/notifications` | Query `organization_id` + `token` (JWT); `Origin` validated against `CSRF_TRUSTED_ORIGINS`; `4096`-byte frame cap | Real-time in-app notifications & unread badge updates (`notifications:user:{user_id}:org:{org_id}` Redis Pub/Sub) |

---

## 3. HTTP Endpoints by Module

### Analytics (13)

| Method | Path | Summary |
|---|---|---|
| `GET` | `/api/v1/organizations/{organization_id}/analytics/accounts` | Get Account Analytics List Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/analytics/accounts/{social_account_id}` | Get Account Analytics Detail Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/analytics/campaigns` | Get Campaign Analytics Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/analytics/capabilities` | Get Capabilities Endpoint |
| `POST` | `/api/v1/organizations/{organization_id}/analytics/compare` | Compare Performance Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/analytics/historical-coverage` | Get Historical Coverage Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/analytics/overview` | Get Analytics Overview Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/analytics/platforms` | Get Platform Analytics Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/analytics/posts` | Get Post Analytics List Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/analytics/posts/{post_id}` | Get Post Analytics Detail Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/analytics/publishing` | Get Publishing Performance Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/analytics/sync-status` | Get Sync Status Endpoint |
| `POST` | `/api/v1/organizations/{organization_id}/analytics/sync/refresh` | Request Manual Refresh Endpoint |

### Audit Logs (4)

| Method | Path | Summary |
|---|---|---|
| `GET` | `/api/v1/organizations/{organization_id}/audit-logs` | List organization audit logs |
| `GET` | `/api/v1/organizations/{organization_id}/audit-logs/export` | Export permitted organization audit logs as CSV |
| `GET` | `/api/v1/organizations/{organization_id}/audit-logs/me` | List current user's own organization activity history |
| `GET` | `/api/v1/organizations/{organization_id}/audit-logs/{log_id}` | Get audit log entry details |

### Authentication (15)

| Method | Path | Summary |
|---|---|---|
| `POST` | `/api/v1/auth/change-password` | Change the authenticated user's password |
| `GET` | `/api/v1/auth/google` | Initiate Google OpenID Connect login |
| `GET` | `/api/v1/auth/google/callback` | Handle Google OpenID Connect callback |
| `POST` | `/api/v1/auth/google/complete-registration` | Complete Google OAuth registration with organization details |
| `POST` | `/api/v1/auth/google/link` | Initiate Google account linking for authenticated user |
| `GET` | `/api/v1/auth/google/pending` | Get pending Google OAuth registration details |
| `POST` | `/api/v1/auth/login` | Sign in with email and password |
| `POST` | `/api/v1/auth/logout` | Log out from the current session |
| `POST` | `/api/v1/auth/logout-all` | Log out from all devices |
| `GET` | `/api/v1/auth/me` | Get current authenticated user profile |
| `GET` | `/api/v1/auth/providers` | Get enabled authentication providers |
| `POST` | `/api/v1/auth/refresh` | Rotate refresh token and issue a new access token |
| `POST` | `/api/v1/auth/register` | Register a new Organization Owner account |
| `GET` | `/api/v1/auth/sessions` | List active sessions for the current user |
| `DELETE` | `/api/v1/auth/sessions/{session_id}` | Revoke a specific user session |

### Campaign Management (16)

| Method | Path | Summary |
|---|---|---|
| `GET` | `/api/v1/organizations/{organization_id}/campaigns` | List Campaigns Endpoint |
| `POST` | `/api/v1/organizations/{organization_id}/campaigns` | Create Campaign Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/campaigns/{campaign_id}` | Get Campaign Endpoint |
| `PUT` | `/api/v1/organizations/{organization_id}/campaigns/{campaign_id}` | Update Campaign Endpoint |
| `PUT` | `/api/v1/organizations/{organization_id}/campaigns/{campaign_id}/accounts` | Update Campaign Accounts Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/campaigns/{campaign_id}/activity` | List Campaign Activity Endpoint |
| `POST` | `/api/v1/organizations/{organization_id}/campaigns/{campaign_id}/archive` | Archive Campaign Endpoint |
| `POST` | `/api/v1/organizations/{organization_id}/campaigns/{campaign_id}/members` | Assign Campaign Members Endpoint |
| `DELETE` | `/api/v1/organizations/{organization_id}/campaigns/{campaign_id}/members/{membership_id}` | Remove Campaign Member Endpoint |
| `POST` | `/api/v1/organizations/{organization_id}/campaigns/{campaign_id}/pause` | Pause Campaign Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/campaigns/{campaign_id}/pending-impact` | Get Campaign Pending Impact Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/campaigns/{campaign_id}/posts` | List Campaign Posts Endpoint |
| `POST` | `/api/v1/organizations/{organization_id}/campaigns/{campaign_id}/posts` | Associate Campaign Posts Endpoint |
| `DELETE` | `/api/v1/organizations/{organization_id}/campaigns/{campaign_id}/posts/{post_id}` | Remove Campaign Post Endpoint |
| `POST` | `/api/v1/organizations/{organization_id}/campaigns/{campaign_id}/resume` | Resume Campaign Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/campaigns/{campaign_id}/stats` | Get Campaign Stats Endpoint |

### Content Calendar (6)

| Method | Path | Summary |
|---|---|---|
| `POST` | `/api/v1/organizations/{organization_id}/calendar/audit-conflict-ack` | Acknowledge Conflict Endpoint |
| `POST` | `/api/v1/organizations/{organization_id}/calendar/check-conflicts` | Check Conflicts Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/calendar/events` | List Calendar Events Endpoint |
| `POST` | `/api/v1/organizations/{organization_id}/calendar/events/{job_id}/duplicate` | Duplicate Calendar Post Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/calendar/summary` | Calendar Summary Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/calendar/unscheduled` | List Unscheduled Drafts Endpoint |

### Health (2)

| Method | Path | Summary |
|---|---|---|
| `GET` | `/api/v1/health` | Health Check |
| `GET` | `/api/v1/health/ready` | Infrastructure Readiness Check |

### Integrations (1)

| Method | Path | Summary |
|---|---|---|
| `GET` | `/api/v1/integrations/composio/callback` | Verify and complete Composio OAuth callback |

### Notifications (11)

| Method | Path | Summary |
|---|---|---|
| `GET` | `/api/v1/notifications` | List Notifications Endpoint |
| `POST` | `/api/v1/notifications/bulk-read` | Bulk Read Endpoint |
| `POST` | `/api/v1/notifications/mark-all-read` | Mark All Read Endpoint |
| `GET` | `/api/v1/notifications/preferences` | Get Preferences Endpoint |
| `PUT` | `/api/v1/notifications/preferences` | Update Preferences Endpoint |
| `GET` | `/api/v1/notifications/reminders/preferences` | Get Reminder Preferences Endpoint |
| `PUT` | `/api/v1/notifications/reminders/preferences` | Update Reminder Preferences Endpoint |
| `GET` | `/api/v1/notifications/unread-count` | Get Unread Count Endpoint |
| `GET` | `/api/v1/notifications/{notification_id}` | Get Notification Detail Endpoint |
| `POST` | `/api/v1/notifications/{notification_id}/read` | Mark Notification Read Endpoint |
| `POST` | `/api/v1/notifications/{notification_id}/unread` | Mark Notification Unread Endpoint |

### Organizations (14)

| Method | Path | Summary |
|---|---|---|
| `GET` | `/api/v1/organizations` | List organizations for the current user |
| `POST` | `/api/v1/organizations` | Create a new organization |
| `GET` | `/api/v1/organizations/{organization_id}` | Get organization details |
| `PATCH` | `/api/v1/organizations/{organization_id}` | Update organization settings |
| `DELETE` | `/api/v1/organizations/{organization_id}/logo` | Remove organization logo |
| `GET` | `/api/v1/organizations/{organization_id}/logo` | Retrieve organization logo |
| `POST` | `/api/v1/organizations/{organization_id}/logo` | Upload or replace organization logo |
| `GET` | `/api/v1/organizations/{organization_id}/members` | List organization members |
| `POST` | `/api/v1/organizations/{organization_id}/members` | Directly provision a new or existing user into the organization |
| `DELETE` | `/api/v1/organizations/{organization_id}/members/{membership_id}` | Remove a member from the organization |
| `GET` | `/api/v1/organizations/{organization_id}/members/{membership_id}` | Get organization member details |
| `PATCH` | `/api/v1/organizations/{organization_id}/members/{membership_id}` | Update organization member classification |
| `PATCH` | `/api/v1/organizations/{organization_id}/members/{membership_id}/status` | Suspend or reactivate a member |
| `GET` | `/api/v1/organizations/{organization_id}/membership` | Get current user's membership in organization |

### Permissions (5)

| Method | Path | Summary |
|---|---|---|
| `GET` | `/api/v1/organizations/{organization_id}/members/{membership_id}/permissions` | Get a member's effective permissions and delegable scope |
| `PUT` | `/api/v1/organizations/{organization_id}/members/{membership_id}/permissions` | Update a member's explicit permissions |
| `GET` | `/api/v1/organizations/{organization_id}/permissions/me` | Get current user's effective permissions in the organization |
| `GET` | `/api/v1/permissions/catalog` | Get the centralized permission catalog |
| `GET` | `/api/v1/permissions/templates` | List default permission templates |

### Posts & Media (11)

| Method | Path | Summary |
|---|---|---|
| `GET` | `/api/v1/organizations/{organization_id}/approval-policy` | Get Approval Policy Endpoint |
| `PUT` | `/api/v1/organizations/{organization_id}/approval-policy` | Update Approval Policy Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/media` | List Media Assets |
| `POST` | `/api/v1/organizations/{organization_id}/media` | Upload Media Asset |
| `GET` | `/api/v1/organizations/{organization_id}/posts` | List Posts |
| `POST` | `/api/v1/organizations/{organization_id}/posts` | Create Post Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/posts/{post_id}` | Get Post Endpoint |
| `PUT` | `/api/v1/organizations/{organization_id}/posts/{post_id}` | Update Post Endpoint |
| `POST` | `/api/v1/organizations/{organization_id}/posts/{post_id}/approve` | Approve Post |
| `POST` | `/api/v1/organizations/{organization_id}/posts/{post_id}/reject` | Reject Post |
| `POST` | `/api/v1/organizations/{organization_id}/posts/{post_id}/submit-approval` | Submit Post For Approval |

### Publishing Engine (18)

| Method | Path | Summary |
|---|---|---|
| `GET` | `/api/v1/organizations/{organization_id}/publishing/health` | Publishing Health Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/publishing/history` | List History Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/publishing/jobs` | List Jobs Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/publishing/jobs/{job_id}` | Get Job Details Endpoint |
| `POST` | `/api/v1/organizations/{organization_id}/publishing/jobs/{job_id}/cancel` | Cancel Job Endpoint |
| `POST` | `/api/v1/organizations/{organization_id}/publishing/jobs/{job_id}/reschedule` | Reschedule Job Endpoint |
| `POST` | `/api/v1/organizations/{organization_id}/publishing/jobs/{job_id}/retry` | Retry Job Targets Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/publishing/jobs/{job_id}/targets` | Get Job Targets Endpoint |
| `POST` | `/api/v1/organizations/{organization_id}/publishing/publish-now` | Publish Now Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/publishing/recurrences` | List Recurrences Endpoint |
| `POST` | `/api/v1/organizations/{organization_id}/publishing/recurrences` | Create Recurrence Endpoint |
| `POST` | `/api/v1/organizations/{organization_id}/publishing/recurrences/preview` | Preview Recurrence Endpoint |
| `PUT` | `/api/v1/organizations/{organization_id}/publishing/recurrences/{rule_id}` | Update Recurrence Endpoint |
| `POST` | `/api/v1/organizations/{organization_id}/publishing/recurrences/{rule_id}/cancel` | Cancel Recurrence Endpoint |
| `POST` | `/api/v1/organizations/{organization_id}/publishing/recurrences/{rule_id}/pause` | Pause Recurrence Endpoint |
| `POST` | `/api/v1/organizations/{organization_id}/publishing/recurrences/{rule_id}/resume` | Resume Recurrence Endpoint |
| `POST` | `/api/v1/organizations/{organization_id}/publishing/schedule` | Schedule Post Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/publishing/targets/{target_id}/attempts` | Get Target Attempts Endpoint |

### Reports (6)

| Method | Path | Summary |
|---|---|---|
| `GET` | `/api/v1/organizations/{organization_id}/reports` | List Reports Endpoint |
| `POST` | `/api/v1/organizations/{organization_id}/reports` | Create Report Endpoint |
| `DELETE` | `/api/v1/organizations/{organization_id}/reports/{report_id}` | Delete Report Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/reports/{report_id}` | Get Report Detail Endpoint |
| `GET` | `/api/v1/organizations/{organization_id}/reports/{report_id}/download` | Download Report Endpoint |
| `POST` | `/api/v1/organizations/{organization_id}/reports/{report_id}/retry` | Retry Report Endpoint |

### Social Accounts (13)

| Method | Path | Summary |
|---|---|---|
| `GET` | `/api/v1/organizations/{organization_id}/members/{membership_id}/social-accounts` | List social accounts and assignment state for a specific member |
| `PUT` | `/api/v1/organizations/{organization_id}/members/{membership_id}/social-accounts` | Update social account assignments for a specific member |
| `GET` | `/api/v1/organizations/{organization_id}/social-accounts` | List authorized social accounts in the organization |
| `POST` | `/api/v1/organizations/{organization_id}/social-accounts/connect` | Initiate a Composio OAuth connection attempt |
| `GET` | `/api/v1/organizations/{organization_id}/social-accounts/connection-attempts/{attempt_id}` | Get status of an OAuth connection attempt |
| `GET` | `/api/v1/organizations/{organization_id}/social-accounts/platforms` | List supported platforms and configuration availability |
| `GET` | `/api/v1/organizations/{organization_id}/social-accounts/summary` | Get KPI summary counts for authorized social accounts |
| `GET` | `/api/v1/organizations/{organization_id}/social-accounts/{account_id}` | Get social account details, capabilities, and activity |
| `GET` | `/api/v1/organizations/{organization_id}/social-accounts/{account_id}/assignments` | List eligible members and assignment state for a social account |
| `PUT` | `/api/v1/organizations/{organization_id}/social-accounts/{account_id}/assignments` | Update member assignments for a social account |
| `POST` | `/api/v1/organizations/{organization_id}/social-accounts/{account_id}/disconnect` | Disconnect a social account from the organization |
| `POST` | `/api/v1/organizations/{organization_id}/social-accounts/{account_id}/reconnect` | Initiate reconnection flow for an existing social account |
| `POST` | `/api/v1/organizations/{organization_id}/social-accounts/{account_id}/sync` | Synchronize social account metadata and capabilities |
