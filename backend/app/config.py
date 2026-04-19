from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://geolens:geolens_dev@127.0.0.1:5433/geolens"
    database_url_sync: str = "postgresql://geolens:geolens_dev@127.0.0.1:5433/geolens"
    redis_url: str = "redis://127.0.0.1:6379/0"

    google_places_api_key: str = ""

    embedding_model: str = "all-MiniLM-L6-v2"
    embedding_dim: int = 384

    weight_semantic: float = 0.50
    weight_distance: float = 0.30
    weight_preference: float = 0.20

    app_host: str = "0.0.0.0"
    app_port: int = 8000
    log_level: str = "info"

    # Ignore VITE_* and other keys when the same .env is shared with the frontend.
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def has_places_key(self) -> bool:
        return bool(self.google_places_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()
