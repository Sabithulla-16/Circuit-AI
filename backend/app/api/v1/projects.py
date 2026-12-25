from __future__ import annotations

import asyncio
import json
from typing import Any, Dict, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response, status
from fastapi.responses import PlainTextResponse, StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import SessionLocal, get_db
from app.models.db_models import (
    FirmwareArtifact,
    HardwareSpecification,
    Profile,
    Project,
    ProjectArtifact,
    ProjectEvent,
    ProjectExport,
    ProjectJob,
    ProjectVersion,
    SimulationRun,
    ValidationReport,
)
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
from app.services.requirement_analyzer import check_prompt_scope
from app.services.project_exporter import build_bom_csv, build_project_zip
from app.services.schematic_generator import (
    generate_kicad_project,
    generate_kicad_schematic,
    generate_schematic_svg,
    generate_skidl_script,
)
from app.services.simulator import run_ngspice_simulation
from app.services.storage import read_local_file, save_local_file
from app.services.supabase_sync import (
    delete_project as sb_delete_project,
    hydrate_user_from_supabase,
    sync_export,
    sync_firmware,
    sync_project,
    sync_simulation,
    sync_validation,
)
from app.services.wiring_generator import generate_connections_csv, generate_wiring_data

router = APIRouter(prefix="/projects", tags=["projects"])


def _owned_project(db: Session, project_id: str, user: Profile) -> Project:
    proj = db.get(Project, project_id)
    if not proj:
        # After a Render restart/redeploy, re-hydrate this user's projects from Supabase
        hydrate_user_from_supabase(db, user.id)
        proj = db.get(Project, project_id)
    if not proj or proj.user_id != user.id:
        raise HTTPException(status_code=404, detail="Project not found.")
    return proj


def _latest_hps(db: Session, project_id: str) -> HardwareProjectSpec:
    spec = (
        db.query(HardwareSpecification)
        .filter(HardwareSpecification.project_id == project_id)
        .order_by(HardwareSpecification.version_number.desc())
        .first()
    )
    if not spec:
        raise HTTPException(status_code=404, detail="Project has not been generated yet.")
    return HardwareProjectSpec(**spec.hps_json)


def _to_summary(p: Project) -> ProjectSummaryResponse:
    return ProjectSummaryResponse(
        id=p.id,
        name=p.name,
        description=p.description,
        original_prompt=p.original_prompt,
        platform=p.platform,
        board_id=p.board_id,
        status=p.status,
        current_version=p.current_version,
        clarification_questions=p.clarification_questions or [],
        clarification_answers=p.clarification_answers or {},
        last_error=p.last_error,
        created_at=p.created_at,
        updated_at=p.updated_at,
    )


def _run_pipeline_bg(project_id: str, job_id: str, user_id: str) -> None:
    db = SessionLocal()
    try:
        asyncio.run(run_generation_pipeline(db, project_id, job_id, user_id))
    finally:
        db.close()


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
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    scope = check_prompt_scope(payload.prompt, payload.board_id)
    if not scope["supported"]:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=scope["message"],
        )

    default_name = (payload.name or payload.prompt.strip()[:48]).strip() or "Untitled Hardware Project"
    proj = Project(
        user_id=user.id,
        name=default_name,
        description=payload.prompt.strip()[:280],
        original_prompt=payload.prompt.strip(),
        platform=payload.platform,
        board_id=payload.board_id,
        status="draft",
        preferences=payload.preferences,
    )
    db.add(proj)
    db.commit()
    db.refresh(proj)
    sync_project(proj)

    if payload.auto_generate:
        job = ProjectJob(project_id=proj.id, job_type="generate", status="queued", current_stage="queued", progress=0)
        db.add(job)
        proj.status = "analyzing"
        db.commit()
        db.refresh(job)
        background_tasks.add_task(_run_pipeline_bg, proj.id, job.id, user.id)

    db.refresh(proj)
    return _to_summary(proj)


