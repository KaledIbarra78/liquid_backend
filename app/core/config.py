"""Application settings loaded from environment variables (or a local .env file)."""

from enum import StrEnum
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class RepositoryBackend(StrEnum):
    """Available persistence implementations for the customer repository."""

    SQLALCHEMY = "sqlalchemy"
    MEMORY = "memory"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "LiquidMX Customers API"
    DATABASE_URL: str = "sqlite:///./app.db"
    REPOSITORY_BACKEND: RepositoryBackend = RepositoryBackend.SQLALCHEMY


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance so env vars are read only once."""
    return Settings()
