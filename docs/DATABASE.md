# SocialPilot — Database Schema & Entity-Relationship Guide

SocialPilot uses **PostgreSQL 17** with async SQLAlchemy 2.x (`psycopg`) and **Alembic** migrations (current linear head: `d4e5f6a7b8c9`). All **40** ORM-managed tables are documented below directly from `Base.metadata`.

---

## 1. Entity-Relationship Diagram (Core Domain)

```mermaid
erDiagram
    users ||--o{ oauth_accounts : has
    users ||--o{ user_sessions : owns
    users ||--o{ memberships : holds
    organizations ||--o{ memberships : has
    organizations ||--o{ invitations : issues
    organizations ||--o{ organization_audit_events : logs
    memberships ||--o{ membership_permissions : grants
    permissions ||--o{ membership_permissions : defines
    permission_templates ||--o{ permission_template_items : contains
    permissions ||--o{ permission_template_items : included_in

    organizations ||--o{ social_accounts : owns
    social_accounts ||--o{ social_account_assignments : assigned_to
    memberships ||--o{ social_account_assignments : receives

    organizations ||--o{ campaigns : runs
    campaigns ||--o{ campaign_members : includes
    campaigns ||--o{ campaign_social_accounts : targets
    campaigns ||--o{ posts : groups

    organizations ||--o{ posts : owns
    posts ||--o{ content_revisions : versions
    posts ||--o{ post_targets : targets
    posts ||--o{ post_media : attaches
    media_assets ||--o{ post_media : linked_in
    posts ||--o{ post_schedules : schedules
    posts ||--o{ publishing_jobs : executes
    publishing_jobs ||--o{ publishing_targets : fans_out
    publishing_targets ||--o{ publishing_attempts : records
    posts ||--o{ recurring_post_rules : recurs_via
    recurring_post_rules ||--o{ publishing_occurrences : spawns

    social_accounts ||--o{ account_metric_snapshots : tracks
    posts ||--o{ post_metric_snapshots : tracks
    organizations ||--o{ analytics_reports : generates
    organizations ||--o{ notifications : scopes
    users ||--o{ notifications : receives
    users ||--o| notification_preferences : configures
```

---

## 2. Tables by Domain

### Users, Auth & Sessions

#### `users`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `full_name` | `VARCHAR(120)` | NO | - |
| `email` | `VARCHAR(255)` | NO | UNIQUE |
| `password_hash` | `VARCHAR(255)` | YES | - |
| `avatar_url` | `VARCHAR(512)` | YES | - |
| `is_active` | `BOOLEAN` | NO | - |
| `last_login_at` | `DATETIME` | YES | - |
| `created_at` | `DATETIME` | NO | - |
| `updated_at` | `DATETIME` | NO | - |

**Indexes:** `ix_users_email` (email UNIQUE)

#### `oauth_accounts`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `user_id` | `UUID` | NO | FK -> `users.id` |
| `provider` | `VARCHAR(50)` | NO | - |
| `provider_account_id` | `VARCHAR(255)` | NO | - |
| `created_at` | `DATETIME` | NO | - |
| `updated_at` | `DATETIME` | NO | - |

**Indexes:** `ix_oauth_accounts_user_id` (user_id)

#### `user_sessions`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `user_id` | `UUID` | NO | FK -> `users.id` |
| `refresh_token_hash` | `VARCHAR(128)` | NO | UNIQUE |
| `token_family_id` | `UUID` | NO | - |
| `user_agent` | `VARCHAR(512)` | YES | - |
| `ip_address` | `VARCHAR(64)` | YES | - |
| `created_at` | `DATETIME` | NO | - |
| `last_used_at` | `DATETIME` | NO | - |
| `expires_at` | `DATETIME` | NO | - |
| `revoked_at` | `DATETIME` | YES | - |

**Indexes:** `ix_user_sessions_refresh_token_hash` (refresh_token_hash UNIQUE); `ix_user_sessions_expires_at` (expires_at); `ix_user_sessions_user_id` (user_id); `ix_user_sessions_token_family_id` (token_family_id)

#### `auth_audit_logs`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `user_id` | `UUID` | YES | FK -> `users.id` |
| `event_type` | `VARCHAR(64)` | NO | - |
| `outcome` | `VARCHAR(32)` | NO | - |
| `ip_address` | `VARCHAR(64)` | YES | - |
| `user_agent` | `VARCHAR(512)` | YES | - |
| `metadata` | `JSONB` | NO | - |
| `created_at` | `DATETIME` | NO | - |

**Indexes:** `ix_auth_audit_logs_event_type` (event_type); `ix_auth_audit_logs_user_id` (user_id); `ix_auth_audit_logs_created_at` (created_at)

### Organizations, Memberships & Invitations

