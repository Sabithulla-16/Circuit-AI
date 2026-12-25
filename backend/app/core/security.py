from __future__ import annotations

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings


def _get_fernet() -> Fernet:
    """
    Build a Fernet cipher from API_KEY_ENCRYPTION_KEY in env.
    In development only, if API_KEY_ENCRYPTION_KEY is empty, derives a deterministic
    32-byte key from SECRET_KEY so local dev stays usable; production enforces explicit key.
    """
    settings = get_settings()
    raw_key = settings.API_KEY_ENCRYPTION_KEY.strip()
    if raw_key:
        try:
            return Fernet(raw_key.encode("utf-8"))
        except Exception as exc:
            raise RuntimeError(
                "Invalid API_KEY_ENCRYPTION_KEY format. Expected a valid Fernet key "
                "(generate via `Fernet.generate_key().decode()`)."
            ) from exc

    if settings.is_production:
        raise RuntimeError("API_KEY_ENCRYPTION_KEY must be set in production.")

    derived = base64.urlsafe_b64encode(hashlib.sha256(settings.SECRET_KEY.encode("utf-8")).digest())
    return Fernet(derived)


def encrypt_api_key(plain_key: str) -> str:
    """Encrypt a user's LLM API key using Fernet (AES-128-CBC + HMAC-SHA256)."""
    return _get_fernet().encrypt(plain_key.strip().encode("utf-8")).decode("utf-8")


def decrypt_api_key(encrypted_key: str) -> str:
    """Decrypt a stored user LLM API key strictly in memory for outbound provider calls."""
    try:
        return _get_fernet().decrypt(encrypted_key.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise RuntimeError(
            "Unable to decrypt stored API key. Check that API_KEY_ENCRYPTION_KEY matches the key used to save it."
        ) from exc


def hash_api_key(plain_key: str) -> str:
    """Compute a non-reversible SHA-256 fingerprint hash of the API key."""
    return hashlib.sha256(plain_key.strip().encode("utf-8")).hexdigest()


def mask_api_key(plain_key: str) -> str:
    s = (plain_key or "").strip()
    if not s:
        return ""
    if len(s) <= 8:
        return "••••••••"
    return f"{s[:4]}••••{s[-4:]}"
