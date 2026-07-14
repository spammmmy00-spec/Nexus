"""
Central application configuration.

All environment-specific values (DB URL, provider credentials, API keys) are
loaded here from environment variables / .env, and nowhere else. Modules
should import `settings` from here rather than reading os.environ directly.
"""
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # App
    APP_NAME: str = "Nexus Communication Engine"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # Database
    DATABASE_URL: str = "sqlite:///./nce.db"

    # Security — API keys that our OWN clients (web/mobile/future apps) use to call NCE.
    # Not to be confused with MediaTel's credentials, which live in the provider layer.
    NCE_API_KEYS: str = "change-me-local-dev-key"

    # MediaTel provider
    MEDIATEL_BASE_URL: str = "https://api.mediatel.example.com"
    MEDIATEL_API_KEY: str = ""
    MEDIATEL_SENDER_ID: str = "NCE"
    MEDIATEL_TIMEOUT_SECONDS: int = 15
    MEDIATEL_MOCK_MODE: bool = True

    # Logging
    LOG_LEVEL: str = "INFO"

    @property
    def api_keys_list(self) -> List[str]:
        return [k.strip() for k in self.NCE_API_KEYS.split(",") if k.strip()]


@lru_cache
def get_settings() -> Settings:
    """Cached settings instance — one load per process."""
    return Settings()


settings = get_settings()