#### `organizations`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `name` | `VARCHAR(120)` | NO | - |
| `slug` | `VARCHAR(140)` | NO | UNIQUE |
| `organization_type` | `VARCHAR(16)` | NO | - |
| `industry` | `VARCHAR(120)` | YES | - |
| `description` | `TEXT` | YES | - |
| `logo_url` | `VARCHAR(512)` | YES | - |
| `website_url` | `VARCHAR(512)` | YES | - |
| `timezone` | `VARCHAR(64)` | NO | - |
| `status` | `VARCHAR(8)` | NO | - |
| `created_by` | `UUID` | NO | FK -> `users.id` |
| `created_at` | `DATETIME` | NO | - |
| `updated_at` | `DATETIME` | NO | - |

**Indexes:** `ix_organizations_slug` (slug UNIQUE); `ix_organizations_created_by` (created_by)

#### `memberships`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `user_id` | `UUID` | NO | FK -> `users.id` |
| `role` | `VARCHAR(6)` | NO | - |
| `member_type` | `VARCHAR(15)` | YES | - |
| `status` | `VARCHAR(9)` | NO | - |
| `invited_by` | `UUID` | YES | FK -> `users.id` |
| `joined_at` | `DATETIME` | NO | - |
| `created_at` | `DATETIME` | NO | - |
| `updated_at` | `DATETIME` | NO | - |

**Indexes:** `ix_memberships_organization_id` (organization_id); `ix_memberships_org_status` (organization_id, status); `ix_memberships_user_id` (user_id); `ix_memberships_user_status` (user_id, status)

#### `organization_audit_events`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `actor_user_id` | `UUID` | YES | FK -> `users.id` |
| `actor_membership_id` | `UUID` | YES | FK -> `memberships.id` |
| `actor_role_at_event` | `VARCHAR(32)` | YES | - |
| `actor_name_snapshot` | `VARCHAR(255)` | YES | - |
| `actor_email_snapshot` | `VARCHAR(255)` | YES | - |
| `action` | `VARCHAR(64)` | NO | - |
| `resource_type` | `VARCHAR(64)` | NO | - |
| `resource_id` | `VARCHAR(128)` | YES | - |
| `target_user_id` | `UUID` | YES | FK -> `users.id` |
| `outcome` | `VARCHAR(32)` | NO | - |
| `old_values` | `JSONB` | NO | - |
| `new_values` | `JSONB` | NO | - |
| `metadata` | `JSONB` | NO | - |
| `request_id` | `VARCHAR(64)` | YES | - |
| `created_at` | `DATETIME` | NO | - |

**Indexes:** `ix_organization_audit_events_actor_user_id` (actor_user_id); `ix_org_audit_org_action` (organization_id, action); `ix_organization_audit_events_created_at` (created_at); `ix_organization_audit_events_action` (action); `ix_org_audit_org_created` (organization_id, created_at); `ix_organization_audit_events_target_user_id` (target_user_id); `ix_organization_audit_events_organization_id` (organization_id); `ix_organization_audit_events_request_id` (request_id); `ix_organization_audit_events_actor_membership_id` (actor_membership_id); `ix_org_audit_org_actor` (organization_id, actor_user_id)

### RBAC & Permissions

#### `permissions`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `permission_key` | `VARCHAR(120)` | NO | UNIQUE |
| `display_name` | `VARCHAR(120)` | NO | - |
| `description` | `TEXT` | NO | - |
| `category` | `VARCHAR(64)` | NO | - |
| `applicable_roles` | `JSONB` | NO | - |
| `is_active` | `BOOLEAN` | NO | - |
| `is_delegable` | `BOOLEAN` | NO | - |
| `is_owner_only` | `BOOLEAN` | NO | - |
| `is_future` | `BOOLEAN` | NO | - |
| `created_at` | `DATETIME` | NO | - |
| `updated_at` | `DATETIME` | NO | - |

**Indexes:** `ix_permissions_category` (category); `ix_permissions_permission_key` (permission_key UNIQUE)

#### `permission_templates`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `name` | `VARCHAR(120)` | NO | UNIQUE |
| `slug` | `VARCHAR(64)` | NO | UNIQUE |
| `applicable_role` | `VARCHAR(6)` | NO | - |
| `applicable_member_type` | `VARCHAR(15)` | YES | - |
| `description` | `TEXT` | NO | - |
| `is_system` | `BOOLEAN` | NO | - |
| `created_at` | `DATETIME` | NO | - |
| `updated_at` | `DATETIME` | NO | - |

**Indexes:** `ix_permission_templates_slug` (slug UNIQUE)

#### `membership_permissions`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `membership_id` | `UUID` | NO | FK -> `memberships.id` |
| `permission_id` | `UUID` | NO | FK -> `permissions.id` |
| `granted_by` | `UUID` | YES | FK -> `users.id` |
| `granted_at` | `DATETIME` | NO | - |
| `updated_at` | `DATETIME` | NO | - |

**Indexes:** `ix_membership_permissions_permission_id` (permission_id); `ix_membership_permissions_membership_id` (membership_id)

### Social Accounts

