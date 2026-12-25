from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.db_models import AssistantMessage, HardwareSpecification, Profile, Project
from app.schemas.api import AssistantMessageResponse, AssistantRequest
from app.schemas.hps import HardwareProjectSpec
from app.services.assistant import handle_assistant_message
from app.services.supabase_sync import sync_assistant_message

router = APIRouter(prefix="/projects", tags=["assistant"])


@router.get("/{project_id}/assistant", response_model=list[AssistantMessageResponse])
def get_assistant_history(project_id: str, user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    proj = db.get(Project, project_id)
    if not proj or proj.user_id != user.id:
        raise HTTPException(status_code=404, detail="Project not found.")
    msgs = (
        db.query(AssistantMessage)
        .filter(AssistantMessage.project_id == project_id)
        .order_by(AssistantMessage.created_at.asc())
        .all()
    )
    return [
        AssistantMessageResponse(
            id=m.id,
            role=m.role,
            content=m.content,
            changes_summary=m.changes_summary,
            new_version_number=m.new_version_number,
            provider=m.provider,
            model=m.model,
            created_at=m.created_at,
        )
        for m in msgs
    ]


@router.post("/{project_id}/assistant", response_model=AssistantMessageResponse)
async def send_assistant_message(
    project_id: str,
    payload: AssistantRequest,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proj = db.get(Project, project_id)
    if not proj or proj.user_id != user.id:
        raise HTTPException(status_code=404, detail="Project not found.")
    spec = (
        db.query(HardwareSpecification)
        .filter(HardwareSpecification.project_id == project_id)
        .order_by(HardwareSpecification.version_number.desc())
        .first()
    )
    if not spec:
        raise HTTPException(status_code=400, detail="Generate the project first before using the assistant.")
    hps = HardwareProjectSpec(**spec.hps_json)

    user_msg = AssistantMessage(project_id=project_id, role="user", content=payload.message.strip())
    db.add(user_msg)
    db.commit()
    db.refresh(user_msg)
    sync_assistant_message(user_msg)

    prefs = user.preferences or {}
    user_keys = {
        "groq": str(prefs.get("groq_api_key", "") or ""),
        "nvidia": str(prefs.get("nvidia_api_key", "") or ""),
    }
    reply, changes_summary, new_ver, provider, model = await handle_assistant_message(
        db=db,
        project=proj,
        hps=hps,
        user_message=payload.message.strip(),
        user_id=user.id,
        apply_changes=payload.apply_changes,
        user_keys=user_keys,
    )
    assistant_msg = AssistantMessage(
        project_id=project_id,
        role="assistant",
        content=reply,
        changes_summary=changes_summary,
        new_version_number=new_ver,
        provider=provider,
        model=model,
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)
    sync_assistant_message(assistant_msg)

    return AssistantMessageResponse(
        id=assistant_msg.id,
        role=assistant_msg.role,
        content=assistant_msg.content,
        changes_summary=assistant_msg.changes_summary,
        new_version_number=assistant_msg.new_version_number,
        provider=assistant_msg.provider,
        model=assistant_msg.model,
        created_at=assistant_msg.created_at,
    )
