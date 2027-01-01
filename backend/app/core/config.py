import json
from typing import Annotated, Any

from pydantic import BeforeValidator, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def parse_cors_origins(v: Any) -> list[str]:
    """Parses CORS origins from either a JSON array string, a comma-separated string, or a list."""
    if isinstance(v, str):
        v = v.strip()
        if v.startswith("[") and v.endswith("]"):
            try:
                parsed = json.loads(v)
                return [str(item).strip() for item in parsed if str(item).strip()]
            except json.JSONDecodeError:
                pass
        return [origin.strip() for origin in v.split(",") if origin.strip()]
    if isinstance(v, (list, tuple, set)):
        return [str(item).strip() for item in v if str(item).strip()]
    return ["*"]


class Settings(BaseSettings):
    """
    Enterprise Application Settings using Pydantic Settings v2.
    Validates environment variables, sanitizes database connection URLs for asyncpg,
    and exposes granular connection pool tuning for serverless PostgreSQL (e.g. Neon).
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # General Project Metadata
    PROJECT_NAME: str = "Sentinel Webhook & Event Dispatch Engine"
    VERSION: str = "0.1.0"
    ENVIRONMENT: str = Field(
        default="development", description="development | testing | production"
    )
    LOG_LEVEL: str = Field(default="INFO", description="DEBUG | INFO | WARNING | ERROR | CRITICAL")

    # Security & CORS
    SECRET_KEY: str = Field(
        default="development-secret-key-change-in-production-12345678",
        min_length=16,
        description="Master secret key for internal token and HMAC signing fallback",
    )
    ALLOWED_HOSTS: list[str] = ["*"]
    CORS_ORIGINS: Annotated[list[str], BeforeValidator(parse_cors_origins)] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ]

    # Database Configuration & Pool Tuning (Optimized for Neon / Supabase / AWS RDS)
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://postgres:postgrespassword@localhost:5432/sentinel_db",
        description="PostgreSQL async connection string using asyncpg driver",
    )
    DB_POOL_SIZE: int = Field(default=10, ge=1, le=50, description="Base connection pool size")
    DB_MAX_OVERFLOW: int = Field(default=20, ge=0, le=100, description="Max overflow connections")
    DB_POOL_TIMEOUT: float = Field(
        default=30.0, description="Pool connection acquisition timeout in seconds"
    )
    DB_POOL_RECYCLE: int = Field(
        default=1800,
        description="Recycle connections after 30 mins to prevent stale dropouts from serverless Postgres (Neon)",
    )
    DB_ECHO: bool = Field(default=False, description="Log generated SQL statements")

    # Redis & Broker Configuration
    REDIS_URL: str = Field(
        default="redis://localhost:6379/0", description="Redis cache and state URL"
    )
    CELERY_BROKER_URL: str = Field(
        default="redis://localhost:6379/1", description="Celery message broker URL"
    )

    # Outbound Dispatch Resilience Policies
    MAX_DISPATCH_RETRIES: int = Field(default=5, ge=1, le=10)
    INITIAL_RETRY_DELAY_SECONDS: float = Field(default=2.0, ge=0.5)
    MAX_RETRY_DELAY_SECONDS: float = Field(default=60.0, le=3600.0)
    HTTP_CONNECT_TIMEOUT_SECONDS: float = Field(default=2.0, ge=0.5, le=10.0)
    HTTP_READ_TIMEOUT_SECONDS: float = Field(default=5.0, ge=1.0, le=30.0)
    SSRF_PROTECTION_ENABLED: bool = Field(default=True)

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def assemble_async_db_url(cls, v: str) -> str:
        if not isinstance(v, str):
            return v
        url = v.strip()
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql+asyncpg://", 1)
        elif url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
        # asyncpg rejects libpq-only query params like sslmode and channel_binding
        url = url.replace("sslmode=require", "ssl=require")
        url = url.replace("&channel_binding=require", "").replace("channel_binding=require&", "")
        if url.endswith("?channel_binding=require"):
            url = url[: -len("?channel_binding=require")]
        return url

    @property
    def is_development(self) -> bool:
        return self.ENVIRONMENT.lower() == "development"

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() == "production"

    @property
    def is_testing(self) -> bool:
        return self.ENVIRONMENT.lower() == "testing"


settings = Settings()