#### `social_accounts`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `platform` | `VARCHAR(9)` | NO | - |
| `provider` | `VARCHAR(32)` | NO | - |
| `provider_user_id` | `VARCHAR(128)` | NO | - |
| `provider_auth_config_id` | `VARCHAR(128)` | YES | - |
| `connected_account_id` | `VARCHAR(128)` | NO | - |
| `platform_account_id` | `VARCHAR(128)` | NO | - |
| `account_name` | `VARCHAR(255)` | NO | - |
| `username` | `VARCHAR(255)` | YES | - |
| `profile_image_url` | `VARCHAR(1024)` | YES | - |
| `account_type` | `VARCHAR(64)` | NO | - |
| `status` | `VARCHAR(22)` | NO | - |
| `connected_by` | `UUID` | YES | FK -> `users.id` |
| `capabilities` | `JSONB` | NO | - |
| `metadata` | `JSONB` | NO | - |
| `connected_at` | `DATETIME` | NO | - |
| `last_synced_at` | `DATETIME` | YES | - |
| `disconnected_at` | `DATETIME` | YES | - |
| `created_at` | `DATETIME` | NO | - |
| `updated_at` | `DATETIME` | NO | - |

**Indexes:** `ix_social_accounts_connected_account_id` (connected_account_id); `uq_social_accounts_active_target` (organization_id, platform, platform_account_id UNIQUE); `ix_social_accounts_organization_id` (organization_id); `ix_social_accounts_org_status` (organization_id, status); `ix_social_accounts_org_platform` (organization_id, platform); `ix_social_accounts_connected_by` (connected_by)

#### `social_account_connection_attempts`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `initiated_by` | `UUID` | NO | FK -> `users.id` |
| `session_id` | `UUID` | NO | - |
| `platform` | `VARCHAR(9)` | NO | - |
| `provider_user_id` | `VARCHAR(128)` | NO | - |
| `provider_auth_config_id` | `VARCHAR(128)` | YES | - |
| `provider_connection_reference` | `VARCHAR(128)` | YES | - |
| `reconnect_account_id` | `UUID` | YES | FK -> `social_accounts.id` |
| `state_nonce` | `VARCHAR(128)` | NO | UNIQUE |
| `status` | `VARCHAR(9)` | NO | - |
| `sanitized_error_code` | `VARCHAR(64)` | YES | - |
| `created_at` | `DATETIME` | NO | - |
| `expires_at` | `DATETIME` | NO | - |
| `completed_at` | `DATETIME` | YES | - |

**Indexes:** `ix_social_account_connection_attempts_organization_id` (organization_id); `ix_social_conn_attempts_ref` (provider_connection_reference); `ix_social_account_connection_attempts_initiated_by` (initiated_by); `ix_social_conn_attempts_org_status` (organization_id, status)

#### `social_account_assignments`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `social_account_id` | `UUID` | NO | FK -> `social_accounts.id` |
| `membership_id` | `UUID` | NO | FK -> `memberships.id` |
| `assigned_by` | `UUID` | YES | FK -> `users.id` |
| `assigned_at` | `DATETIME` | NO | - |
| `updated_at` | `DATETIME` | NO | - |

**Indexes:** `ix_social_account_assignments_social_account_id` (social_account_id); `ix_social_account_assignments_membership_id` (membership_id); `ix_social_assignments_org_membership` (organization_id, membership_id); `ix_social_account_assignments_organization_id` (organization_id)

### Posts & Media

#### `posts`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `created_by` | `UUID` | YES | FK -> `users.id` |
| `campaign_id` | `UUID` | YES | FK -> `campaigns.id` |
| `title` | `VARCHAR(200)` | YES | - |
| `base_content` | `TEXT` | NO | - |
| `link_url` | `VARCHAR(2048)` | YES | - |
| `status` | `VARCHAR(19)` | NO | - |
| `approval_status` | `VARCHAR(12)` | NO | - |
| `approved_by` | `UUID` | YES | FK -> `users.id` |
| `approved_at` | `DATETIME` | YES | - |
| `rejection_reason` | `TEXT` | YES | - |
| `current_revision_id` | `UUID` | YES | - |
| `created_at` | `DATETIME` | NO | - |
| `updated_at` | `DATETIME` | NO | - |

**Indexes:** `ix_posts_created_by` (created_by); `ix_posts_org_created` (organization_id, created_at); `ix_posts_organization_id` (organization_id); `ix_posts_org_status` (organization_id, status); `ix_posts_campaign_id` (campaign_id)

#### `content_revisions`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `post_id` | `UUID` | NO | FK -> `posts.id` |
| `revision_number` | `INTEGER` | NO | - |
| `base_content` | `TEXT` | NO | - |
| `link_url` | `VARCHAR(2048)` | YES | - |
| `media_asset_ids` | `JSONB` | NO | - |
| `platform_overrides` | `JSONB` | NO | - |
| `account_overrides` | `JSONB` | NO | - |
| `created_by` | `UUID` | YES | FK -> `users.id` |
| `created_at` | `DATETIME` | NO | - |

**Indexes:** `ix_content_revisions_org_post` (organization_id, post_id); `ix_content_revisions_post_id` (post_id); `ix_content_revisions_organization_id` (organization_id)

