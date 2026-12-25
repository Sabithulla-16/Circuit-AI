from __future__ import annotations

import shutil
import subprocess
from typing import Any, Dict

from app.core.config import get_settings


def _check_binary(name_or_path: str, version_args: list[str], fallbacks: list[str] | None = None) -> Dict[str, Any]:
    candidates = [name_or_path, *(fallbacks or [])]
    resolved = None
    for cand in candidates:
        if not cand:
            continue
        found = shutil.which(cand)
        if found:
            resolved = found
            break
    if not resolved:
        return {"available": False, "path": None, "version": None}
    try:
        proc = subprocess.run(
            [resolved, *version_args],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        out = (proc.stdout or proc.stderr or "").strip().splitlines()
        return {
            "available": True,
            "path": resolved,
            "version": out[0][:120] if out else "detected",
        }
    except Exception as exc:
        return {"available": False, "path": resolved, "version": f"error: {type(exc).__name__}"}


def get_system_capabilities() -> Dict[str, Any]:
    settings = get_settings()
    db_url = settings.effective_database_url
    return {
        "app_name": settings.APP_NAME,
        "env": settings.APP_ENV,
        "auth_mode": settings.effective_auth_mode,
        "database_backend": "supabase-rest+local-cache" if (settings.SUPABASE_URL and settings.SUPABASE_ANON_KEY) else "sqlite-dev-fallback",
        "supabase_configured": bool(settings.SUPABASE_URL and settings.SUPABASE_ANON_KEY),
        "storage_backend": (
            "supabase-storage"
            if (settings.SUPABASE_URL and settings.SUPABASE_SERVICE_ROLE_KEY)
            else "local-dev-fallback"
        ),
        "celery_enabled": settings.CELERY_ENABLED,
        "providers": {
            "primary": settings.LLM_PROVIDER,
            "fallback": settings.LLM_FALLBACK_PROVIDER,
            "groq": {
                "configured": bool(settings.GROQ_API_KEY),
                "model": settings.GROQ_MODEL,
            },
            "nvidia": {
                "configured": bool(settings.NVIDIA_API_KEY),
                "model": settings.NVIDIA_MODEL,
            },
        },
        "tools": {
            "arduino_cli": _check_binary(settings.ARDUINO_CLI_PATH, ["version"], ["arduino-cli", "/usr/local/bin/arduino-cli"]),
            "ngspice": _check_binary(settings.NGSPICE_PATH, ["--version"], ["ngspice", "/usr/bin/ngspice"]),
            "kicad_cli": _check_binary(settings.KICAD_CLI_PATH, ["version"], ["kicad-cli", "/usr/bin/kicad-cli"]),
        },
    }
