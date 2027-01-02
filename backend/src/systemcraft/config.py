from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    app_name: str = "SystemCraft"
    app_version: str = "0.1.0"
    log_level: str = "INFO"
    frontend_origin: str = "http://localhost:5173"
    database_url: str

    jwt_secret: str = Field(min_length=32)
    access_token_ttl_minutes: int = 15
    refresh_token_ttl_days: int = 7
    access_cookie_name: str = "sc_access"
    refresh_cookie_name: str = "sc_refresh"
    session_cookie_secure: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
