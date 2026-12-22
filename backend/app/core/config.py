from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Database
    DB_HOST: str = "localhost"
    DB_PORT: str = "5432"
    DB_NAME: str = "aurora_int"
    DB_USER: str = "postgres"
    DB_PASSWORD: str = ""
    DB_SSLMODE: str = "prefer"

    # Server
    PORT: int = 8000
    DEBUG: bool = False
    CORS_ORIGIN: str = "http://localhost:3000"

    # AI — server-side only, never exposed to the frontend bundle
    CLAUDE_API_KEY: str = ""
    # The aurora-score Claude nudge is shared by every viewer, so its cost is fixed per hour, not
    # per user. It runs at most this often; ticks in between reuse the last adjustment.
    AI_ADJUSTMENT_INTERVAL_SECONDS: int = 300
    # /api/ai/chat: pass holders are unlimited. Everyone else gets this many messages per rolling
    # 24h (keyed by account, else client IP), plus a global free-tier ceiling that caps spend even
    # if per-client keys are spoofed. 0 disables free chat entirely.
    AI_CHAT_FREE_DAILY_LIMIT: int = 5
    AI_CHAT_FREE_GLOBAL_DAILY_LIMIT: int = 500
    AI_CHAT_MAX_MESSAGE_CHARS: int = 1000

    # Scheduler / history
    SNAPSHOT_INTERVAL_SECONDS: int = 50
    HISTORY_RAW_RETENTION_DAYS: int = Field(default=7, ge=1)

    # Default location (Rovaniemi, Finland)
    DEFAULT_LAT: float = 66.5
    DEFAULT_LON: float = 25.7
    DEFAULT_CITY: str = "Rovaniemi, Finland"

    # Per-viewer locations (GET /api/dashboard/at). Weather for a place/grid cell is cached this long
    # (Kp, score and astronomy are recomputed on every request). At most LOCATION_FETCH_LIMIT_PER_MINUTE
    # upstream weather fetches happen per minute across all locations, which caps Open-Meteo usage
    # even if someone walks the coordinate grid.
    LOCATION_WEATHER_TTL_SECONDS: int = 300
    LOCATION_FETCH_LIMIT_PER_MINUTE: int = 30

    # Auth (JWT) — server-side only
    JWT_SECRET_KEY: str = "changeme-dev-secret"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_DAYS: int = 30
    SIGNUP_TOKEN_EXPIRE_HOURS: int = 48
    # Free viewers get premium dashboard data for this long after each page load (a preview ticket,
    # POST /api/auth/preview-ticket), then the premium widgets lock. 0 disables the preview.
    PREMIUM_PREVIEW_SECONDS: int = 50
    # After a preview ends, that browser can't start another for this long (an HttpOnly cookie set
    # when the ticket is minted), so a refresh doesn't immediately unlock the widgets again.
    PREMIUM_PREVIEW_COOLDOWN_SECONDS: int = 600

    # Stripe — server-side only; passes are one-time purchases, not subscriptions
    STRIPE_SECRET_KEY: str = ""
    STRIPE_PUBLISHABLE_KEY: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""
    STRIPE_PRICE_ID_DAY: str = ""
    STRIPE_PRICE_ID_3DAY: str = ""
    STRIPE_PRICE_ID_WEEK: str = ""

    # Where Stripe Checkout redirects back to after payment
    FRONTEND_URL: str = "http://localhost:3000"

    # Company tier. ADMIN_API_KEY gates /api/admin/*; empty disables those routes entirely (404).
    # BACKEND_PUBLIC_URL is where the iframe embed snippet points (the backend serves /embed/widget).
    ADMIN_API_KEY: str = ""
    BACKEND_PUBLIC_URL: str = "http://localhost:8000"

    # Server-rendered admin UI (/admin). Off by default: every /admin route 404s until enabled.
    # ADMIN_ALLOWED_IPS is an optional comma-separated list of IPs/CIDRs (empty = any). Behind a
    # reverse proxy the client address the app sees is the proxy's, so prefer enforcing it there.
    ADMIN_UI_ENABLED: bool = False
    ADMIN_ALLOWED_IPS: str = ""
    ADMIN_SESSION_HOURS: int = 8
    ADMIN_COOKIE_SECURE: bool = True

    @property
    def database_url(self) -> str:
        auth = self.DB_USER
        if self.DB_PASSWORD:
            auth += f":{self.DB_PASSWORD}"
        return f"postgresql+asyncpg://{auth}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"


settings = Settings()
