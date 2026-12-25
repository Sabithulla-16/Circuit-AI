from __future__ import annotations

import asyncio
import json
from typing import Any, Dict, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, Response, status
from fastapi.responses import StreamingResponse

from app.api.deps import AuthUser, get_current_user
from app.core.config import get_settings
from app.core.rate_limit import enforce_rate_limit
from app.repositories import supabase_repo as repo
from app.schemas.api import (
    ClarificationSubmitRequest,
    FirmwareUpdateRequest,
    ProjectCreateRequest,
    ProjectSummaryResponse,
    ProjectUpdateRequest,
    SimulationRunRequest,
)
from app.schemas.hps import HardwareProjectSpec
from app.services.assembly_guide import generate_assembly_guide
from app.services.electrical_validator import validate_hps
from app.services.firmware_compiler import compile_arduino_firmware
from app.services.netlist_generator import generate_netlist_data
from app.services.pipeline import persist_hps_artifacts, run_generation_pipeline
from app.services.project_exporter import build_bom_csv, build_project_zip
from app.services.requirement_analyzer import check_prompt_scope
from app.services.schematic_generator import (
    generate_kicad_project,
    generate_kicad_schematic,
    generate_schematic_svg,
    generate_skidl_script,
)
from app.services.simulator import run_ngspice_simulation
from app.services.storage import read_local_file, save_local_file
from app.services.supabase_client import SupabaseError
from app.services.wiring_generator import generate_connections_csv, generate_wiring_data

router = APIRouter(prefix="/projects", tags=["projects"])


def _owned_project(project_id: str, user: AuthUser) -> Dict[str, Any]:
    try:
        proj = repo.get_project(project_id)
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    if not proj or proj.get("user_id") != user.id:
        raise HTTPException(status_code=404, detail="Project not found.")
    return proj


def _latest_hps(project_id: str) -> HardwareProjectSpec:
    try:
        spec = repo.get_latest_hps(project_id)
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    if not spec:
        raise HTTPException(status_code=404, detail="Project has not been generated yet.")
    return HardwareProjectSpec(**spec["hps_json"])


def _to_summary(p: Dict[str, Any]) -> ProjectSummaryResponse:
    return ProjectSummaryResponse(
        id=p["id"],
        name=p["name"],
        description=p.get("description") or "",
        original_prompt=p["original_prompt"],
        platform=p.get("platform", "arduino"),
        board_id=p.get("board_id", "arduino_uno_r3"),
        status=p.get("status", "draft"),
        current_version=int(p.get("current_version") or 1),
        clarification_questions=p.get("clarification_questions") or [],
        clarification_answers=p.get("clarification_answers") or {},
        last_error=p.get("last_error"),
        created_at=p["created_at"],
        updated_at=p["updated_at"],
    )


def _run_pipeline_bg(project_id: str, job_id: str, user_id: str) -> None:
    asyncio.run(run_generation_pipeline(project_id, job_id, user_id))


@router.post("/check-scope")
def check_project_scope(payload: Dict[str, Any]):
    """Validate whether a prompt is within the supported verified component catalogue."""
    prompt = str(payload.get("prompt") or "")
    board_id = str(payload.get("board_id") or "arduino_uno_r3")
    return check_prompt_scope(prompt, board_id)


@router.post("", response_model=ProjectSummaryResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreateRequest,
    background_tasks: BackgroundTasks,
    user: AuthUser = Depends(get_current_user),
):
    settings = get_settings()
    if payload.auto_generate:
        enforce_rate_limit("generate", user.id, settings.RATE_LIMIT_GENERATE_PER_MIN)

    scope = check_prompt_scope(payload.prompt, payload.board_id)
    if not scope["supported"]:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=scope["message"],
        )

    default_name = (payload.name or payload.prompt.strip()[:48]).strip() or "Untitled Hardware Project"
    try:
        proj = repo.create_project(
            {
                "user_id": user.id,
                "name": default_name,
                "description": payload.prompt.strip()[:280],
                "original_prompt": payload.prompt.strip(),
                "platform": payload.platform,
                "board_id": payload.board_id,
                "status": "analyzing" if payload.auto_generate else "draft",
                "preferences": payload.preferences,
            }
        )
        if payload.auto_generate:
            job = repo.create_job(proj["id"], job_type="generate")
            background_tasks.add_task(_run_pipeline_bg, proj["id"], job["id"], user.id)
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    return _to_summary(proj)


@router.get("", response_model=list[ProjectSummaryResponse])
def list_projects(
    q: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    user: AuthUser = Depends(get_current_user),
):
    try:
        rows = repo.list_projects(user.id, q=q, status_filter=status_filter)
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return [_to_summary(r) for r in rows]