#### `post_targets`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `post_id` | `UUID` | NO | FK -> `posts.id` |
| `social_account_id` | `UUID` | NO | FK -> `social_accounts.id` |
| `custom_content` | `TEXT` | YES | - |
| `target_metadata` | `JSONB` | NO | - |
| `created_at` | `DATETIME` | NO | - |

**Indexes:** `ix_post_targets_social_account_id` (social_account_id); `ix_post_targets_post_id` (post_id); `ix_post_targets_organization_id` (organization_id)

#### `media_assets`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `uploaded_by` | `UUID` | YES | FK -> `users.id` |
| `cloudinary_public_id` | `VARCHAR(512)` | NO | - |
| `secure_url` | `VARCHAR(2048)` | NO | - |
| `resource_type` | `VARCHAR(5)` | NO | - |
| `mime_type` | `VARCHAR(128)` | NO | - |
| `bytes_size` | `INTEGER` | NO | - |
| `width` | `INTEGER` | YES | - |
| `height` | `INTEGER` | YES | - |
| `original_filename` | `VARCHAR(255)` | NO | - |
| `created_at` | `DATETIME` | NO | - |

**Indexes:** `ix_media_assets_organization_id` (organization_id); `ix_media_assets_org_created` (organization_id, created_at)

### Scheduling, Publishing & Recurrence

#### `post_schedules`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `post_id` | `UUID` | NO | FK -> `posts.id` |
| `content_revision_id` | `UUID` | NO | FK -> `content_revisions.id` |
| `publishing_job_id` | `UUID` | YES | UNIQUE, FK -> `publishing_jobs.id` |
| `scheduled_for` | `DATETIME` | NO | - |
| `organization_timezone` | `VARCHAR(64)` | NO | - |
| `local_scheduled_at` | `VARCHAR(64)` | NO | - |
| `status` | `VARCHAR(14)` | NO | - |
| `is_held_by_campaign` | `BOOLEAN` | NO | - |
| `created_by` | `UUID` | YES | FK -> `users.id` |
| `updated_by` | `UUID` | YES | FK -> `users.id` |
| `created_at` | `DATETIME` | NO | - |
| `updated_at` | `DATETIME` | NO | - |

**Indexes:** `ix_post_schedules_organization_id` (organization_id); `ix_post_schedules_post_id` (post_id); `ix_post_schedules_due` (status, scheduled_for); `ix_post_schedules_org_post` (organization_id, post_id)

#### `publishing_jobs`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `post_id` | `UUID` | NO | FK -> `posts.id` |
| `content_revision_id` | `UUID` | NO | FK -> `content_revisions.id` |
| `publishing_occurrence_id` | `UUID` | YES | - |
| `post_schedule_id` | `UUID` | YES | - |
| `idempotency_key` | `VARCHAR(128)` | NO | - |
| `trigger_type` | `VARCHAR(12)` | NO | - |
| `status` | `VARCHAR(21)` | NO | - |
| `total_targets` | `INTEGER` | NO | - |
| `completed_targets` | `INTEGER` | NO | - |
| `failed_targets` | `INTEGER` | NO | - |
| `snapshot_payload` | `JSONB` | NO | - |
| `created_by` | `UUID` | YES | FK -> `users.id` |
| `scheduled_for` | `DATETIME` | YES | - |
| `organization_timezone` | `VARCHAR(64)` | NO | - |
| `started_at` | `DATETIME` | YES | - |
| `completed_at` | `DATETIME` | YES | - |
| `cancelled_at` | `DATETIME` | YES | - |
| `cancelled_by` | `UUID` | YES | FK -> `users.id` |
| `is_held_by_campaign` | `BOOLEAN` | NO | - |
| `created_at` | `DATETIME` | NO | - |
| `updated_at` | `DATETIME` | NO | - |

**Indexes:** `ix_publishing_jobs_post_schedule_id` (post_schedule_id); `ix_publishing_jobs_org_status` (organization_id, status); `ix_publishing_jobs_org_created` (organization_id, created_at); `ix_publishing_jobs_organization_id` (organization_id); `ix_publishing_jobs_publishing_occurrence_id` (publishing_occurrence_id); `ix_publishing_jobs_scheduled_for` (status, scheduled_for); `ix_publishing_jobs_post_id` (post_id)

#### `publishing_targets`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `publishing_job_id` | `UUID` | NO | FK -> `publishing_jobs.id` |
| `post_id` | `UUID` | NO | FK -> `posts.id` |
| `post_target_id` | `UUID` | YES | FK -> `post_targets.id` |
| `social_account_id` | `UUID` | NO | FK -> `social_accounts.id` |
| `platform` | `VARCHAR(9)` | NO | - |
| `external_target_key` | `VARCHAR(256)` | NO | - |
| `status` | `VARCHAR(21)` | NO | - |
| `attempt_count` | `INTEGER` | NO | - |
| `max_retries` | `INTEGER` | NO | - |
| `next_retry_at` | `DATETIME` | YES | - |
| `lock_owner` | `VARCHAR(128)` | YES | - |
| `lock_expires_at` | `DATETIME` | YES | - |
| `external_post_id` | `VARCHAR(256)` | YES | - |
| `external_post_url` | `VARCHAR(2048)` | YES | - |
| `error_category` | `VARCHAR(17)` | YES | - |
| `sanitized_error_message` | `TEXT` | YES | - |
| `requires_reconnection` | `BOOLEAN` | NO | - |
| `requires_verification` | `BOOLEAN` | NO | - |
| `target_snapshot` | `JSONB` | NO | - |
| `started_at` | `DATETIME` | YES | - |
| `completed_at` | `DATETIME` | YES | - |
| `created_at` | `DATETIME` | NO | - |
| `updated_at` | `DATETIME` | NO | - |

