from typing import Literal
from urllib.parse import urlsplit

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

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        if self.app_environment != "production":
            return self

        forbidden = {
            "replace-this-local-development-secret",
            "ci-placeholder-secret",
            "demo-only-change-me",
        }
        if len(self.secret_key.encode()) < 32 or self.secret_key.strip().lower() in forbidden:
            raise ValueError("SECRET_KEY must be configured in production")
        origins = [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]
        if not origins or not all(is_explicit_origin(origin) for origin in origins):
            raise ValueError("ALLOWED_ORIGINS must contain explicit HTTP or HTTPS origins")
        return self


def is_explicit_origin(value: str) -> bool:
    try:
        origin = urlsplit(value)
        return (
            origin.scheme in {"http", "https"}
            and bool(origin.hostname)
            and not origin.username
            and not origin.password
            and not origin.path
            and not origin.query
            and not origin.fragment
            and "*" not in value
        )
    except ValueError:
        return False


settings = Settings()
