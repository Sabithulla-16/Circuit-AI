from __future__ import annotations

from fastapi import APIRouter

from app.core.tool_checks import get_system_capabilities

router = APIRouter(prefix="/system", tags=["system"])


@router.get("/health")
def system_health():
    return {
        "status": "ok",
        **get_system_capabilities(),
    }
