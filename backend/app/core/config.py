from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Health Tracker API"
    app_environment: str = "development"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "postgresql+psycopg://health_tracker:health_tracker@localhost:5432/health_tracker"
    log_level: str = "INFO"
    registration_enabled: bool = False

    # Replace this in every real deployment. It signs CSRF tokens;
    # session identifiers themselves are random and stored only as hashes.
    secret_key: str = "development-only-change-me-please-32-chars"
    session_ttl_hours: int = 24 * 14
    secure_cookies: bool = False
    session_cookie_name: str = "health_tracker_session"
    csrf_cookie_name: str = "health_tracker_csrf"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_production_security(self):
        if self.app_environment.lower() == "production":
            if (
                self.secret_key == "development-only-change-me-please-32-chars"
                or self.secret_key.lower().startswith("replace_with_")
                or len(self.secret_key) < 32
            ):
                raise ValueError("Set a unique SECRET_KEY of at least 32 characters in production")
            if not self.secure_cookies:
                raise ValueError("SECURE_COOKIES must be enabled in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
