from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]
WORKSPACE_ROOT = BACKEND_ROOT.parent

DEV_DEFAULT_SECRET = "dev-only-secret-change-in-production-prompt-to-circuit-ai"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=[str(WORKSPACE_ROOT / ".env"), str(BACKEND_ROOT / ".env")],
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Prompt-to-Circuit AI"
    APP_ENV: str = "development"
    DEBUG: bool = False
    SECRET_KEY: str = DEV_DEFAULT_SECRET
    # Fernet key (32 url-safe base64-encoded bytes) for encrypting user LLM API keys in Supabase.
    API_KEY_ENCRYPTION_KEY: str = ""
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,https://prompt-circuit.vercel.app"

    # Supabase (URL, Anon/Publishable key, and Service/Secret key — sole persistence & auth layer)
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

    # External Hardware Tool Binaries
    ARDUINO_CLI_PATH: str = "arduino-cli"
    NGSPICE_PATH: str = "ngspice"
    KICAD_CLI_PATH: str = "kicad-cli"
    TOOL_TIMEOUT_SECONDS: int = 30
    MAX_UPLOAD_MB: int = 10

    # Rate limits (requests per minute per user)
    RATE_LIMIT_GENERATE_PER_MIN: int = 6
    RATE_LIMIT_COMPILE_PER_MIN: int = 10
    RATE_LIMIT_SIM_PER_MIN: int = 10
    RATE_LIMIT_ASSISTANT_PER_MIN: int = 20

    @property
    def cors_origin_list(self) -> List[str]:
        origins = [o.strip().rstrip("/") for o in self.CORS_ORIGINS.split(",") if o.strip()]
        for required in ("https://prompt-circuit.vercel.app", "http://localhost:5173", "http://127.0.0.1:5173"):
            if required not in origins:
                origins.append(required)
        return origins

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.strip().lower() in ("production", "prod")

    @property
    def supabase_ready(self) -> bool:
        return bool(self.SUPABASE_URL.strip() and self.SUPABASE_ANON_KEY.strip() and self.SUPABASE_SERVICE_ROLE_KEY.strip())

    def validate_production_secrets(self) -> None:
        """Fail fast in production if default/missing secrets are detected."""
        if not self.is_production:
            return
        if not self.SECRET_KEY or self.SECRET_KEY == DEV_DEFAULT_SECRET or len(self.SECRET_KEY) < 24:
            raise RuntimeError(
                "Refusing to start in production with missing, weak, or default SECRET_KEY. "
                "Set a strong random SECRET_KEY environment variable."
            )
        if not self.API_KEY_ENCRYPTION_KEY.strip():
            raise RuntimeError(
                "Refusing to start in production without API_KEY_ENCRYPTION_KEY. "
                "Generate one with: python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\""
            )
        if not self.supabase_ready:
            raise RuntimeError(
                "Refusing to start in production without SUPABASE_URL, SUPABASE_ANON_KEY, and SUPABASE_SERVICE_ROLE_KEY."
            )


@lru_cache()
def get_settings() -> Settings:
    return Settings()
