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

router = APIRouter(tags=["auth"])


def _to_profile_resp(p: Profile) -> ProfileResponse:
    return ProfileResponse(
        id=p.id,
        email=p.email,
        full_name=p.full_name,
        preferences=p.preferences or {},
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
        user.preferences = {**(user.preferences or {}), **payload.preferences}
    db.commit()
    db.refresh(user)
    return _to_profile_resp(user)
