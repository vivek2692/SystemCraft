from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    app_name: str = "SystemCraft"
    app_version: str = "0.1.0"
    log_level: str = "INFO"
    frontend_origin: str = "http://localhost:5173"


def get_settings() -> Settings:
    return Settings()
