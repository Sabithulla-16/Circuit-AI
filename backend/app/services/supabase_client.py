from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import get_settings

# Keep a tiny module-level logger
logger = logging.getLogger(__name__)


class SupabaseError(RuntimeError):
    """Raised when a Supabase REST, Auth, or Storage operation fails."""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.status_code = status_code


class SupabaseRestClient:
    """
    Supabase integration using ONLY SUPABASE_URL, SUPABASE_ANON_KEY, and SUPABASE_SERVICE_ROLE_KEY.
    Does NOT require a direct PostgreSQL DATABASE_URL connection string.
    Compatible with both legacy JWT keys and new sb_publishable_/sb_secret_ keys.
    """

    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def is_configured(self) -> bool:
        return bool(self.settings.SUPABASE_URL.strip() and self.settings.SUPABASE_ANON_KEY.strip())

    @property
    def has_service_key(self) -> bool:
        return bool(self.settings.SUPABASE_URL.strip() and self.settings.SUPABASE_SERVICE_ROLE_KEY.strip())

    def _base(self) -> str:
        return self.settings.SUPABASE_URL.strip().rstrip("/")

    def _headers(self, use_service_key: bool = False, user_token: Optional[str] = None) -> Dict[str, str]:
        api_key = (
            self.settings.SUPABASE_SERVICE_ROLE_KEY.strip()
            if (use_service_key and self.has_service_key)
            else self.settings.SUPABASE_ANON_KEY.strip()
        )
        headers: Dict[str, str] = {
            "apikey": api_key,
            "Content-Type": "application/json",
        }
        # Legacy JWT keys use Authorization: Bearer <key>; sb_secret_/sb_publishable_ keys are sent via apikey.
        bearer = user_token or (api_key if api_key.startswith("eyJ") else None)
        if bearer:
            headers["Authorization"] = f"Bearer {bearer}"
        return headers

    def verify_user_token(self, token: str) -> Optional[Dict[str, Any]]:
        if not self.is_configured:
            return None
        try:
            resp = httpx.get(
                f"{self._base()}/auth/v1/user",
                headers=self._headers(use_service_key=False, user_token=token),
                timeout=10,
            )
            if resp.status_code == 200:
                return resp.json()
            return None
        except Exception as exc:
            logger.warning("Supabase auth verification error: %s", exc)
            return None

    def sign_up(self, email: str, password: str, full_name: str = "") -> Dict[str, Any]:
        """Sign up a user via Supabase Auth (/auth/v1/signup) using only URL + anon/secret key."""
        # Use admin endpoint when service key is present so local/dev users are confirmed immediately.
        if self.has_service_key:
            admin_resp = httpx.post(
                f"{self._base()}/auth/v1/admin/users",
                headers=self._headers(use_service_key=True),
                json={
                    "email": email,
                    "password": password,
                    "email_confirm": True,
                    "user_metadata": {"full_name": full_name},
                },
                timeout=15,
            )
            if admin_resp.status_code in (200, 201):
                # Now sign in to get a real Supabase session access_token.
                return self.sign_in_with_password(email, password)
            if admin_resp.status_code == 422 or "already" in admin_resp.text.lower():
                raise ValueError("An account with this email already exists.")
            raise RuntimeError(f"Supabase signup failed ({admin_resp.status_code}): {admin_resp.text}")

        resp = httpx.post(
            f"{self._base()}/auth/v1/signup",
            headers=self._headers(use_service_key=False),
            json={"email": email, "password": password, "data": {"full_name": full_name}},
            timeout=15,
        )
        if resp.status_code not in (200, 201):
            raise RuntimeError(f"Supabase signup failed ({resp.status_code}): {resp.text}")
        return resp.json()

    def sign_in_with_password(self, email: str, password: str) -> Dict[str, Any]:
        """Sign in via Supabase Auth (/auth/v1/token?grant_type=password)."""
        resp = httpx.post(
            f"{self._base()}/auth/v1/token",
            params={"grant_type": "password"},
            headers=self._headers(use_service_key=False),
            json={"email": email, "password": password},
            timeout=15,
        )
        if resp.status_code != 200:
            raise ValueError("Invalid email or password.")
        return resp.json()

    def ping(self) -> Dict[str, Any]:
        """Lightweight connectivity check against Supabase REST/Auth endpoint using only URL + keys."""
        if not self.is_configured:
            return {"reachable": False, "reason": "SUPABASE_URL or SUPABASE_ANON_KEY not set"}
        try:
            resp = httpx.get(
                f"{self._base()}/auth/v1/settings",
                headers=self._headers(use_service_key=False),
                timeout=8,
            )
            return {
                "reachable": resp.status_code in (200, 401, 403),
                "status_code": resp.status_code,
            }
        except Exception as exc:
            return {"reachable": False, "reason": str(exc)}

    def rest_select(self, table: str, params: Optional[Dict[str, str]] = None, use_service_key: bool = True) -> List[Dict[str, Any]]:
        if not self.is_configured:
            return []
        resp = httpx.get(
            f"{self._base()}/rest/v1/{table}",
            headers=self._headers(use_service_key=use_service_key),
            params=params or {},
            timeout=15,
        )
        resp.raise_for_status()
        return resp.json()

    def rest_insert(self, table: str, row: Dict[str, Any], use_service_key: bool = True) -> Optional[Dict[str, Any]]:
        if not self.is_configured:
            return None
        headers = self._headers(use_service_key=use_service_key)
        headers["Prefer"] = "return=representation"
        resp = httpx.post(
            f"{self._base()}/rest/v1/{table}",
            headers=headers,
            json=row,
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
        return data[0] if isinstance(data, list) and data else data

    def rest_upsert(
        self,
        table: str,
        row: Dict[str, Any] | List[Dict[str, Any]],
        on_conflict: str = "id",
        use_service_key: bool = True,
    ) -> Any:
        if not self.is_configured or not self.has_service_key:
            return None
        headers = self._headers(use_service_key=use_service_key)
        headers["Prefer"] = "resolution=merge-duplicates,return=minimal"
        resp = httpx.post(
            f"{self._base()}/rest/v1/{table}",
            headers=headers,
            params={"on_conflict": on_conflict},
            json=row,
            timeout=20,
        )
        if resp.status_code not in (200, 201, 204):
            logger.warning("Supabase upsert %s failed (%s): %s", table, resp.status_code, resp.text[:300])
            return None
        return True

    def rest_delete(self, table: str, params: Dict[str, str], use_service_key: bool = True) -> bool:
        if not self.is_configured or not self.has_service_key:
            return False
        resp = httpx.delete(
            f"{self._base()}/rest/v1/{table}",
            headers=self._headers(use_service_key=use_service_key),
            params=params,
            timeout=15,
        )
        if resp.status_code not in (200, 204):
            logger.warning("Supabase delete %s failed (%s): %s", table, resp.status_code, resp.text[:200])
            return False
        return True

    def storage_upload(self, bucket: str, path_key: str, content: bytes, content_type: str = "application/octet-stream") -> bool:
        if not self.has_service_key:
            return False
        headers = self._headers(use_service_key=True)
        headers["Content-Type"] = content_type
        headers["x-upsert"] = "true"
        resp = httpx.post(
            f"{self._base()}/storage/v1/object/{bucket}/{path_key}",
            headers=headers,
            content=content,
            timeout=30,
        )
        if resp.status_code in (200, 201):
            return True
        logger.warning("Supabase storage upload failed (%s): %s", resp.status_code, resp.text[:200])
        return False

    def storage_download(self, bucket: str, path_key: str) -> Optional[bytes]:
        if not self.has_service_key:
            return None
        resp = httpx.get(
            f"{self._base()}/storage/v1/object/{bucket}/{path_key}",
            headers=self._headers(use_service_key=True),
            timeout=30,
        )
        if resp.status_code == 200:
            return resp.content
        logger.warning("Supabase storage download failed (%s): %s", resp.status_code, resp.text[:200])
        return None

    # ---- Strict CRUD methods (never swallow DB errors) ----
    def _require_service_key(self) -> None:
        if not self.has_service_key:
            raise SupabaseError(
                "Supabase is not configured (missing SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY).",
                status_code=503,
            )

    def rest_select_strict(
        self,
        table: str,
        params: Optional[Dict[str, str]] = None,
        use_service_key: bool = True,
    ) -> List[Dict[str, Any]]:
        if use_service_key:
            self._require_service_key()
        try:
            resp = httpx.get(
                f"{self._base()}/rest/v1/{table}",
                headers=self._headers(use_service_key=use_service_key),
                params=params or {},
                timeout=20,
            )
        except httpx.HTTPError as exc:
            raise SupabaseError(f"Supabase network error selecting {table}: {exc}", status_code=502) from exc
        if resp.status_code >= 400:
            raise SupabaseError(f"Supabase select {table} failed ({resp.status_code}): {resp.text[:300]}", status_code=resp.status_code)
        data = resp.json()
        return data if isinstance(data, list) else []

    def rest_insert_strict(
        self,
        table: str,
        row: Dict[str, Any],
        use_service_key: bool = True,
    ) -> Dict[str, Any]:
        if use_service_key:
            self._require_service_key()
        headers = self._headers(use_service_key=use_service_key)
        headers["Prefer"] = "return=representation"
        try:
            resp = httpx.post(
                f"{self._base()}/rest/v1/{table}",
                headers=headers,
                json=row,
                timeout=20,
            )
        except httpx.HTTPError as exc:
            raise SupabaseError(f"Supabase network error inserting {table}: {exc}", status_code=502) from exc
        if resp.status_code not in (200, 201):
            raise SupabaseError(f"Supabase insert {table} failed ({resp.status_code}): {resp.text[:300]}", status_code=resp.status_code)
        data = resp.json()
        if isinstance(data, list) and data:
            return data[0]
        return row

    def rest_update_strict(
        self,
        table: str,
        params: Dict[str, str],
        updates: Dict[str, Any],
        use_service_key: bool = True,
    ) -> List[Dict[str, Any]]:
        if use_service_key:
            self._require_service_key()
        headers = self._headers(use_service_key=use_service_key)
        headers["Prefer"] = "return=representation"
        try:
            resp = httpx.patch(
                f"{self._base()}/rest/v1/{table}",
                headers=headers,
                params=params,
                json=updates,
                timeout=20,
            )
        except httpx.HTTPError as exc:
            raise SupabaseError(f"Supabase network error updating {table}: {exc}", status_code=502) from exc
        if resp.status_code >= 400:
            raise SupabaseError(f"Supabase update {table} failed ({resp.status_code}): {resp.text[:300]}", status_code=resp.status_code)
        if not resp.text.strip():
            return []
        data = resp.json()
        return data if isinstance(data, list) else []

    def rest_upsert_strict(
        self,
        table: str,
        row: Dict[str, Any] | List[Dict[str, Any]],
        on_conflict: str = "id",
        use_service_key: bool = True,
    ) -> List[Dict[str, Any]]:
        if use_service_key:
            self._require_service_key()
        headers = self._headers(use_service_key=use_service_key)
        headers["Prefer"] = "resolution=merge-duplicates,return=representation"
        try:
            resp = httpx.post(
                f"{self._base()}/rest/v1/{table}",
                headers=headers,
                params={"on_conflict": on_conflict},
                json=row,
                timeout=25,
            )
        except httpx.HTTPError as exc:
            raise SupabaseError(f"Supabase network error upserting {table}: {exc}", status_code=502) from exc
        if resp.status_code not in (200, 201, 204):
            raise SupabaseError(f"Supabase upsert {table} failed ({resp.status_code}): {resp.text[:300]}", status_code=resp.status_code)
        if not resp.text.strip():
            return []
        data = resp.json()
        return data if isinstance(data, list) else []

    def rest_delete_strict(
        self,
        table: str,
        params: Dict[str, str],
        use_service_key: bool = True,
    ) -> None:
        if use_service_key:
            self._require_service_key()
        try:
            resp = httpx.delete(
                f"{self._base()}/rest/v1/{table}",
                headers=self._headers(use_service_key=use_service_key),
                params=params,
                timeout=20,
            )
        except httpx.HTTPError as exc:
            raise SupabaseError(f"Supabase network error deleting {table}: {exc}", status_code=502) from exc
        if resp.status_code >= 400:
            raise SupabaseError(f"Supabase delete {table} failed ({resp.status_code}): {resp.text[:300]}", status_code=resp.status_code)


def get_supabase_client() -> SupabaseRestClient:
    return SupabaseRestClient()
