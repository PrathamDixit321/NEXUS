"""Runtime configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


DEVELOPMENT_SECRET_KEY = "nexus-development-only-secret-change-before-production"
DEVELOPMENT_SYSTEM_API_KEY = "nexus-development-service-key-change-before-production"


class Settings(BaseSettings):
    """Application settings with development-safe defaults."""

    app_name: str = "Nexus API"
    app_version: str = "0.1.0"
    app_env: str = "development"
    debug: bool = False
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    trusted_hosts: str = "localhost,127.0.0.1"
    database_url: str = "sqlite:///./data/nexus.db"
    upload_dir: str = "./data/uploads"
    max_upload_size_mb: int = 50
    storage_backend: str = "local"
    supabase_url: str | None = None
    supabase_service_role_key: str | None = None
    supabase_storage_bucket: str = "documents"
    gemini_api_key: str | None = None
    openai_api_key: str | None = None

    # JWT Authentication Security Settings
    secret_key: str = DEVELOPMENT_SECRET_KEY
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    system_api_key: str = DEVELOPMENT_SYSTEM_API_KEY

    # Production Vector Database Configuration (Supports 'sqlite' or 'qdrant')
    vector_store_type: str = "sqlite"
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str | None = None
    qdrant_collection_name: str = "nexus_knowledge"

    # Optional Redis/RQ processing for slow document extraction and indexing.
    # Kept off locally so `uvicorn` remains self-contained during development.
    task_queue_enabled: bool = False
    redis_url: str = "redis://localhost:6379/0"
    document_queue_name: str = "document-processing"

    # Request throttling is enabled by the container deployment. It defaults
    # off locally to keep the test and developer feedback loops frictionless.
    rate_limit_enabled: bool = False
    rate_limit_login_per_minute: int = 10
    rate_limit_upload_per_minute: int = 20
    rate_limit_chat_per_minute: int = 60

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        """Return configured CORS origins as a cleaned list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def trusted_host_list(self) -> list[str]:
        """Return configured host names accepted by production HTTP middleware."""
        return [host.strip() for host in self.trusted_hosts.split(",") if host.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() in {"production", "prod"}

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        """Reject unsafe configuration before a production process starts."""
        if self.storage_backend not in {"local", "supabase"}:
            raise ValueError("STORAGE_BACKEND must be either 'local' or 'supabase'")
        if self.storage_backend == "supabase" and (not self.supabase_url or not self.supabase_service_role_key):
            raise ValueError("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are required for Supabase Storage")
        if not self.is_production:
            return self
        if self.debug:
            raise ValueError("DEBUG must be false in production")
        if self.secret_key == DEVELOPMENT_SECRET_KEY or len(self.secret_key) < 32:
            raise ValueError("SECRET_KEY must be a unique value of at least 32 characters in production")
        if self.system_api_key == DEVELOPMENT_SYSTEM_API_KEY or len(self.system_api_key) < 32:
            raise ValueError("SYSTEM_API_KEY must be a unique value of at least 32 characters in production")
        if "*" in self.cors_origin_list:
            raise ValueError("CORS_ORIGINS cannot allow every origin in production")
        if not self.trusted_host_list or "*" in self.trusted_host_list:
            raise ValueError("TRUSTED_HOSTS must be an explicit allowlist in production")
        return self

    @property
    def storage_path(self) -> Path:
        """Return the resolved local directory used for uploaded files."""
        return Path(self.upload_dir).resolve()


@lru_cache
def get_settings() -> Settings:
    """Create settings once per application process."""
    return Settings()
