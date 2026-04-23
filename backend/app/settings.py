from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str
    redis_url: str

    jwt_issuer: str
    jwt_audience: str
    jwt_secret: str
    jwt_expire_minutes: int = 60 * 24 * 7

    google_client_id: str | None = None

    fcm_service_account_json_b64: str | None = None

    ollama_base_url: str = "http://host.docker.internal:11434"
    ollama_model: str = "gpt-oss:20b"


settings = Settings()  # singleton