@router.get("", response_model=list[ProjectSummaryResponse])
def list_projects(
    q: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Re-hydrate from Supabase if local SQLite cache was wiped by a Render restart
    if db.query(Project).filter(Project.user_id == user.id).count() == 0:
        hydrate_user_from_supabase(db, user.id)

    query = db.query(Project).filter(Project.user_id == user.id)
    if status_filter and status_filter != "all":
        query = query.filter(Project.status == status_filter)
    rows = query.order_by(Project.updated_at.desc()).all()
    if q:
        ql = q.lower().strip()
        rows = [r for r in rows if ql in r.name.lower() or ql in r.original_prompt.lower() or ql in r.board_id.lower()]
    return [_to_summary(r) for r in rows]


@router.get("/{project_id}", response_model=ProjectSummaryResponse)
def get_project(project_id: str, user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    return _to_summary(_owned_project(db, project_id, user))


@router.patch("/{project_id}", response_model=ProjectSummaryResponse)
def update_project(
    project_id: str,
    payload: ProjectUpdateRequest,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proj = _owned_project(db, project_id, user)
    if payload.name is not None:
        proj.name = payload.name.strip()
    if payload.description is not None:
        proj.description = payload.description.strip()
    if payload.board_id is not None:
        proj.board_id = payload.board_id
    if payload.preferences is not None:
        proj.preferences = {**(proj.preferences or {}), **payload.preferences}
    db.commit()
    db.refresh(proj)
    sync_project(proj)
    return _to_summary(proj)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: str, user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    proj = _owned_project(db, project_id, user)
    db.delete(proj)
    db.commit()
    sb_delete_project(project_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{project_id}/generate")
def trigger_generate(
    project_id: str,
    background_tasks: BackgroundTasks,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proj = _owned_project(db, project_id, user)
    job = ProjectJob(project_id=proj.id, job_type="generate", status="queued", current_stage="queued", progress=0)
    db.add(job)
    proj.status = "analyzing"
    proj.last_error = None
    db.commit()
    db.refresh(job)
    background_tasks.add_task(_run_pipeline_bg, proj.id, job.id, user.id)
    return {"job_id": job.id, "status": job.status, "project_id": proj.id}


@router.get("/{project_id}/status")
def project_status(project_id: str, user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    proj = _owned_project(db, project_id, user)
    job = (
        db.query(ProjectJob)
        .filter(ProjectJob.project_id == proj.id)
        .order_by(ProjectJob.created_at.desc())
        .first()
    )
    events = (
        db.query(ProjectEvent)
        .filter(ProjectEvent.project_id == proj.id)
        .order_by(ProjectEvent.id.desc())
        .limit(40)
        .all()
    )
    return {
        "project_id": proj.id,
        "status": proj.status,
        "current_version": proj.current_version,
        "last_error": proj.last_error,
        "job": (
            {
                "id": job.id,
                "status": job.status,
                "current_stage": job.current_stage,
                "progress": job.progress,
                "error_message": job.error_message,
            }
            if job
            else None
        ),
        "events": [
            {
                "id": e.id,
                "stage": e.stage,
                "level": e.level,
                "message": e.message,
                "created_at": e.created_at.isoformat(),
            }
            for e in reversed(events)
        ],
    }


@router.get("/{project_id}/events")
async def project_events_sse(project_id: str, user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    _owned_project(db, project_id, user)

    async def event_stream():
        local_db = SessionLocal()
        try:
            proj = local_db.get(Project, project_id)
            events = (
                local_db.query(ProjectEvent)
                .filter(ProjectEvent.project_id == project_id)
                .order_by(ProjectEvent.id.asc())
                .all()
            )
            payload = {
                "status": proj.status if proj else "unknown",
                "events": [
                    {"id": e.id, "stage": e.stage, "level": e.level, "message": e.message, "created_at": e.created_at.isoformat()}
                    for e in events[-30:]
                ],
            }
            yield f"data: {json.dumps(payload)}\n\n"
        finally:
            local_db.close()

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.post("/{project_id}/cancel")
def cancel_generation(project_id: str, user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    proj = _owned_project(db, project_id, user)
    job = (
        db.query(ProjectJob)
        .filter(ProjectJob.project_id == proj.id, ProjectJob.status.in_(["queued", "running"]))
        .order_by(ProjectJob.created_at.desc())
        .first()
    )
    if not job:
        return {"cancelled": False, "message": "No active generation job found."}
    job.cancel_requested = True
    db.commit()
    return {"cancelled": True, "job_id": job.id}


@router.post("/{project_id}/clarifications")
def submit_clarifications(
    project_id: str,
    payload: ClarificationSubmitRequest,
    background_tasks: BackgroundTasks,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proj = _owned_project(db, project_id, user)
    proj.clarification_answers = {**(proj.clarification_answers or {}), **payload.answers}
    db.commit()
    if payload.resume_generation:
        job = ProjectJob(project_id=proj.id, job_type="generate", status="queued", current_stage="queued", progress=0)
        db.add(job)
        proj.status = "analyzing"
        db.commit()
        db.refresh(job)
        background_tasks.add_task(_run_pipeline_bg, proj.id, job.id, user.id)
        return {"resumed": True, "job_id": job.id}
    return {"resumed": False}


@router.get("/{project_id}/circuit")
def get_circuit(project_id: str, user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    _owned_project(db, project_id, user)
    hps = _latest_hps(db, project_id)
    return {
        "hps": hps.model_dump(),
        "schematic_svg": generate_schematic_svg(hps),
        "kicad_sch": generate_kicad_schematic(hps),
        "kicad_pro": generate_kicad_project(hps),
        "skidl_script": generate_skidl_script(hps),
    }


@router.get("/{project_id}/netlist")
def get_netlist(project_id: str, user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    _owned_project(db, project_id, user)
    hps = _latest_hps(db, project_id)
    return generate_netlist_data(hps)


@router.get("/{project_id}/wiring")
def get_wiring(
    project_id: str,
    format: Optional[str] = Query(default=None),
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _owned_project(db, project_id, user)
    hps = _latest_hps(db, project_id)
    if format == "csv":
        return PlainTextResponse(
            content=generate_connections_csv(hps),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="connections-v{hps.project.version_number}.csv"'},
        )
    return generate_wiring_data(hps)


@router.get("/{project_id}/bom")
def get_bom(
    project_id: str,
    format: Optional[str] = Query(default=None),
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _owned_project(db, project_id, user)
    hps = _latest_hps(db, project_id)
    if format == "csv":
        return PlainTextResponse(
            content=build_bom_csv(hps),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="bom-v{hps.project.version_number}.csv"'},
        )
    return {
        "project_name": hps.project.name,
        "version_number": hps.project.version_number,
        "power_requirements": hps.power_requirements.model_dump(),
        "items": [c.model_dump() for c in hps.components],
    }


@router.get("/{project_id}/firmware")
def get_firmware(project_id: str, user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    _owned_project(db, project_id, user)
    fw = (
        db.query(FirmwareArtifact)
        .filter(FirmwareArtifact.project_id == project_id)
        .order_by(FirmwareArtifact.version_number.desc(), FirmwareArtifact.created_at.desc())
        .first()
    )
    if not fw:
        raise HTTPException(status_code=404, detail="Firmware not generated yet.")
    return {
        "id": fw.id,
        "version_number": fw.version_number,
        "board_fqbn": fw.board_fqbn,
        "filename": fw.filename,
        "source_code": fw.source_code,
        "libraries": fw.libraries_json,
        "compile_status": fw.compile_status,
        "compiler_output": fw.compiler_output,
        "created_at": fw.created_at.isoformat(),
    }


@router.put("/{project_id}/firmware")
def update_firmware(
    project_id: str,
    payload: FirmwareUpdateRequest,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proj = _owned_project(db, project_id, user)
    hps = _latest_hps(db, project_id)
    fw = FirmwareArtifact(
        project_id=proj.id,
        version_number=hps.project.version_number,
        board_fqbn=hps.project.fqbn,
        filename="main.ino",
        source_code=payload.source_code,
        libraries_json=hps.firmware.libraries,
        compile_status="not_compiled",
        compiler_output="Source updated. Click Compile to verify with arduino-cli.",
    )
    db.add(fw)
    db.commit()
    db.refresh(fw)
    sync_firmware(fw)
    return {
        "id": fw.id,
        "version_number": fw.version_number,
        "compile_status": fw.compile_status,
        "compiler_output": fw.compiler_output,
    }


@router.post("/{project_id}/firmware/compile")
def compile_firmware(
    project_id: str,
    payload: Optional[Dict[str, Any]] = None,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _owned_project(db, project_id, user)
    fw = (
        db.query(FirmwareArtifact)
        .filter(FirmwareArtifact.project_id == project_id)
        .order_by(FirmwareArtifact.version_number.desc(), FirmwareArtifact.created_at.desc())
        .first()
    )
    if not fw:
        raise HTTPException(status_code=404, detail="Firmware not found.")
    target_fqbn = str((payload or {}).get("board_fqbn") or fw.board_fqbn or "arduino:avr:uno")
    res = compile_arduino_firmware(fw.source_code, target_fqbn)
    fw.compile_status = res["compile_status"]
    fw.compiler_output = res["compiler_output"]
    db.commit()
    db.refresh(fw)
    sync_firmware(fw)
    hex_bytes = res.get("binary_bytes")
    return {
        "id": fw.id,
        "board_fqbn": target_fqbn,
        "compile_status": fw.compile_status,
        "compiler_output": fw.compiler_output,
        "hex_content": hex_bytes.decode("utf-8", errors="ignore") if hex_bytes else None,
    }


@router.post("/{project_id}/simulation/run")
def run_simulation(
    project_id: str,
    payload: SimulationRunRequest,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _owned_project(db, project_id, user)
    hps = _latest_hps(db, project_id)
    res = run_ngspice_simulation(hps, duration_ms=payload.duration_ms)
    sim = SimulationRun(
        project_id=project_id,
        version_number=hps.project.version_number,
        engine=res["engine"],
        status=res["status"],
        config_json=payload.model_dump(),
        spice_netlist=res["spice_netlist"],
        measurements_json=res["measurements"],
        waveforms_json=res["waveforms"],
        limitations_json=res["limitations"],
        logs=res["logs"],
        duration_ms=res["duration_ms"],
    )
    db.add(sim)
    db.commit()
    db.refresh(sim)
    sync_simulation(sim)
    return {
        "id": sim.id,
        "engine": sim.engine,
        "status": sim.status,
        "support_level": hps.simulation.support_level,
        "spice_netlist": sim.spice_netlist,
        "measurements": sim.measurements_json,
        "waveforms": sim.waveforms_json,
        "limitations": sim.limitations_json,
        "logs": sim.logs,
        "duration_ms": sim.duration_ms,
        "created_at": sim.created_at.isoformat(),
    }


@router.get("/{project_id}/simulation")
def list_simulations(project_id: str, user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    _owned_project(db, project_id, user)
    hps = _latest_hps(db, project_id)
    runs = (
        db.query(SimulationRun)
        .filter(SimulationRun.project_id == project_id)
        .order_by(SimulationRun.created_at.desc())
        .limit(10)
        .all()
    )
    return {
        "support_level": hps.simulation.support_level,
        "simulatable_subcircuits": hps.simulation.simulatable_subcircuits,
        "unsupported_components": hps.simulation.unsupported_components,
        "runs": [
            {
                "id": s.id,
                "version_number": s.version_number,
                "engine": s.engine,
                "status": s.status,
                "spice_netlist": s.spice_netlist,
                "measurements": s.measurements_json,
                "waveforms": s.waveforms_json,
                "limitations": s.limitations_json,
                "logs": s.logs,
                "duration_ms": s.duration_ms,
                "created_at": s.created_at.isoformat(),
            }
            for s in runs
        ],
    }


@router.get("/{project_id}/validation")
def get_validation(project_id: str, user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    _owned_project(db, project_id, user)
    hps = _latest_hps(db, project_id)
    return hps.validation.model_dump()


@router.post("/{project_id}/validation/run")
def rerun_validation(project_id: str, user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    _owned_project(db, project_id, user)
    hps = _latest_hps(db, project_id)
    report = validate_hps(hps)
    val_rec = ValidationReport(
        project_id=project_id,
        version_number=hps.project.version_number,
        status=report.status,
        checks_json=[c.model_dump() for c in report.checks],
        summary_json={"total_checks": len(report.checks), "status": report.status},
    )
    db.add(val_rec)
    db.commit()
    db.refresh(val_rec)
    sync_validation(val_rec)
    return report.model_dump()


@router.get("/{project_id}/assembly")
def get_assembly_guide(project_id: str, user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    _owned_project(db, project_id, user)
    hps = _latest_hps(db, project_id)
    return generate_assembly_guide(hps)


@router.get("/{project_id}/versions")
def list_versions(project_id: str, user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    _owned_project(db, project_id, user)
    rows = (
        db.query(ProjectVersion)
        .filter(ProjectVersion.project_id == project_id)
        .order_by(ProjectVersion.version_number.desc())
        .all()
    )
    return [
        {
            "id": v.id,
            "version_number": v.version_number,
            "change_summary": v.change_summary,
            "validation_status": v.validation_status,
            "created_at": v.created_at.isoformat(),
        }
        for v in rows
    ]


@router.post("/{project_id}/versions/{version_id}/restore")
def restore_version(
    project_id: str,
    version_id: str,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proj = _owned_project(db, project_id, user)
    ver = db.query(ProjectVersion).filter(ProjectVersion.id == version_id, ProjectVersion.project_id == project_id).first()
    if not ver:
        raise HTTPException(status_code=404, detail="Version not found.")
    hps = HardwareProjectSpec(**ver.hps_json)
    hps.project.version_number = proj.current_version + 1
    new_ver = persist_hps_artifacts(
        db=db,
        project=proj,
        hps=hps,
        change_summary=f"Restored from v{ver.version_number}",
        user_id=user.id,
        run_compile=False,
        run_sim=False,
    )
    return {"restored_to_version": new_ver.version_number}


@router.post("/{project_id}/export")
def create_export(project_id: str, user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    proj = _owned_project(db, project_id, user)
    hps = _latest_hps(db, project_id)
    fw = (
        db.query(FirmwareArtifact)
        .filter(FirmwareArtifact.project_id == project_id)
        .order_by(FirmwareArtifact.version_number.desc(), FirmwareArtifact.created_at.desc())
        .first()
    )
    sim = (
        db.query(SimulationRun)
        .filter(SimulationRun.project_id == project_id)
        .order_by(SimulationRun.created_at.desc())
        .first()
    )
    fw_code = fw.source_code if fw else ""
    fw_report = {
        "board_fqbn": fw.board_fqbn if fw else hps.project.fqbn,
        "compile_status": fw.compile_status if fw else "not_compiled",
        "compiler_output": fw.compiler_output if fw else "",
    }
    sim_dict = (
        {
            "engine": sim.engine,
            "status": sim.status,
            "measurements": sim.measurements_json,
            "limitations": sim.limitations_json,
            "duration_ms": sim.duration_ms,
        }
        if sim
        else None
    )

    filename, zip_bytes, included = build_project_zip(hps, fw_code, fw_report, sim_dict)
    key = f"exports/{proj.id}/{filename}"
    save_local_file(key, zip_bytes)

    exp = ProjectExport(
        project_id=proj.id,
        version_number=hps.project.version_number,
        filename=filename,
        storage_key=key,
        size_bytes=len(zip_bytes),
        included_files_json=included,
    )
    db.add(exp)
    db.commit()
    db.refresh(exp)
    sync_export(exp)
    return {
        "id": exp.id,
        "filename": exp.filename,
        "size_bytes": exp.size_bytes,
        "included_files": exp.included_files_json,
        "created_at": exp.created_at.isoformat(),
    }


@router.get("/{project_id}/exports")
def list_exports(project_id: str, user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    _owned_project(db, project_id, user)
    rows = (
        db.query(ProjectExport)
        .filter(ProjectExport.project_id == project_id)
        .order_by(ProjectExport.created_at.desc())
        .all()
    )
    return [
        {
            "id": e.id,
            "version_number": e.version_number,
            "filename": e.filename,
            "size_bytes": e.size_bytes,
            "included_files": e.included_files_json,
            "created_at": e.created_at.isoformat(),
        }
        for e in rows
    ]


@router.get("/{project_id}/exports/{export_id}/download")
def download_export(
    project_id: str,
    export_id: str,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _owned_project(db, project_id, user)
    exp = db.query(ProjectExport).filter(ProjectExport.id == export_id, ProjectExport.project_id == project_id).first()
    if not exp:
        raise HTTPException(status_code=404, detail="Export not found.")
    data = read_local_file(exp.storage_key)
    if data is None:
        raise HTTPException(status_code=404, detail="Export archive file not found on storage.")
    return Response(
        content=data,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{exp.filename}"'},
    )