@router.get("/{project_id}", response_model=ProjectSummaryResponse)
def get_project(project_id: str, user: AuthUser = Depends(get_current_user)):
    return _to_summary(_owned_project(project_id, user))


@router.patch("/{project_id}", response_model=ProjectSummaryResponse)
def update_project(
    project_id: str,
    payload: ProjectUpdateRequest,
    user: AuthUser = Depends(get_current_user),
):
    proj = _owned_project(project_id, user)
    updates: Dict[str, Any] = {}
    if payload.name is not None:
        updates["name"] = payload.name.strip()
    if payload.description is not None:
        updates["description"] = payload.description.strip()
    if payload.board_id is not None:
        updates["board_id"] = payload.board_id
    if payload.preferences is not None:
        updates["preferences"] = {**(proj.get("preferences") or {}), **payload.preferences}
    try:
        updated = repo.update_project(project_id, updates)
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return _to_summary(updated)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: str, user: AuthUser = Depends(get_current_user)):
    _owned_project(project_id, user)
    try:
        repo.delete_project(project_id)
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{project_id}/generate")
def trigger_generate(
    project_id: str,
    background_tasks: BackgroundTasks,
    user: AuthUser = Depends(get_current_user),
):
    settings = get_settings()
    enforce_rate_limit("generate", user.id, settings.RATE_LIMIT_GENERATE_PER_MIN)

    proj = _owned_project(project_id, user)
    try:
        job = repo.create_job(proj["id"], job_type="generate")
        repo.update_project(proj["id"], {"status": "analyzing", "last_error": None})
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    background_tasks.add_task(_run_pipeline_bg, proj["id"], job["id"], user.id)
    return {"job_id": job["id"], "status": job["status"], "project_id": proj["id"]}


@router.get("/{project_id}/status")
def project_status(project_id: str, user: AuthUser = Depends(get_current_user)):
    proj = _owned_project(project_id, user)
    try:
        job = repo.get_latest_job(proj["id"])
        events = repo.list_events(proj["id"], limit=40)
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return {
        "project_id": proj["id"],
        "status": proj["status"],
        "current_version": proj.get("current_version", 1),
        "last_error": proj.get("last_error"),
        "job": (
            {
                "id": job["id"],
                "status": job["status"],
                "current_stage": job["current_stage"],
                "progress": job["progress"],
                "error_message": job.get("error_message"),
            }
            if job
            else None
        ),
        "events": [
            {
                "id": e["id"],
                "stage": e["stage"],
                "level": e["level"],
                "message": e["message"],
                "created_at": e["created_at"],
            }
            for e in events
        ],
    }


@router.get("/{project_id}/events")
async def stream_project_events(
    project_id: str,
    request: Request,
    after_id: int = Query(default=0),
    user: AuthUser = Depends(get_current_user),
):
    """Real Server-Sent Events (SSE) stream of persisted project_events + job status."""
    _owned_project(project_id, user)

    async def event_generator():
        cursor = after_id
        terminal = {"completed", "failed", "cancelled", "awaiting_clarification"}
        for _ in range(180):  # max ~3 minutes per connection
            if await request.is_disconnected():
                break
            try:
                new_events = repo.list_events(project_id, limit=50, after_id=cursor)
                for ev in new_events:
                    cursor = max(cursor, int(ev["id"]))
                    payload = {
                        "id": ev["id"],
                        "stage": ev["stage"],
                        "level": ev["level"],
                        "message": ev["message"],
                        "created_at": ev["created_at"],
                    }
                    yield f"event: progress\ndata: {json.dumps(payload)}\n\n"

                job = repo.get_latest_job(project_id)
                proj = repo.get_project(project_id)
                if proj:
                    status_payload = {
                        "status": proj["status"],
                        "progress": job["progress"] if job else 0,
                        "current_stage": job["current_stage"] if job else proj["status"],
                        "last_error": proj.get("last_error"),
                    }
                    yield f"event: status\ndata: {json.dumps(status_payload)}\n\n"
                    if proj["status"] in terminal:
                        yield f"event: done\ndata: {json.dumps(status_payload)}\n\n"
                        break
            except SupabaseError as exc:
                yield f"event: error\ndata: {json.dumps({'detail': str(exc)})}\n\n"
                break
            await asyncio.sleep(1.0)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/{project_id}/cancel")