**Indexes:** `ix_publishing_targets_organization_id` (organization_id); `ix_publishing_targets_post_id` (post_id); `ix_publishing_targets_org_status` (organization_id, status); `ix_publishing_targets_ext_queue` (external_target_key, status, next_retry_at, created_at); `ix_publishing_targets_publishing_job_id` (publishing_job_id); `ix_publishing_targets_social_account_id` (social_account_id); `ix_publishing_targets_lock_exp` (status, lock_expires_at)

#### `publishing_attempts`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `publishing_job_id` | `UUID` | NO | FK -> `publishing_jobs.id` |
| `publishing_target_id` | `UUID` | NO | FK -> `publishing_targets.id` |
| `attempt_number` | `INTEGER` | NO | - |
| `worker_id` | `VARCHAR(128)` | YES | - |
| `correlation_id` | `VARCHAR(128)` | NO | - |
| `provider_idempotency_key` | `VARCHAR(128)` | NO | - |
| `status` | `VARCHAR(21)` | NO | - |
| `external_post_id` | `VARCHAR(256)` | YES | - |
| `external_post_url` | `VARCHAR(2048)` | YES | - |
| `error_category` | `VARCHAR(17)` | YES | - |
| `sanitized_error_message` | `TEXT` | YES | - |
| `retry_after_seconds` | `INTEGER` | YES | - |
| `started_at` | `DATETIME` | NO | - |
| `completed_at` | `DATETIME` | YES | - |
| `created_at` | `DATETIME` | NO | - |

**Indexes:** `ix_publishing_attempts_org_job` (organization_id, publishing_job_id); `ix_publishing_attempts_organization_id` (organization_id); `ix_publishing_attempts_publishing_job_id` (publishing_job_id); `ix_publishing_attempts_publishing_target_id` (publishing_target_id)

#### `publishing_outbox`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `aggregate_type` | `VARCHAR(64)` | NO | - |
| `aggregate_id` | `UUID` | NO | - |
| `event_type` | `VARCHAR(64)` | NO | - |
| `payload` | `JSONB` | NO | - |
| `status` | `VARCHAR(10)` | NO | - |
| `attempts` | `INTEGER` | NO | - |
| `available_at` | `DATETIME` | NO | - |
| `dispatched_at` | `DATETIME` | YES | - |
| `last_error` | `TEXT` | YES | - |
| `created_at` | `DATETIME` | NO | - |

**Indexes:** `ix_publishing_outbox_organization_id` (organization_id); `ix_publishing_outbox_pending` (status, available_at)

#### `recurring_post_rules`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `post_id` | `UUID` | NO | FK -> `posts.id` |
| `content_revision_id` | `UUID` | NO | FK -> `content_revisions.id` |
| `frequency` | `VARCHAR(7)` | NO | - |
| `interval_value` | `INTEGER` | NO | - |
| `weekdays` | `JSONB` | NO | - |
| `monthly_day` | `INTEGER` | YES | - |
| `start_date` | `DATE` | NO | - |
| `publication_time` | `TIME` | NO | - |
| `organization_timezone` | `VARCHAR(64)` | NO | - |
| `end_type` | `VARCHAR(15)` | NO | - |
| `end_date` | `DATE` | YES | - |
| `max_occurrences` | `INTEGER` | YES | - |
| `occurrences_generated` | `INTEGER` | NO | - |
| `status` | `VARCHAR(9)` | NO | - |
| `next_occurrence_at` | `DATETIME` | YES | - |
| `last_generated_at` | `DATETIME` | YES | - |
| `target_account_ids` | `JSONB` | NO | - |
| `created_by` | `UUID` | YES | FK -> `users.id` |
| `updated_by` | `UUID` | YES | FK -> `users.id` |
| `created_at` | `DATETIME` | NO | - |
| `updated_at` | `DATETIME` | NO | - |

**Indexes:** `ix_recurring_post_rules_post_id` (post_id); `ix_recurring_post_rules_organization_id` (organization_id); `ix_recurring_rules_next` (status, next_occurrence_at); `ix_recurring_rules_org_status` (organization_id, status)

