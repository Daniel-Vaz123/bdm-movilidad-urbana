"""
backend/app/core/config.py
--------------------------
Application settings read from environment variables via pydantic-settings.
A cached singleton is exposed through get_settings() for use as a FastAPI
dependency or as a plain import.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Relational engine ─────────────────────────────────────
    DB_ENGINE: Literal["postgresql", "sqlserver"] = "postgresql"

    # ── PostgreSQL ────────────────────────────────────────────
    POSTGRES_HOST: str = "postgres"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "bdm_movilidad"
    POSTGRES_USER: str = "bdm_user"
    POSTGRES_PASSWORD: str = "bdm_secret"

    # ── SQL Server / Azure SQL (optional) ─────────────────────
    # Full pyodbc connection string, e.g.:
    # "Driver={ODBC Driver 18 for SQL Server};Server=...;Database=...;Uid=...;Pwd=..."
    SQLSERVER_CONN_STR: str = ""

    # ── MongoDB (default) ─────────────────────────────────────
    MONGO_URI: str = (
        "mongodb://mongo_user:mongo_secret@mongodb:27017/"
        "bdm_movilidad?authSource=admin"
    )

    # ── Azure Cosmos DB for MongoDB API (optional override) ───
    # When set, takes precedence over MONGO_URI.
    COSMOS_URI: str = ""

    # ── Application ───────────────────────────────────────────
    API_BASE_URL: str = "http://localhost:8000"

    # ── Business logic ────────────────────────────────────────
    ON_TIME_TOLERANCE_MINUTES: float = Field(default=3.0, gt=0)

    # ── Seed ──────────────────────────────────────────────────
    SEED_SOURCE_FILE: str = ""

    # ── Frontend ──────────────────────────────────────────────
    VITE_AZURE_MAPS_KEY: str = ""

    # ── Derived helpers ───────────────────────────────────────
    @property
    def effective_mongo_uri(self) -> str:
        """Return Cosmos URI when set, otherwise the standard Mongo URI."""
        return self.COSMOS_URI if self.COSMOS_URI else self.MONGO_URI

    @property
    def mongo_db_name(self) -> str:
        """Parse the database name from the active Mongo URI."""
        uri = self.effective_mongo_uri
        # e.g. ...@host:27017/db_name?authSource=admin
        path_part = uri.rsplit("/", 1)[-1]
        return path_part.split("?")[0] or "bdm_movilidad"

    @field_validator("DB_ENGINE", mode="before")
    @classmethod
    def _normalise_engine(cls, v: str) -> str:
        return v.strip().lower()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the cached Settings singleton."""
    return Settings()