def cancel_generation(project_id: str, user: AuthUser = Depends(get_current_user)):
    proj = _owned_project(project_id, user)
    try:
        job = repo.get_latest_job(proj["id"])
        if job and job["status"] in ("queued", "running"):
            repo.update_job(job["id"], {"cancel_requested": True})
            return {"cancelled": True, "job_id": job["id"]}
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return {"cancelled": False, "message": "No active generation job to cancel."}


@router.post("/{project_id}/clarifications")
def submit_clarifications(
    project_id: str,
    payload: ClarificationSubmitRequest,
    background_tasks: BackgroundTasks,
    user: AuthUser = Depends(get_current_user),
):
    settings = get_settings()
    enforce_rate_limit("generate", user.id, settings.RATE_LIMIT_GENERATE_PER_MIN)

    proj = _owned_project(project_id, user)
    merged = {**(proj.get("clarification_answers") or {}), **payload.answers}
    try:
        repo.update_project(proj["id"], {"clarification_answers": merged, "status": "analyzing", "last_error": None})
        job = repo.create_job(proj["id"], job_type="generate")
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    background_tasks.add_task(_run_pipeline_bg, proj["id"], job["id"], user.id)
    return {"job_id": job["id"], "status": "analyzing", "answers": merged}


@router.get("/{project_id}/circuit")
def get_circuit(project_id: str, user: AuthUser = Depends(get_current_user)):
    _owned_project(project_id, user)
    hps = _latest_hps(project_id)
    return {
        "hps": hps.model_dump(),
        "schematic_svg": generate_schematic_svg(hps),
        "kicad_sch": generate_kicad_schematic(hps),
        "kicad_pro": generate_kicad_project(hps),
        "skidl_script": generate_skidl_script(hps),
        "skidl_executed": False,
        "skidl_notice": "Unexecuted export — SKiDL is exported as reproducible Python source and was not executed on this server.",
    }


@router.get("/{project_id}/netlist")
def get_netlist(project_id: str, user: AuthUser = Depends(get_current_user)):
    _owned_project(project_id, user)
    hps = _latest_hps(project_id)
    return generate_netlist_data(hps)


@router.get("/{project_id}/wiring")
def get_wiring(
    project_id: str,
    format: Optional[str] = Query(default=None),
    user: AuthUser = Depends(get_current_user),
):
    _owned_project(project_id, user)
    hps = _latest_hps(project_id)
    if format == "csv":
        return Response(
            content=generate_connections_csv(hps),
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="connections.csv"'},
        )
    return generate_wiring_data(hps)


@router.get("/{project_id}/bom")
def get_bom(
    project_id: str,
    format: Optional[str] = Query(default=None),
    user: AuthUser = Depends(get_current_user),
):
    _owned_project(project_id, user)
    hps = _latest_hps(project_id)
    if format == "csv":
        return Response(
            content=build_bom_csv(hps),
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="bom.csv"'},
        )
    return {"items": [c.model_dump() for c in hps.components], "power_requirements": hps.power_requirements.model_dump()}


@router.get("/{project_id}/firmware")
def get_firmware(project_id: str, user: AuthUser = Depends(get_current_user)):
    _owned_project(project_id, user)
    try:
        fw = repo.get_latest_firmware(project_id)
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    if not fw:
        raise HTTPException(status_code=404, detail="Firmware has not been generated yet.")
    return {
        "id": fw["id"],
        "version_number": fw["version_number"],
        "board_fqbn": fw["board_fqbn"],
        "filename": fw["filename"],
        "source_code": fw["source_code"],
        "libraries": fw.get("libraries_json") or [],
        "compile_status": fw["compile_status"],
        "compiler_output": fw.get("compiler_output") or "",
        "binary_path": fw.get("binary_path"),
        "created_at": fw["created_at"],
    }


@router.put("/{project_id}/firmware")
def update_firmware(
    project_id: str,
    payload: FirmwareUpdateRequest,
    user: AuthUser = Depends(get_current_user),
):
    proj = _owned_project(project_id, user)
    hps = _latest_hps(project_id)
    try:
        fw = repo.insert_firmware(
            project_id=proj["id"],
            version_number=hps.project.version_number,
            board_fqbn=hps.project.fqbn,
            filename="main.ino",
            source_code=payload.source_code,
            libraries_json=hps.firmware.libraries,
            compile_status="not_compiled",
            compiler_output="Source updated. Click Compile to verify with arduino-cli.",
        )
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return {
        "id": fw["id"],
        "version_number": fw["version_number"],
        "compile_status": fw["compile_status"],
        "compiler_output": fw["compiler_output"],
    }