#### `publishing_occurrences`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `recurring_rule_id` | `UUID` | NO | FK -> `recurring_post_rules.id` |
| `post_id` | `UUID` | NO | FK -> `posts.id` |
| `content_revision_id` | `UUID` | NO | FK -> `content_revisions.id` |
| `occurrence_index` | `INTEGER` | NO | - |
| `occurrence_key` | `VARCHAR(128)` | NO | - |
| `scheduled_for` | `DATETIME` | NO | - |
| `organization_timezone` | `VARCHAR(64)` | NO | - |
| `status` | `VARCHAR(14)` | NO | - |
| `publishing_job_id` | `UUID` | YES | UNIQUE, FK -> `publishing_jobs.id` |
| `created_at` | `DATETIME` | NO | - |
| `updated_at` | `DATETIME` | NO | - |

**Indexes:** `ix_publishing_occurrences_recurring_rule_id` (recurring_rule_id); `ix_publishing_occurrences_organization_id` (organization_id); `ix_publishing_occurrences_due` (status, scheduled_for)

### Campaigns

#### `campaigns`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `name` | `VARCHAR(200)` | NO | - |
| `description` | `TEXT` | YES | - |
| `objective` | `VARCHAR(19)` | NO | - |
| `custom_objective` | `VARCHAR(200)` | YES | - |
| `cover_media_asset_id` | `UUID` | YES | FK -> `media_assets.id` |
| `start_date` | `DATE` | YES | - |
| `end_date` | `DATE` | YES | - |
| `timezone` | `VARCHAR(64)` | NO | - |
| `status` | `VARCHAR(9)` | NO | - |
| `version` | `INTEGER` | NO | - |
| `created_by` | `UUID` | YES | FK -> `users.id` |
| `updated_by` | `UUID` | YES | FK -> `users.id` |
| `created_at` | `DATETIME` | NO | - |
| `updated_at` | `DATETIME` | NO | - |
| `paused_at` | `DATETIME` | YES | - |
| `completed_at` | `DATETIME` | YES | - |
| `archived_at` | `DATETIME` | YES | - |

**Indexes:** `ix_campaigns_org_status` (organization_id, status); `ix_campaigns_org_dates` (organization_id, start_date, end_date); `ix_campaigns_organization_id` (organization_id)

#### `campaign_members`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `campaign_id` | `UUID` | NO | FK -> `campaigns.id` |
| `membership_id` | `UUID` | NO | FK -> `memberships.id` |
| `assigned_by` | `UUID` | YES | FK -> `users.id` |
| `assigned_at` | `DATETIME` | NO | - |

**Indexes:** `ix_campaign_members_campaign_id` (campaign_id); `ix_campaign_members_membership_id` (membership_id); `ix_campaign_members_organization_id` (organization_id); `ix_campaign_members_org_member` (organization_id, membership_id)

#### `campaign_social_accounts`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `campaign_id` | `UUID` | NO | FK -> `campaigns.id` |
| `social_account_id` | `UUID` | NO | FK -> `social_accounts.id` |
| `assigned_by` | `UUID` | YES | FK -> `users.id` |
| `assigned_at` | `DATETIME` | NO | - |

**Indexes:** `ix_campaign_accounts_org_acc` (organization_id, social_account_id); `ix_campaign_social_accounts_organization_id` (organization_id); `ix_campaign_social_accounts_campaign_id` (campaign_id); `ix_campaign_social_accounts_social_account_id` (social_account_id)

### Analytics & Reporting

#### `account_metric_snapshots`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `social_account_id` | `UUID` | NO | FK -> `social_accounts.id` |
| `platform` | `VARCHAR(9)` | NO | - |
| `metric_key` | `VARCHAR(64)` | NO | - |
| `metric_value` | `FLOAT` | YES | - |
| `metric_type` | `VARCHAR(13)` | NO | - |
| `metric_definition` | `TEXT` | NO | - |
| `reporting_date` | `DATE` | NO | - |
| `period_start` | `DATETIME` | YES | - |
| `period_end` | `DATETIME` | YES | - |
| `collected_at` | `DATETIME` | NO | - |
| `data_source` | `VARCHAR(32)` | NO | - |
| `availability_status` | `VARCHAR(19)` | NO | - |
| `availability_reason` | `VARCHAR(255)` | YES | - |
| `sync_status` | `VARCHAR(22)` | NO | - |

**Indexes:** `ix_account_metric_snapshots_organization_id` (organization_id); `ix_acct_metric_account_date` (social_account_id, reporting_date); `ix_account_metric_snapshots_social_account_id` (social_account_id); `ix_acct_metric_org_date` (organization_id, reporting_date)

#### `post_metric_snapshots`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `social_account_id` | `UUID` | NO | FK -> `social_accounts.id` |
| `post_id` | `UUID` | YES | FK -> `posts.id` |
| `publishing_target_id` | `UUID` | YES | FK -> `publishing_targets.id` |
| `campaign_id` | `UUID` | YES | FK -> `campaigns.id` |
| `external_post_id` | `VARCHAR(255)` | NO | - |
| `platform` | `VARCHAR(9)` | NO | - |
| `metric_key` | `VARCHAR(64)` | NO | - |
| `metric_value` | `FLOAT` | YES | - |
| `metric_type` | `VARCHAR(13)` | NO | - |
| `metric_definition` | `TEXT` | NO | - |
| `reporting_date` | `DATE` | NO | - |
| `period_start` | `DATETIME` | YES | - |
| `period_end` | `DATETIME` | YES | - |
| `collected_at` | `DATETIME` | NO | - |
| `data_source` | `VARCHAR(32)` | NO | - |
| `availability_status` | `VARCHAR(19)` | NO | - |
| `availability_reason` | `VARCHAR(255)` | YES | - |
| `sync_status` | `VARCHAR(22)` | NO | - |

