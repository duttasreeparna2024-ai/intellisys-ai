from __future__ import annotations

import os
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[3]
ML_ARTIFACTS_DIR = ROOT_DIR / "ml" / "artifacts"
LOCAL_AGENT_DIR = ROOT_DIR / "local-agent"
RUNTIME_UPLOADS_DIR = ROOT_DIR / "backend" / "runtime_uploads"
QUARANTINE_VAULT_DIR = ROOT_DIR / "backend" / "quarantine_vault"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "IntelliSys AI"
    APP_VERSION: str = "2.4.0"
    ENVIRONMENT: str = "development"
    DATABASE_URL: str = f"sqlite:///{(ROOT_DIR / 'intellisys.db').as_posix()}"
    SECRET_KEY: str = "intellisys-dev-secret-key-change-in-production-2026"
    AGENT_PAIRING_TOKEN: str = "intellisys-local-dev-token-2026"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173"
    MAX_UPLOAD_BYTES: int = 10 * 1024 * 1024  # 10 MB
    TELEMETRY_INTERVAL_SECONDS: float = 1.0
    DATA_RETENTION_DAYS: int = 30

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()

# Ensure runtime directories exist outside web-served roots
RUNTIME_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
QUARANTINE_VAULT_DIR.mkdir(parents=True, exist_ok=True)
ML_ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
