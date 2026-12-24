from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    APP_NAME: str = "SocialPilot"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    DEBUG: bool = True
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    FRONTEND_URL: str = "http://localhost:5173"
    FRONTEND_PUBLIC_URL: str = "http://localhost:5173"

    # Database
    DATABASE_URL: str = (
        "postgresql+psycopg://socialpilot_user:replace_with_local_password"
        "@localhost:5432/socialpilot_db"
    )
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 1800

    # Redis
    REDIS_URL: str = "redis://:replace_with_local_password@localhost:6379/0"
    REDIS_SOCKET_TIMEOUT: float = 5.0
    REDIS_CONNECT_TIMEOUT: float = 5.0
    REDIS_MAX_CONNECTIONS: int = 20

    # JWT Authentication
    JWT_SECRET_KEY: str = "dev-only-insecure-secret-key-must-be-32-bytes-minimum"
    JWT_ALGORITHM: str = "HS256"
    JWT_ISSUER: str = "socialpilot"
    JWT_AUDIENCE: str = "socialpilot-api"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Google OAuth / OIDC
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/api/v1/auth/google/callback"
    OAUTH_STATE_TTL_SECONDS: int = 600
    OAUTH_PENDING_REGISTRATION_TTL_SECONDS: int = 900

    # Cookies & CSRF / Proxy
    AUTH_COOKIE_NAME: str = "socialpilot_refresh_token"
    AUTH_COOKIE_SECURE: bool = False
    AUTH_COOKIE_SAMESITE: str = "lax"
    AUTH_COOKIE_PATH: str = "/api/v1/auth"
    AUTH_COOKIE_DOMAIN: str | None = None
    OAUTH_BIND_COOKIE_NAME: str = "socialpilot_oauth_bind"
    OAUTH_PENDING_COOKIE_NAME: str = "socialpilot_oauth_pending"
    TRUSTED_PROXIES: str = ""
    CSRF_TRUSTED_ORIGINS: str = ""

    # Session Cache
    SESSION_CACHE_TTL_SECONDS: int = 60

    # Rate Limiting
    LOGIN_MAX_ATTEMPTS: int = 5
    LOGIN_RATE_LIMIT_WINDOW_SECONDS: int = 900
    LOGIN_IP_MAX_ATTEMPTS: int = 25
    LOGIN_IP_RATE_LIMIT_WINDOW_SECONDS: int = 900
    REGISTER_MAX_ATTEMPTS: int = 5
    REGISTER_RATE_LIMIT_WINDOW_SECONDS: int = 3600
    OAUTH_INIT_MAX_ATTEMPTS: int = 10
    OAUTH_INIT_RATE_LIMIT_WINDOW_SECONDS: int = 60
    REFRESH_MAX_ATTEMPTS: int = 30
    REFRESH_RATE_LIMIT_WINDOW_SECONDS: int = 60
    REFRESH_INVALID_MAX_ATTEMPTS: int = 10
    REFRESH_INVALID_RATE_LIMIT_WINDOW_SECONDS: int = 300
    RATE_LIMIT_FAIL_OPEN: bool = True

    # Direct User Provisioning
    MEMBER_CREATE_RATE_LIMIT: int = 20
    MEMBER_CREATE_RATE_LIMIT_WINDOW_SECONDS: int = 3600

    # Local Media Storage
    MEDIA_ROOT: str = "media"
    MAX_LOGO_SIZE_BYTES: int = 2 * 1024 * 1024

    # Composio / Social Media Integrations
    COMPOSIO_API_KEY: str = ""
    COMPOSIO_LINKEDIN_AUTH_CONFIG_ID: str = ""
    COMPOSIO_INSTAGRAM_AUTH_CONFIG_ID: str = ""
    COMPOSIO_FACEBOOK_AUTH_CONFIG_ID: str = ""
    COMPOSIO_TWITTER_AUTH_CONFIG_ID: str = ""
    COMPOSIO_PINTEREST_AUTH_CONFIG_ID: str = ""
    COMPOSIO_CALLBACK_URL: str = "http://localhost:8000/api/v1/integrations/composio/callback"
    SOCIAL_ACCOUNT_SYNC_CACHE_TTL: int = 300
    SOCIAL_ACCOUNT_CONNECT_ATTEMPT_TTL_SECONDS: int = 600
    SOCIAL_ACCOUNT_CONNECT_RATE_LIMIT: int = 10
    SOCIAL_ACCOUNT_CONNECT_RATE_LIMIT_WINDOW_SECONDS: int = 300
    SOCIAL_ACCOUNT_SYNC_RATE_LIMIT: int = 15
    SOCIAL_ACCOUNT_SYNC_RATE_LIMIT_WINDOW_SECONDS: int = 300
    SOCIAL_ACCOUNT_RECONNECT_RATE_LIMIT: int = 10
    SOCIAL_ACCOUNT_RECONNECT_RATE_LIMIT_WINDOW_SECONDS: int = 300

    # Cloudinary Media Storage
    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY: str = ""
    CLOUDINARY_API_SECRET: str = ""
    CLOUDINARY_FOLDER: str = "socialpilot"

    # Celery & Publishing Engine
    CELERY_BROKER_URL: str = ""
    CELERY_RESULT_BACKEND: str = ""
    CELERY_WORKER_CONCURRENCY: int = 4
    CELERY_TASK_MAX_RETRIES: int = 3
    CELERY_BEAT_INTERVAL: int = 15
    CELERY_TASK_SOFT_TIME_LIMIT_SECONDS: int = 120
    CELERY_TASK_TIME_LIMIT_SECONDS: int = 180
    PUBLISHING_SCHEDULER_POLL_SECONDS: int = 15
    PUBLISHING_OUTBOX_POLL_SECONDS: int = 5
    PUBLISHING_MAINTENANCE_POLL_SECONDS: int = 60
    PUBLISHING_LOCK_TTL_SECONDS: int = 90
    PUBLISHING_MAX_RETRIES: int = 3
    PUBLISHING_RETRY_DELAYS_SECONDS: str = "30,120,600"
    PUBLISHING_MISSED_SCHEDULE_GRACE_MINUTES: int = 60
    PUBLISHING_RECURRENCE_HORIZON_DAYS: int = 14
    PUBLISHING_RECURRENCE_MAX_MISSED_CATCHUP: int = 1
    PUBLISHING_ACCOUNT_RATE_LIMIT: int = 30
    PUBLISHING_ACCOUNT_RATE_WINDOW_SECONDS: int = 3600
    PUBLISHING_PLATFORM_RATE_LIMIT: int = 100
    PUBLISHING_PLATFORM_RATE_WINDOW_SECONDS: int = 3600
    PUBLISHING_PROVIDER_APP_RATE_LIMIT: int = 300
    PUBLISHING_PROVIDER_APP_RATE_WINDOW_SECONDS: int = 3600
    PUBLISHING_COMPOSIO_RATE_LIMIT: int = 500
    PUBLISHING_COMPOSIO_RATE_WINDOW_SECONDS: int = 3600

    # Analytics & Reporting
    ANALYTICS_SYNC_INTERVAL_SECONDS: int = 21600
    ANALYTICS_REFRESH_COOLDOWN_SECONDS: int = 900
    ANALYTICS_CACHE_TTL_SECONDS: int = 300
    ANALYTICS_HISTORICAL_BACKFILL_MAX_DAYS: int = 90
    ANALYTICS_ACCOUNT_RATE_LIMIT: int = 20
    ANALYTICS_ACCOUNT_RATE_WINDOW_SECONDS: int = 3600
    REPORTS_ROOT: str = "media/reports"
    REPORTS_RETENTION_DAYS: int = 30
    REPORTS_MAX_ROWS: int = 5000

    # Notifications & Real-Time Updates
    NOTIFICATION_RETENTION_DAYS: int = 90
    NOTIFICATION_CLEANUP_BATCH_SIZE: int = 500
    NOTIFICATION_REMINDER_POLL_SECONDS: int = 60
    NOTIFICATION_OUTBOX_POLL_SECONDS: int = 5
    NOTIFICATION_UNREAD_CACHE_TTL_SECONDS: int = 300
    NOTIFICATION_RATE_LIMIT: int = 120
    NOTIFICATION_RATE_LIMIT_WINDOW_SECONDS: int = 60
    NOTIFICATION_WEBSOCKET_HEARTBEAT_SECONDS: int = 25

    @property
    def effective_celery_broker_url(self) -> str:
        """Return configured Celery broker URL, defaulting to Redis DB 0."""
        if self.CELERY_BROKER_URL.strip():
            return self.CELERY_BROKER_URL.strip()
        base = self.REDIS_URL.rstrip("/")
        if base.rsplit("/", 1)[-1].isdigit():
            return f"{base.rsplit('/', 1)[0]}/0"
        return f"{base}/0"

    @property
    def effective_celery_result_backend(self) -> str:
        """Return configured Celery result backend URL, defaulting to Redis DB 1."""
        if self.CELERY_RESULT_BACKEND.strip():
            return self.CELERY_RESULT_BACKEND.strip()
        base = self.REDIS_URL.rstrip("/")
        if base.rsplit("/", 1)[-1].isdigit():
            return f"{base.rsplit('/', 1)[0]}/1"
        return f"{base}/1"

    @property
    def publishing_retry_delays(self) -> list[int]:
        """Return ordered retry delays in seconds."""
        delays: list[int] = []
        for part in self.PUBLISHING_RETRY_DELAYS_SECONDS.split(","):
            part = part.strip()
            if part:
                try:
                    delays.append(max(int(part), 1))
                except ValueError:
                    continue
        return delays or [30, 120, 600]

    @property
    def cloudinary_enabled(self) -> bool:
        """Return whether Cloudinary credentials are configured."""
        return bool(
            self.CLOUDINARY_CLOUD_NAME.strip()
            and self.CLOUDINARY_API_KEY.strip()
            and self.CLOUDINARY_API_SECRET.strip()
        )

    @property
    def trusted_proxy_list(self) -> set[str]:
        """Return configured trusted proxy IPs."""
        return {ip.strip() for ip in self.TRUSTED_PROXIES.split(",") if ip.strip()}

    @property
    def csrf_allowed_origins(self) -> set[str]:
        """Return origins permitted for cookie-authenticated state-changing requests."""
        origins = {self.FRONTEND_URL.rstrip("/")}
        for origin in self.CSRF_TRUSTED_ORIGINS.split(","):
            cleaned = origin.strip().rstrip("/")
            if cleaned:
                origins.add(cleaned)
        return origins

    @property
    def google_oauth_enabled(self) -> bool:
        """Return whether Google OAuth credentials are configured."""
        return bool(self.GOOGLE_CLIENT_ID.strip() and self.GOOGLE_CLIENT_SECRET.strip())

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        """Enforce strict security settings when running in production."""
        if self.APP_ENV.lower() == "production":
            insecure_markers = ("dev-only", "replace_with", "changeme", "secret")
            key_lower = self.JWT_SECRET_KEY.lower()
            if len(self.JWT_SECRET_KEY) < 32 or any(m in key_lower for m in insecure_markers):
                raise ValueError(
                    "JWT_SECRET_KEY must be at least 32 characters and must not use a placeholder in production."
                )
            if not self.AUTH_COOKIE_SECURE:
                raise ValueError("AUTH_COOKIE_SECURE must be true in production.")
            if "*" in self.csrf_allowed_origins:
                raise ValueError("Wildcard CORS/CSRF origins are forbidden in production.")
        return self

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