**Indexes:** `ix_post_metric_snapshots_campaign_id` (campaign_id); `ix_post_metric_post_date` (post_id, reporting_date); `ix_post_metric_org_date` (organization_id, reporting_date); `ix_post_metric_snapshots_publishing_target_id` (publishing_target_id); `ix_post_metric_snapshots_social_account_id` (social_account_id); `ix_post_metric_campaign_date` (campaign_id, reporting_date); `ix_post_metric_snapshots_organization_id` (organization_id); `ix_post_metric_snapshots_post_id` (post_id)

#### `analytics_sync_jobs`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `social_account_id` | `UUID` | YES | FK -> `social_accounts.id` |
| `platform` | `VARCHAR(9)` | YES | - |
| `sync_type` | `VARCHAR(19)` | NO | - |
| `status` | `VARCHAR(22)` | NO | - |
| `period_start` | `DATE` | YES | - |
| `period_end` | `DATE` | YES | - |
| `earliest_available_date` | `DATE` | YES | - |
| `total_items` | `INTEGER` | NO | - |
| `processed_items` | `INTEGER` | NO | - |
| `error_code` | `VARCHAR(64)` | YES | - |
| `error_message` | `TEXT` | YES | - |
| `next_eligible_at` | `DATETIME` | YES | - |
| `triggered_by` | `UUID` | YES | FK -> `users.id` |
| `started_at` | `DATETIME` | YES | - |
| `completed_at` | `DATETIME` | YES | - |
| `created_at` | `DATETIME` | NO | - |
| `updated_at` | `DATETIME` | NO | - |

**Indexes:** `ix_analytics_sync_jobs_organization_id` (organization_id); `ix_analytics_sync_acct_status` (social_account_id, status); `ix_analytics_sync_jobs_social_account_id` (social_account_id); `ix_analytics_sync_org_status` (organization_id, status)

#### `analytics_sync_attempts`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `sync_job_id` | `UUID` | NO | FK -> `analytics_sync_jobs.id` |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `social_account_id` | `UUID` | YES | FK -> `social_accounts.id` |
| `attempt_number` | `INTEGER` | NO | - |
| `status` | `VARCHAR(22)` | NO | - |
| `provider_tool_slug` | `VARCHAR(128)` | YES | - |
| `rate_limit_remaining` | `INTEGER` | YES | - |
| `retry_after_seconds` | `INTEGER` | YES | - |
| `error_category` | `VARCHAR(64)` | YES | - |
| `error_message` | `TEXT` | YES | - |
| `started_at` | `DATETIME` | NO | - |
| `completed_at` | `DATETIME` | YES | - |

**Indexes:** `ix_analytics_sync_attempts_organization_id` (organization_id); `ix_analytics_sync_attempts_sync_job_id` (sync_job_id)

#### `analytics_metric_capabilities`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `platform` | `VARCHAR(9)` | NO | - |
| `scope` | `VARCHAR(7)` | NO | - |
| `metric_key` | `VARCHAR(64)` | NO | - |
| `display_name` | `VARCHAR(120)` | NO | - |
| `metric_type` | `VARCHAR(13)` | NO | - |
| `is_supported` | `BOOLEAN` | NO | - |
| `historical_supported` | `BOOLEAN` | NO | - |
| `max_historical_days` | `INTEGER` | YES | - |
| `provider_tool_slug` | `VARCHAR(128)` | YES | - |
| `required_permissions` | `JSONB` | NO | - |
| `limitation_note` | `TEXT` | YES | - |
| `updated_at` | `DATETIME` | NO | - |

#### `analytics_reports`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `name` | `VARCHAR(200)` | NO | - |
| `report_type` | `VARCHAR(24)` | NO | - |
| `file_format` | `VARCHAR(4)` | NO | - |
| `status` | `VARCHAR(10)` | NO | - |
| `date_from` | `DATE` | NO | - |
| `date_to` | `DATE` | NO | - |
| `timezone` | `VARCHAR(64)` | NO | - |
| `filters_json` | `JSONB` | NO | - |
| `selected_metrics` | `JSONB` | NO | - |
| `include_comparison` | `BOOLEAN` | NO | - |
| `snapshot_data_json` | `JSONB` | YES | - |
| `storage_path` | `VARCHAR(500)` | YES | - |
| `file_size_bytes` | `INTEGER` | YES | - |
| `error_message` | `TEXT` | YES | - |
| `generated_by` | `UUID` | YES | FK -> `users.id` |
| `created_at` | `DATETIME` | NO | - |
| `started_at` | `DATETIME` | YES | - |
| `completed_at` | `DATETIME` | YES | - |
| `expires_at` | `DATETIME` | YES | - |

