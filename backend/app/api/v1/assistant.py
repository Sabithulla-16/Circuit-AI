from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import AuthUser, get_current_user
from app.core.config import get_settings
from app.core.rate_limit import enforce_rate_limit
from app.repositories import supabase_repo as repo
from app.schemas.api import AssistantMessageResponse, AssistantRequest
from app.schemas.hps import HardwareProjectSpec
from app.services.assistant import handle_assistant_message
from app.services.llm.base import LLMProviderError
from app.services.supabase_client import SupabaseError

router = APIRouter(prefix="/projects", tags=["assistant"])


@router.get("/{project_id}/assistant", response_model=list[AssistantMessageResponse])
def get_assistant_history(project_id: str, user: AuthUser = Depends(get_current_user)):
    try:
        proj = repo.get_project(project_id)
        if not proj or proj.get("user_id") != user.id:
            raise HTTPException(status_code=404, detail="Project not found.")
        msgs = repo.list_assistant_messages(project_id)
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return [
        AssistantMessageResponse(
            id=m["id"],
            role=m["role"],
            content=m["content"],
            changes_summary=m.get("changes_summary"),
            new_version_number=m.get("new_version_number"),
            provider=m.get("provider"),
            model=m.get("model"),
            created_at=m["created_at"],
        )
        for m in msgs
    ]


@router.post("/{project_id}/assistant", response_model=AssistantMessageResponse)
async def send_assistant_message(
    project_id: str,
    payload: AssistantRequest,
    user: AuthUser = Depends(get_current_user),
):
    settings = get_settings()
    enforce_rate_limit("assistant", user.id, settings.RATE_LIMIT_ASSISTANT_PER_MIN)

    try:
        proj = repo.get_project(project_id)
        if not proj or proj.get("user_id") != user.id:
            raise HTTPException(status_code=404, detail="Project not found.")
        spec = repo.get_latest_hps(project_id)
        if not spec:
            raise HTTPException(status_code=400, detail="Generate the project first before using the assistant.")
        hps = HardwareProjectSpec(**spec["hps_json"])

        repo.insert_assistant_message(project_id=project_id, role="user", content=payload.message.strip())
        user_keys = repo.get_decrypted_user_keys(user.id)
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    try:
        reply, changes_summary, new_ver, provider, model = await handle_assistant_message(
            project=proj,
            hps=hps,
            user_message=payload.message.strip(),
            user_id=user.id,
            apply_changes=payload.apply_changes,
            user_keys=user_keys,
        )
    except LLMProviderError as exc:
        raise HTTPException(status_code=502, detail=f"AI provider error: {exc}") from exc
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    try:
        assistant_msg = repo.insert_assistant_message(
            project_id=project_id,
            role="assistant",
            content=reply,
            changes_summary=changes_summary,
            new_version_number=new_ver,
            provider=provider,
            model=model,
        )
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    return AssistantMessageResponse(
        id=assistant_msg["id"],
        role=assistant_msg["role"],
        content=assistant_msg["content"],
        changes_summary=assistant_msg.get("changes_summary"),
        new_version_number=assistant_msg.get("new_version_number"),
        provider=assistant_msg.get("provider"),
        model=assistant_msg.get("model"),
        created_at=assistant_msg["created_at"],
    )
