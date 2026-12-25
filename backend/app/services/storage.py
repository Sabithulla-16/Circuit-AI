from __future__ import annotations

from pathlib import Path
from typing import Optional

from app.core.config import get_settings


def save_local_file(relative_key: str, content: bytes) -> str:
    """Save file safely under configured LOCAL_DATA_DIR/storage."""
    settings = get_settings()
    base = settings.storage_dir.resolve()
    target = (base / relative_key).resolve()
    if not str(target).startswith(str(base)):
        raise ValueError("Invalid storage key path traversal detected.")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)
    return relative_key


def read_local_file(relative_key: str) -> Optional[bytes]:
    settings = get_settings()
    base = settings.storage_dir.resolve()
    target = (base / relative_key).resolve()
    if not str(target).startswith(str(base)) or not target.exists():
        return None
    return target.read_bytes()