**Indexes:** `ix_analytics_reports_organization_id` (organization_id); `ix_analytics_reports_org_created` (organization_id, created_at)

### Notifications & Reminders

#### `notifications`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | YES | FK -> `organizations.id` |
| `recipient_user_id` | `UUID` | NO | FK -> `users.id` |
| `actor_user_id` | `UUID` | YES | FK -> `users.id` |
| `event_id` | `VARCHAR(128)` | NO | - |
| `notification_type` | `VARCHAR(64)` | NO | - |
| `category` | `VARCHAR(15)` | NO | - |
| `severity` | `VARCHAR(15)` | NO | - |
| `title` | `VARCHAR(255)` | NO | - |
| `message` | `TEXT` | NO | - |
| `resource_type` | `VARCHAR(64)` | YES | - |
| `resource_id` | `VARCHAR(128)` | YES | - |
| `action_type` | `VARCHAR(64)` | YES | - |
| `metadata` | `JSONB` | NO | - |
| `is_read` | `BOOLEAN` | NO | - |
| `read_at` | `DATETIME` | YES | - |
| `created_at` | `DATETIME` | NO | - |
| `expires_at` | `DATETIME` | NO | - |

**Indexes:** `ix_notifications_created_at` (created_at); `ix_notifications_recipient_org_created` (recipient_user_id, organization_id, created_at); `ix_notifications_notification_type` (notification_type); `ix_notifications_recipient_org_unread` (recipient_user_id, organization_id, is_read); `ix_notifications_expires_at` (expires_at); `ix_notifications_category` (category); `ix_notifications_organization_id` (organization_id); `ix_notifications_recipient_user_id` (recipient_user_id)

#### `notification_preferences`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `user_id` | `UUID` | NO | FK -> `users.id` |
| `organization_id` | `UUID` | YES | FK -> `organizations.id` |
| `category` | `VARCHAR(15)` | NO | - |
| `is_enabled` | `BOOLEAN` | NO | - |
| `sound_enabled` | `BOOLEAN` | NO | - |
| `updated_at` | `DATETIME` | NO | - |

**Indexes:** `ix_notification_prefs_user_org` (user_id, organization_id)

#### `notification_reminder_preferences`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `user_id` | `UUID` | NO | FK -> `users.id` |
| `organization_id` | `UUID` | YES | FK -> `organizations.id` |
| `scheduled_post_enabled` | `BOOLEAN` | NO | - |
| `scheduled_post_minutes_before` | `INTEGER` | NO | - |
| `pending_approval_enabled` | `BOOLEAN` | NO | - |
| `pending_approval_hours_after` | `INTEGER` | NO | - |
| `campaign_deadline_enabled` | `BOOLEAN` | NO | - |
| `campaign_deadline_hours_before` | `INTEGER` | NO | - |
| `updated_at` | `DATETIME` | NO | - |

#### `notification_outbox`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | YES | FK -> `organizations.id` |
| `event_id` | `VARCHAR(128)` | NO | - |
| `event_type` | `VARCHAR(64)` | NO | - |
| `payload` | `JSONB` | NO | - |
| `status` | `VARCHAR(10)` | NO | - |
| `attempts` | `INTEGER` | NO | - |
| `available_at` | `DATETIME` | NO | - |
| `dispatched_at` | `DATETIME` | YES | - |
| `last_error` | `TEXT` | YES | - |
| `created_at` | `DATETIME` | NO | - |

**Indexes:** `ix_notification_outbox_organization_id` (organization_id); `ix_notification_outbox_pending` (status, available_at)

#### `notification_reminder_dispatches`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | FK -> `organizations.id` |
| `reminder_type` | `VARCHAR(64)` | NO | - |
| `resource_type` | `VARCHAR(64)` | NO | - |
| `resource_id` | `UUID` | NO | - |
| `schedule_version` | `VARCHAR(128)` | NO | - |
| `recipient_user_id` | `UUID` | NO | FK -> `users.id` |
| `sent_at` | `DATETIME` | NO | - |

**Indexes:** `ix_reminder_dispatch_resource` (resource_type, resource_id); `ix_notification_reminder_dispatches_organization_id` (organization_id)

### Other

#### `organization_approval_policies`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `organization_id` | `UUID` | NO | UNIQUE, FK -> `organizations.id` |
| `require_approval_for_members` | `BOOLEAN` | NO | - |
| `require_approval_for_admins` | `BOOLEAN` | NO | - |
| `updated_at` | `DATETIME` | NO | - |

#### `template_permissions`

| Column | Type | Nullable | Constraints / Foreign Keys |
|---|---|---|---|
| `id` | `UUID` | NO | PK |
| `template_id` | `UUID` | NO | FK -> `permission_templates.id` |
| `permission_id` | `UUID` | NO | FK -> `permissions.id` |
| `created_at` | `DATETIME` | NO | - |

**Indexes:** `ix_template_permissions_permission_id` (permission_id); `ix_template_permissions_template_id` (template_id)
