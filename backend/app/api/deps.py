from __future__ import annotations

from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import decode_local_token
from app.database.session import get_db
from app.models.db_models import Profile

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Profile:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    token = credentials.credentials
    settings = get_settings()

    if settings.effective_auth_mode == "supabase":
        from app.services.supabase_client import get_supabase_client

        sb = get_supabase_client()
        user_data = sb.verify_user_token(token)
        if not user_data:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Supabase session token.")
        uid = user_data["id"]
        email = user_data.get("email", "")
        profile = db.get(Profile, uid)
        if not profile:
            profile = Profile(
                id=uid,
                email=email,
                full_name=user_data.get("user_metadata", {}).get("full_name", email.split("@")[0]),
            )
            db.add(profile)
            db.commit()
            db.refresh(profile)
        return profile

    payload = decode_local_token(token)
    if not payload or "sub" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
        )
    profile = db.get(Profile, payload["sub"])
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User profile not found.",
        )
    return profile
