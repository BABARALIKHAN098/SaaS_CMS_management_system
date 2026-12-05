from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://portal:portal@localhost:5432/portal"
    secret_key: str = "replace-this-local-development-secret"
    allowed_origins: str = "http://localhost:3000"
    demo_password: str = "demo-only-change-me"
    app_version: str = "0.1.0"
    app_environment: Literal["development", "test", "production"] = "development"
    access_token_minutes: int = 15
    refresh_token_days: int = 7
    lockout_minutes: int = 15
    lockout_failures: int = 10
    rate_limit_attempts: int = 5
    rate_limit_window_seconds: int = 60

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @model_validator(mode="after")
    def reject_placeholder_secret_in_production(self) -> "Settings":
        if (
            self.app_environment == "production"
            and self.secret_key == "replace-this-local-development-secret"
        ):
            raise ValueError("SECRET_KEY must be configured in production")
        return self


settings = Settings()
