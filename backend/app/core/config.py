from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]
WORKSPACE_ROOT = BACKEND_ROOT.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=[str(WORKSPACE_ROOT / ".env"), str(BACKEND_ROOT / ".env")],
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Prompt-to-Circuit AI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "dev-only-secret-change-in-production-prompt-to-circuit-ai"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,https://prompt-circuit.vercel.app"

    # Auth: "supabase" or "local"
    AUTH_MODE: str = "local"

    # Supabase (URL, Anon/Publishable key, and Service/Secret key ONLY — no DATABASE_URL needed)
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_STORAGE_BUCKET_PRIVATE: str = "project-artifacts"
    SUPABASE_STORAGE_BUCKET_PUBLIC: str = "hardware-assets"

    # LLM Providers
    LLM_PROVIDER: str = "groq"
    LLM_FALLBACK_PROVIDER: str = "nvidia"

    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    GROQ_FAST_MODEL: str = "llama-3.1-8b-instant"
    GROQ_TIMEOUT_SECONDS: int = 45

    NVIDIA_API_KEY: str = ""
    NVIDIA_MODEL: str = "meta/llama-3.1-70b-instruct"
    NVIDIA_BASE_URL: str = "https://integrate.api.nvidia.com/v1"
    NVIDIA_TIMEOUT_SECONDS: int = 60

    # Redis & Celery
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_ENABLED: bool = False

    # External Hardware Tool Binaries
    ARDUINO_CLI_PATH: str = "arduino-cli"
    NGSPICE_PATH: str = "ngspice"
    KICAD_CLI_PATH: str = "kicad-cli"
    TOOL_TIMEOUT_SECONDS: int = 30
    MAX_UPLOAD_MB: int = 10

    # Local storage directory when Supabase Storage is not configured
    LOCAL_DATA_DIR: str = str(BACKEND_ROOT / "data")

    @property
    def cors_origin_list(self) -> List[str]:
        origins = [o.strip().rstrip("/") for o in self.CORS_ORIGINS.split(",") if o.strip()]
        # Always allow the deployed production frontend domain in addition to env-configured origins
        for required in ("https://prompt-circuit.vercel.app", "http://localhost:5173", "http://127.0.0.1:5173"):
            if required not in origins:
                origins.append(required)
        return origins

    @property
    def effective_database_url(self) -> str:
        # Supabase is accessed via REST API using SUPABASE_URL + keys (no DATABASE_URL).
        # Local SQLite database powers fast deterministic relational state on disk.
        data_dir = Path(self.LOCAL_DATA_DIR)
        data_dir.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{(data_dir / 'circuit_ai.db').as_posix()}"

    @property
    def effective_auth_mode(self) -> str:
        if self.AUTH_MODE.lower() == "supabase" and self.SUPABASE_URL and self.SUPABASE_ANON_KEY:
            return "supabase"
        return "local"

    @property
    def storage_dir(self) -> Path:
        p = Path(self.LOCAL_DATA_DIR) / "storage"
        p.mkdir(parents=True, exist_ok=True)
        return p


@lru_cache()
def get_settings() -> Settings:
    s = Settings()
    os.makedirs(s.LOCAL_DATA_DIR, exist_ok=True)
    return s
