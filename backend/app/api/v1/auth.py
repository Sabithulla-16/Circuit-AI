from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.security import create_access_token, hash_password, verify_password
from app.database.session import get_db
from app.models.db_models import Profile
from app.schemas.api import (
    AuthResponse,
    LoginRequest,
    ProfileResponse,
    ProfileUpdateRequest,
    RegisterRequest,
)
from app.services.supabase_client import get_supabase_client
from app.services.supabase_sync import hydrate_user_from_supabase, sync_profile

router = APIRouter(tags=["auth"])


def _mask_key(val: str) -> str:
    s = (val or "").strip()
    if len(s) <= 8:
        return "••••••••" if s else ""
    return f"{s[:4]}••••{s[-4:]}"


def _to_profile_resp(p: Profile) -> ProfileResponse:
    # Strip raw API keys before returning profile JSON to client
    safe_prefs = {
        k: v
        for k, v in (p.preferences or {}).items()
        if k not in ("groq_api_key", "nvidia_api_key")
    }
    return ProfileResponse(
        id=p.id,
        email=p.email,
        full_name=p.full_name,
        preferences=safe_prefs,
        created_at=p.created_at,
    )


def _sync_local_profile(db: Session, user_id: str, email: str, full_name: str = "") -> Profile:
    profile = db.get(Profile, user_id)
    if not profile:
        # Handle case where same email existed locally under a different dev UUID
        by_email = db.query(Profile).filter(Profile.email == email).first()
        if by_email:
            db.delete(by_email)
            db.commit()
        profile = Profile(
            id=user_id,
            email=email,
            full_name=full_name or email.split("@")[0],
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)
        # Restore saved user preferences (e.g. BYO API keys, default board) after server restart
        hydrate_user_from_supabase(db, profile.id)
        db.refresh(profile)
    sync_profile(profile)
    return profile


@router.post("/auth/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    full_name = payload.full_name.strip() or email.split("@")[0]
    settings = get_settings()

    if settings.effective_auth_mode == "supabase":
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
        profile = _sync_local_profile(
            db,
            user_data["id"],
            user_data.get("email", email),
            user_data.get("user_metadata", {}).get("full_name", full_name),
        )
        return AuthResponse(access_token=access_token, user=_to_profile_resp(profile))

    existing = db.query(Profile).filter(Profile.email == email).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")

    profile = Profile(
        email=email,
        full_name=full_name,
        password_hash=hash_password(payload.password),
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)

    token = create_access_token(profile.id, profile.email)
    return AuthResponse(access_token=token, user=_to_profile_resp(profile))


@router.post("/auth/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    settings = get_settings()

    if settings.effective_auth_mode == "supabase":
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
        profile = _sync_local_profile(
            db,
            user_data["id"],
            user_data.get("email", email),
            user_data.get("user_metadata", {}).get("full_name", email.split("@")[0]),
        )
        return AuthResponse(access_token=access_token, user=_to_profile_resp(profile))

    profile = db.query(Profile).filter(Profile.email == email).first()
    if not profile or not profile.password_hash or not verify_password(payload.password, profile.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    token = create_access_token(profile.id, profile.email)
    return AuthResponse(access_token=token, user=_to_profile_resp(profile))


@router.get("/profile", response_model=ProfileResponse)
def get_profile(user: Profile = Depends(get_current_user)):
    return _to_profile_resp(user)


@router.patch("/profile", response_model=ProfileResponse)
def update_profile(
    payload: ProfileUpdateRequest,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.preferences is not None:
        # Preserve stored user API keys unless updated via /profile/api-keys
        merged = {**(user.preferences or {})}
        for k, v in payload.preferences.items():
            if k not in ("groq_api_key", "nvidia_api_key"):
                merged[k] = v
        user.preferences = merged
    db.commit()
    db.refresh(user)
    sync_profile(user)
    return _to_profile_resp(user)


@router.get("/profile/api-keys")
def get_user_api_keys(user: Profile = Depends(get_current_user)):
    """Return masked status of the user's own LLM API keys and the locked system model names."""
    settings = get_settings()
    prefs = user.preferences or {}
    groq_key = str(prefs.get("groq_api_key", "") or "").strip()
    nvidia_key = str(prefs.get("nvidia_api_key", "") or "").strip()
    return {
        "groq": {
            "user_key_set": bool(groq_key),
            "masked_preview": _mask_key(groq_key),
            "system_model": settings.GROQ_MODEL,
            "system_key_available": bool(settings.GROQ_API_KEY.strip()),
        },
        "nvidia": {
            "user_key_set": bool(nvidia_key),
            "masked_preview": _mask_key(nvidia_key),
            "system_model": settings.NVIDIA_MODEL,
            "system_key_available": bool(settings.NVIDIA_API_KEY.strip()),
        },
    }


@router.put("/profile/api-keys")
def update_user_api_keys(
    payload: dict,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Save or clear per-user Groq / NVIDIA API keys securely (never echoed back)."""
    prefs = {**(user.preferences or {})}
    if "groq_api_key" in payload:
        val = str(payload.get("groq_api_key") or "").strip()
        if val:
            prefs["groq_api_key"] = val
        else:
            prefs.pop("groq_api_key", None)
    if "nvidia_api_key" in payload:
        val = str(payload.get("nvidia_api_key") or "").strip()
        if val:
            prefs["nvidia_api_key"] = val
        else:
            prefs.pop("nvidia_api_key", None)

    user.preferences = prefs
    db.commit()
    db.refresh(user)
    sync_profile(user)
    return get_user_api_keys(user)
