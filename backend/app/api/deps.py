from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.repositories import supabase_repo as repo
from app.services.supabase_client import SupabaseError, get_supabase_client

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class AuthUser:
    id: str
    email: str
    full_name: str
    preferences: Dict[str, Any]
    created_at: Any


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> AuthUser:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    token = credentials.credentials
    sb = get_supabase_client()
    user_data = sb.verify_user_token(token)
    if not user_data or not user_data.get("id"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Supabase session token.",
        )
    uid = user_data["id"]
    email = user_data.get("email", "")
    full_name = (user_data.get("user_metadata") or {}).get("full_name", email.split("@")[0])
    try:
        profile = repo.upsert_profile(uid, email, full_name)
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return AuthUser(
        id=profile["id"],
        email=profile.get("email", email),
        full_name=profile.get("full_name", full_name),
        preferences=profile.get("preferences") or {},
        created_at=profile.get("created_at"),
    )
