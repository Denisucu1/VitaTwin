"""Centralized settings for VitaTwin (SQLite locally, PostgreSQL+pgvector in Docker)."""
from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "VitaTwin Digital Health API"
    app_version: str = "0.1.0"

    database_url: str = "sqlite:///./vitatwin.db"
    redis_url: str = "redis://localhost:6381/0"

    jwt_secret: str = "vitatwin-dev-jwt-secret-change-in-production-32-bytes"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    # Secret seed used to derive a valid 32-byte AES/Fernet key for encrypting sensitive medical notes
    field_encryption_secret: str = "vitatwin-dev-aes-fernet-encryption-secret"

    # Optional 100% Free AI providers (falls back to grounded clinical templates when empty)
    gemini_api_key: str = ""
    groq_api_key: str = ""
    ollama_base_url: str = ""
    ollama_model: str = "llama3.2"

    cors_origins: list[str] = [
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith("postgresql")

    @property
    def active_ai_provider(self) -> str:
        if self.gemini_api_key:
            return "gemini"
        if self.groq_api_key:
            return "groq"
        if self.ollama_base_url:
            return "ollama"
        return "deterministic-clinical"


settings = Settings()