@router.post("/{project_id}/firmware/compile")
def compile_firmware(
    project_id: str,
    payload: Optional[Dict[str, Any]] = None,
    user: AuthUser = Depends(get_current_user),
):
    settings = get_settings()
    enforce_rate_limit("compile", user.id, settings.RATE_LIMIT_COMPILE_PER_MIN)

    _owned_project(project_id, user)
    try:
        fw = repo.get_latest_firmware(project_id)
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    if not fw:
        raise HTTPException(status_code=404, detail="Firmware not found.")

    target_fqbn = str((payload or {}).get("board_fqbn") or fw["board_fqbn"] or "arduino:avr:uno")
    res = compile_arduino_firmware(fw["source_code"], target_fqbn)

    binary_key: Optional[str] = fw.get("binary_path")
    hex_bytes = res.get("binary_bytes")
    if res["compile_status"] == "passed" and hex_bytes:
        binary_key = f"projects/{project_id}/v{fw['version_number']}/firmware/main.hex"
        save_local_file(binary_key, hex_bytes, content_type="application/octet-stream")
        try:
            repo.insert_artifact(
                project_id=project_id,
                version_number=fw["version_number"],
                artifact_type="firmware_hex",
                path_key=binary_key,
                content_type="application/octet-stream",
                size_bytes=len(hex_bytes),
            )
        except SupabaseError as exc:
            raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    try:
        repo.update_firmware(
            fw["id"],
            {
                "compile_status": res["compile_status"],
                "compiler_output": res["compiler_output"],
                "binary_path": binary_key,
                "compiled_hex_key": binary_key,
            },
        )
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    return {
        "id": fw["id"],
        "board_fqbn": target_fqbn,
        "compile_status": res["compile_status"],
        "compiler_output": res["compiler_output"],
        "binary_path": binary_key,
        "hex_content": hex_bytes.decode("utf-8", errors="ignore") if hex_bytes else None,
    }


@router.post("/{project_id}/simulation/run")
def run_simulation(
    project_id: str,
    payload: SimulationRunRequest,
    user: AuthUser = Depends(get_current_user),
):
    settings = get_settings()
    enforce_rate_limit("simulation", user.id, settings.RATE_LIMIT_SIM_PER_MIN)

    _owned_project(project_id, user)
    hps = _latest_hps(project_id)
    sim_res = run_ngspice_simulation(hps, duration_ms=payload.duration_ms)
    try:
        sim = repo.insert_simulation(
            project_id=project_id,
            version_number=hps.project.version_number,
            engine=sim_res["engine"],
            status=sim_res["status"],
            config_json={"duration_ms": payload.duration_ms},
            spice_netlist=sim_res["spice_netlist"],
            measurements_json=sim_res["measurements"],
            waveforms_json=sim_res["waveforms"],
            limitations_json=sim_res["limitations"],
            logs=sim_res["logs"],
            duration_ms=sim_res["duration_ms"],
        )
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    return {
        "id": sim["id"],
        "engine": sim["engine"],
        "status": sim["status"],
        "spice_netlist": sim["spice_netlist"],
        "measurements": sim["measurements_json"],
        "waveforms": sim["waveforms_json"],
        "limitations": sim["limitations_json"],
        "logs": sim["logs"],
        "duration_ms": sim["duration_ms"],
        "created_at": sim["created_at"],
    }


@router.get("/{project_id}/simulation")
def list_simulations(project_id: str, user: AuthUser = Depends(get_current_user)):
    _owned_project(project_id, user)
    hps = _latest_hps(project_id)
    try:
        runs = repo.list_simulations(project_id, limit=10)
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return {
        "support_level": hps.simulation.support_level,
        "simulatable_subcircuits": hps.simulation.simulatable_subcircuits,
        "unsupported_components": hps.simulation.unsupported_components,
        "runs": [
            {
                "id": s["id"],
                "version_number": s["version_number"],
                "engine": s["engine"],
                "status": s["status"],
                "spice_netlist": s.get("spice_netlist") or "",
                "measurements": s.get("measurements_json") or {},
                "waveforms": s.get("waveforms_json") or [],
                "limitations": s.get("limitations_json") or [],
                "logs": s.get("logs") or "",
                "duration_ms": s.get("duration_ms"),
                "created_at": s["created_at"],
            }
            for s in runs
        ],
    }


@router.get("/{project_id}/validation")
def get_validation(project_id: str, user: AuthUser = Depends(get_current_user)):
    _owned_project(project_id, user)
    hps = _latest_hps(project_id)
    return hps.validation.model_dump()


