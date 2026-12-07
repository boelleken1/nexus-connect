from functools import lru_cache

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.version import VERSION


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Nexus Connect"
    app_version: str = VERSION
    build_number: str = "dev"
    environment: str = "development"
    log_level: str = "INFO"

    mongo_uri: str = "mongodb://127.0.0.1:27018"
    mongo_db: str = "nexus_connect"

    jwt_secret: str = ""
    jwt_expire_minutes: int = Field(default=60, ge=5, le=1440)

    cors_origins: str = "http://localhost:5173"

    eh_mode: str = Field(default="mock", pattern="^(mock|real)$")
    poll_interval_seconds: int = Field(default=10, ge=2, le=300)

    agent_token_expire_minutes: int = Field(default=720, ge=15, le=10080)
    agent_countdown_seconds: int = Field(default=10, ge=1, le=60)
    agent_job_ttl_seconds: int = Field(default=120, ge=10, le=3600)
    agent_prepare_grace_seconds: int = Field(default=60, ge=10, le=600)
    agent_confirm_timeout_seconds: int = Field(default=600, ge=30, le=3600)

    rate_limit_per_minute: int = Field(default=240, ge=10)
    login_rate_limit_per_minute: int = Field(default=10, ge=1)

    google_client_id: str | None = None
    apple_client_id: str | None = None
    apple_redirect_uri: str | None = None
    sso_allow_signup: bool = False
    sso_nonce_ttl_seconds: int = Field(default=300, ge=30, le=3600)

    bootstrap_username: str | None = None
    bootstrap_password: str | None = None

    @property
    def cors_list(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    @field_validator("jwt_secret")
    @classmethod
    def secret_is_long_or_empty(cls, value: str) -> str:
        if value and len(value) < 32:
            raise ValueError("JWT_SECRET must be at least 32 characters, or left empty to auto-generate")
        return value

    @field_validator("google_client_id", "apple_client_id", "apple_redirect_uri", mode="before")
    @classmethod
    def blank_is_unset(cls, value):
        return value or None

    @model_validator(mode="after")
    def production_guards(self) -> "Settings":
        if self.is_production and self.eh_mode == "mock":
            raise ValueError("EH_MODE=mock is not allowed when ENVIRONMENT=production")
        if self.is_production and "*" in self.cors_list:
            raise ValueError("Wildcard CORS origins are not allowed in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
