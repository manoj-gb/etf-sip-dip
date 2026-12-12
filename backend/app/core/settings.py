"""Process settings. Secrets come from the environment only."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_secret_key: str = "dev-only-change-me"
    admin_password: str = "dev-only-change-me"
    viewer_password: str = ""
    api_key: str = ""
    totp_secret: str = ""
    storage: Literal["memory", "postgres"] = "postgres"
    database_url: str = "postgresql+asyncpg://insider:insider@localhost:5432/insider"
    database_url_sync: str = "postgresql+psycopg://insider:insider@localhost:5432/insider"
    config_dir: str = "config"
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    discord_webhook_url: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_to: str = ""
    typesafe_api_key: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
