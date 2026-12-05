from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://portal:portal@localhost:5432/portal"
    secret_key: str = "replace-this-local-development-secret"
    allowed_origin: str = "http://localhost:3000"
    demo_password: str = "demo-only-change-me"
    app_version: str = "0.1.0"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
