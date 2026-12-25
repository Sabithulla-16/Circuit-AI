from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import AuthUser, get_current_user
from app.core.config import get_settings
from app.repositories import supabase_repo as repo
from app.schemas.api import (
    AuthResponse,
    LoginRequest,
    ProfileResponse,
    ProfileUpdateRequest,
    RegisterRequest,
)
from app.services.supabase_client import SupabaseError, get_supabase_client

router = APIRouter(tags=["auth"])


def _to_profile_resp(p: dict) -> ProfileResponse:
    safe_prefs = {
        k: v
        for k, v in (p.get("preferences") or {}).items()
        if k not in ("groq_api_key", "nvidia_api_key")
    }
    return ProfileResponse(
        id=p["id"],
        email=p["email"],
        full_name=p.get("full_name", ""),
        preferences=safe_prefs,
        created_at=p["created_at"],
    )


@router.post("/auth/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest):
    email = payload.email.lower().strip()
    full_name = payload.full_name.strip() or email.split("@")[0]
    sb = get_supabase_client()
    try:
        data = sb.sign_up(email=email, password=payload.password, full_name=full_name)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    access_token = data.get("access_token")
    user_data = data.get("user") or {}
    if not access_token or not user_data.get("id"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Account created. Please verify your email in Supabase before signing in.",
        )
    try:
        profile = repo.upsert_profile(
            user_data["id"],
            user_data.get("email", email),
            (user_data.get("user_metadata") or {}).get("full_name", full_name),
        )
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return AuthResponse(access_token=access_token, user=_to_profile_resp(profile))


@router.post("/auth/login", response_model=AuthResponse)
def login(payload: LoginRequest):
    email = payload.email.lower().strip()
    sb = get_supabase_client()
    try:
        data = sb.sign_in_with_password(email=email, password=payload.password)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    access_token = data.get("access_token")
    user_data = data.get("user") or {}
    if not access_token or not user_data.get("id"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
    try:
        profile = repo.upsert_profile(
            user_data["id"],
            user_data.get("email", email),
            (user_data.get("user_metadata") or {}).get("full_name", email.split("@")[0]),
        )
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return AuthResponse(access_token=access_token, user=_to_profile_resp(profile))


@router.get("/profile", response_model=ProfileResponse)
def get_profile(user: AuthUser = Depends(get_current_user)):
    return _to_profile_resp(
        {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "preferences": user.preferences,
            "created_at": user.created_at,
        }
    )


@router.patch("/profile", response_model=ProfileResponse)
def update_profile(payload: ProfileUpdateRequest, user: AuthUser = Depends(get_current_user)):
    try:
        updated = repo.update_profile(user.id, full_name=payload.full_name, preferences=payload.preferences)
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return _to_profile_resp(updated)


@router.get("/profile/api-keys")
def get_user_api_keys(user: AuthUser = Depends(get_current_user)):
    """Return masked status of encrypted+hashed user LLM API keys and locked system model names."""
    settings = get_settings()
    try:
        rows = repo.get_user_api_key_rows(user.id)
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    by_prov = {str(r.get("provider", "")).lower(): r for r in rows}
    groq_row = by_prov.get("groq") or {}
    nvidia_row = by_prov.get("nvidia") or {}
    return {
        "groq": {
            "user_key_set": bool(groq_row.get("encrypted_key")),
            "masked_preview": groq_row.get("masked_preview", ""),
            "system_model": settings.GROQ_MODEL,
            "system_key_available": bool(settings.GROQ_API_KEY.strip()),
        },
        "nvidia": {
            "user_key_set": bool(nvidia_row.get("encrypted_key")),
            "masked_preview": nvidia_row.get("masked_preview", ""),
            "system_model": settings.NVIDIA_MODEL,
            "system_key_available": bool(settings.NVIDIA_API_KEY.strip()),
        },
    }


@router.put("/profile/api-keys")
def update_user_api_keys(payload: dict, user: AuthUser = Depends(get_current_user)):
    """Store user Groq / NVIDIA API keys encrypted (Fernet) + hashed (SHA-256) in Supabase."""
    try:
        if "groq_api_key" in payload:
            repo.set_user_api_key(user.id, "groq", str(payload.get("groq_api_key") or ""))
        if "nvidia_api_key" in payload:
            repo.set_user_api_key(user.id, "nvidia", str(payload.get("nvidia_api_key") or ""))
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc
    return get_user_api_keys(user)
