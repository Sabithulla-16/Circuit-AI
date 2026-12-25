from __future__ import annotations

import logging
import mimetypes
from typing import Optional

from app.core.config import get_settings
from app.services.supabase_client import get_supabase_client

logger = logging.getLogger(__name__)


def save_local_file(relative_key: str, content: bytes, content_type: Optional[str] = None) -> str:
    """
    Upload artifact/export directly to Supabase Storage private bucket (no local disk persistence).
    """
    settings = get_settings()
    sb = get_supabase_client()
    if not sb.has_service_key:
        raise RuntimeError("Supabase Storage is not configured (missing SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY).")
    mime = content_type or mimetypes.guess_type(relative_key)[0] or "application/octet-stream"
    ok = sb.storage_upload(settings.SUPABASE_STORAGE_BUCKET_PRIVATE, relative_key, content, mime)
    if not ok:
        raise RuntimeError(f"Failed to upload '{relative_key}' to Supabase Storage.")
    return relative_key


def read_local_file(relative_key: str) -> Optional[bytes]:
    """
    Download artifact/export directly from Supabase Storage private bucket (no local disk reads).
    """
    settings = get_settings()
    sb = get_supabase_client()
    if not sb.has_service_key:
        return None
    return sb.storage_download(settings.SUPABASE_STORAGE_BUCKET_PRIVATE, relative_key)
