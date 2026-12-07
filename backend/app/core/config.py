"""Configuración validada de la aplicación (variables de entorno / .env)."""

from __future__ import annotations

from functools import lru_cache

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

INSECURE_KEYS = {"", "CAMBIAR_POR_UNA_CLAVE_ALEATORIA", "changeme", "dev-key"}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    data_source: str = "demo"
    database_url: str = "sqlite:///./smartphone_sales.db"
    api_key: SecretStr = SecretStr("")
    cors_origins: str = "http://localhost:8501"
    log_level: str = "INFO"
    aws_region: str = "us-east-1"
    s3_bucket: str = ""

    @field_validator("app_env")
    @classmethod
    def _env(cls, v: str) -> str:
        if v not in {"development", "test", "production"}:
            raise ValueError("APP_ENV debe ser development, test o production")
        return v

    @field_validator("data_source")
    @classmethod
    def _source(cls, v: str) -> str:
        if v not in {"demo", "pos", "mx"}:
            raise ValueError("DATA_SOURCE debe ser 'demo', 'pos' o 'mx'")
        return v

    @model_validator(mode="after")
    def _production_rules(self) -> Settings:
        if self.app_env == "production":
            key = self.api_key.get_secret_value()
            if key in INSECURE_KEYS or len(key) < 24:
                raise ValueError("En producción API_KEY debe ser aleatoria y de al menos 24 caracteres")
            if self.database_url.startswith("sqlite"):
                raise ValueError("En producción se requiere PostgreSQL (DATABASE_URL postgresql+psycopg://...)")
        return self

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def safe_database_url(self) -> str:
        """URL sin contraseña, apta para logs y respuestas."""
        from sqlalchemy.engine import make_url

        return make_url(self.database_url).render_as_string(hide_password=True)


@lru_cache
def get_settings() -> Settings:
    return Settings()
