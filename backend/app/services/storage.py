from __future__ import annotations

import logging
import mimetypes
from pathlib import Path
from typing import Optional

from app.core.config import get_settings
from app.services.supabase_client import get_supabase_client

logger = logging.getLogger(__name__)


def save_local_file(relative_key: str, content: bytes, content_type: Optional[str] = None) -> str:
    """
    Save artifact locally under LOCAL_DATA_DIR/storage for fast reads AND
    mirror to Supabase Storage private bucket when SUPABASE_URL + service key are configured.
    """
    settings = get_settings()
    base = settings.storage_dir.resolve()
    target = (base / relative_key).resolve()
    if not str(target).startswith(str(base)):
        raise ValueError("Invalid storage key path traversal detected.")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)

    # Mirror to Supabase Storage using service/secret key
    sb = get_supabase_client()
    if sb.has_service_key:
        mime = content_type or mimetypes.guess_type(relative_key)[0] or "application/octet-stream"
        try:
            sb.storage_upload(settings.SUPABASE_STORAGE_BUCKET_PRIVATE, relative_key, content, mime)
        except Exception as exc:
            logger.warning("Supabase Storage mirror skipped for %s: %s", relative_key, exc)
    return relative_key


def read_local_file(relative_key: str) -> Optional[bytes]:
    settings = get_settings()
    base = settings.storage_dir.resolve()
    target = (base / relative_key).resolve()
    if not str(target).startswith(str(base)) or not target.exists():
        return None
    return target.read_bytes()