@router.post("/{project_id}/validation/run")
def rerun_validation(project_id: str, user: AuthUser = Depends(get_current_user)):
    _owned_project(project_id, user)
    hps = _latest_hps(project_id)
    report = validate_hps(hps)
    try:
        repo.insert_validation_report(
            project_id=project_id,
            version_number=hps.project.version_number,
            status=report.status,
            checks_json=[c.model_dump() for c in report.checks],
            summary_json={"total_checks": len(report.checks), "status": report.status},
        )
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return report.model_dump()


@router.get("/{project_id}/assembly")
def get_assembly_guide(project_id: str, user: AuthUser = Depends(get_current_user)):
    _owned_project(project_id, user)
    hps = _latest_hps(project_id)
    return generate_assembly_guide(hps)


@router.get("/{project_id}/versions")
def list_versions(project_id: str, user: AuthUser = Depends(get_current_user)):
    _owned_project(project_id, user)
    try:
        rows = repo.list_versions(project_id)
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return [
        {
            "id": v["id"],
            "version_number": v["version_number"],
            "change_summary": v["change_summary"],
            "validation_status": v["validation_status"],
            "created_at": v["created_at"],
        }
        for v in rows
    ]


@router.post("/{project_id}/versions/{version_id}/restore")
def restore_version(project_id: str, version_id: str, user: AuthUser = Depends(get_current_user)):
    proj = _owned_project(project_id, user)
    try:
        ver = repo.get_version(project_id, version_id)
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    if not ver:
        raise HTTPException(status_code=404, detail="Version not found.")
    hps = HardwareProjectSpec(**ver["hps_json"])
    hps.project.version_number = int(proj.get("current_version") or 1) + 1
    try:
        new_ver = persist_hps_artifacts(
            project=proj,
            hps=hps,
            change_summary=f"Restored from v{ver['version_number']}",
            user_id=user.id,
            run_compile=False,
            run_sim=False,
        )
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return {"restored_to_version": new_ver["version_number"]}


@router.post("/{project_id}/export")
def create_export(project_id: str, user: AuthUser = Depends(get_current_user)):
    proj = _owned_project(project_id, user)
    hps = _latest_hps(project_id)
    try:
        fw = repo.get_latest_firmware(project_id)
        sims = repo.list_simulations(project_id, limit=1)
        sim = sims[0] if sims else None
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    fw_code = fw["source_code"] if fw else ""
    fw_report = {
        "board_fqbn": fw["board_fqbn"] if fw else hps.project.fqbn,
        "compile_status": fw["compile_status"] if fw else "not_compiled",
        "compiler_output": fw.get("compiler_output", "") if fw else "",
    }
    sim_dict = (
        {
            "engine": sim["engine"],
            "status": sim["status"],
            "measurements": sim.get("measurements_json") or {},
            "limitations": sim.get("limitations_json") or [],
            "duration_ms": sim.get("duration_ms"),
        }
        if sim
        else None
    )

    filename, zip_bytes, included = build_project_zip(hps, fw_code, fw_report, sim_dict)
    key = f"exports/{proj['id']}/{filename}"
    save_local_file(key, zip_bytes, content_type="application/zip")

    try:
        exp = repo.insert_export(
            project_id=proj["id"],
            version_number=hps.project.version_number,
            filename=filename,
            storage_key=key,
            size_bytes=len(zip_bytes),
            included_files_json=included,
        )
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    return {
        "id": exp["id"],
        "filename": exp["filename"],
        "size_bytes": exp["size_bytes"],
        "included_files": exp["included_files_json"],
        "created_at": exp["created_at"],
    }


@router.get("/{project_id}/exports")
def list_exports(project_id: str, user: AuthUser = Depends(get_current_user)):
    _owned_project(project_id, user)
    try:
        rows = repo.list_exports(project_id)
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return [
        {
            "id": e["id"],
            "version_number": e["version_number"],
            "filename": e["filename"],
            "size_bytes": e["size_bytes"],
            "included_files": e.get("included_files_json") or [],
            "created_at": e["created_at"],
        }
        for e in rows
    ]


@router.get("/{project_id}/exports/{export_id}/download")
def download_export(project_id: str, export_id: str, user: AuthUser = Depends(get_current_user)):
    _owned_project(project_id, user)
    try:
        exp = repo.get_export(project_id, export_id)
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    if not exp:
        raise HTTPException(status_code=404, detail="Export not found.")
    data = read_local_file(exp["storage_key"])
    if data is None:
        raise HTTPException(status_code=404, detail="Export archive file not found in Supabase Storage.")
    return Response(
        content=data,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{exp["filename"]}"'},
    )
