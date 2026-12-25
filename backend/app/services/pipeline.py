from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.hardware.catalogue import get_board_by_id
from app.models.db_models import (
    FirmwareArtifact,
    HardwareSpecification,
    Profile,
    Project,
    ProjectArtifact,
    ProjectEvent,
    ProjectJob,
    ProjectVersion,
    SimulationRun,
    ValidationReport,
)
from app.schemas.hps import (
    HPSFunctionalRule,
    HPSProjectMeta,
    HPSRequirement,
    HardwareProjectSpec,
)
from app.services.assembly_guide import generate_assembly_guide
from app.services.circuit_planner import plan_circuit
from app.services.component_selector import select_verified_components
from app.services.electrical_validator import validate_hps
from app.services.firmware_compiler import compile_arduino_firmware
from app.services.firmware_generator import generate_arduino_firmware, generate_arduino_firmware_with_llm
from app.services.netlist_generator import generate_netlist_data
from app.services.requirement_analyzer import analyze_requirements
from app.services.schematic_generator import (
    generate_kicad_project,
    generate_kicad_schematic,
    generate_schematic_svg,
    generate_skidl_script,
)
from app.services.simulator import run_ngspice_simulation
from app.services.storage import save_local_file
from app.services.supabase_sync import (
    sync_firmware,
    sync_hps,
    sync_project,
    sync_simulation,
    sync_validation,
    sync_version,
)

logger = logging.getLogger(__name__)


def _emit(
    db: Session,
    project_id: str,
    job: Optional[ProjectJob],
    stage: str,
    message: str,
    level: str = "info",
    progress: Optional[int] = None,
    project_status: Optional[str] = None,
    payload: Optional[Dict[str, Any]] = None,
) -> None:
    db.add(
        ProjectEvent(
            project_id=project_id,
            job_id=job.id if job else None,
            stage=stage,
            level=level,
            message=message,
            payload=payload or {},
        )
    )
    if job is not None:
        job.current_stage = stage
        if progress is not None:
            job.progress = progress
    if project_status is not None:
        proj = db.get(Project, project_id)
        if proj:
            proj.status = project_status
    db.commit()


def _is_cancelled(db: Session, job_id: Optional[str]) -> bool:
    if not job_id:
        return False
    db.expire_all()
    job = db.get(ProjectJob, job_id)
    return bool(job and job.cancel_requested)


def _save_artifact(
    db: Session,
    project_id: str,
    version_number: int,
    artifact_type: str,
    rel_name: str,
    content: str,
    content_type: str = "text/plain",
) -> str:
    raw = content.encode("utf-8")
    key = f"projects/{project_id}/v{version_number}/{rel_name}"
    save_local_file(key, raw)
    db.add(
        ProjectArtifact(
            project_id=project_id,
            version_number=version_number,
            artifact_type=artifact_type,
            path_key=key,
            content_type=content_type,
            size_bytes=len(raw),
        )
    )
    db.commit()
    return key


def persist_hps_artifacts(
    db: Session,
    project: Project,
    hps: HardwareProjectSpec,
    change_summary: str,
    user_id: str,
    job: Optional[ProjectJob] = None,
    run_compile: bool = True,
    run_sim: bool = True,
    fw_override: Optional[tuple[str, str, str]] = None,
) -> ProjectVersion:
    """Deterministically regenerate all derived artifacts from a canonical HPS and persist a version snapshot."""
    vnum = hps.project.version_number
    pid = project.id

    # Electrical Validation
    _emit(db, pid, job, "validating", "Running deterministic electrical rule checks (ERC)...", progress=50, project_status="validating")
    validation = validate_hps(hps)
    hps.validation = validation
    val_rec = ValidationReport(
        project_id=pid,
        version_number=vnum,
        status=validation.status,
        checks_json=[c.model_dump() for c in validation.checks],
        summary_json={"total_checks": len(validation.checks), "status": validation.status},
    )
    db.add(val_rec)
    db.commit()
    db.refresh(val_rec)
    sync_validation(val_rec)

    # Netlist & Schematic Generation
    _emit(db, pid, job, "generating", "Generating KiCad schematic, SKiDL script, netlist, and SVG preview...", progress=62, project_status="generating")
    netlist = generate_netlist_data(hps)
    svg = generate_schematic_svg(hps)
    kicad_sch = generate_kicad_schematic(hps)
    kicad_pro = generate_kicad_project(hps)
    skidl_py = generate_skidl_script(hps)

    hps.artifact_refs["schematic_svg"] = _save_artifact(db, pid, vnum, "schematic_svg", "schematic/preview.svg", svg, "image/svg+xml")
    hps.artifact_refs["kicad_sch"] = _save_artifact(db, pid, vnum, "kicad_sch", "schematic/project.kicad_sch", kicad_sch)
    hps.artifact_refs["kicad_pro"] = _save_artifact(db, pid, vnum, "kicad_pro", "schematic/project.kicad_pro", kicad_pro, "application/json")
    hps.artifact_refs["skidl"] = _save_artifact(db, pid, vnum, "skidl", "schematic/circuit_skidl.py", skidl_py, "text/x-python")
    hps.artifact_refs["netlist"] = _save_artifact(db, pid, vnum, "netlist", "schematic/netlist.net", str(netlist["kicad_netlist"]))

    # Assembly Guide
    guide = generate_assembly_guide(hps)
    hps.artifact_refs["assembly_md"] = _save_artifact(db, pid, vnum, "assembly_md", "documentation/assembly-guide.md", guide["markdown"], "text/markdown")

    # Firmware Generation (LLM-first strictly bound to HPS, auto-fallback to deterministic if compile fails)
    _emit(db, pid, job, "compiling", "Generating tailored Arduino C++ firmware from canonical HPS...", progress=76, project_status="compiling")
    if fw_override is not None:
        fw_code, fw_provider, fw_model = fw_override
    else:
        fw_code = generate_arduino_firmware(hps)
        fw_provider, fw_model = "deterministic", "hps-generator"

    if run_compile:
        comp_res = compile_arduino_firmware(fw_code, hps.project.fqbn)
        if fw_provider not in ("deterministic", "deterministic-fallback"):
            comp_res["compiler_output"] = (
                f"[generated by {fw_provider} · {fw_model}]\n\n" + comp_res["compiler_output"]
            )
    else:
        comp_res = {"compile_status": "not_compiled", "compiler_output": "Skipped during this step."}

    fw_rec = FirmwareArtifact(
        project_id=pid,
        version_number=vnum,
        board_fqbn=hps.project.fqbn,
        filename="main.ino",
        source_code=fw_code,
        libraries_json=hps.firmware.libraries,
        compile_status=comp_res["compile_status"],
        compiler_output=comp_res["compiler_output"],
    )
    db.add(fw_rec)
    db.commit()
    db.refresh(fw_rec)
    sync_firmware(fw_rec)
    first_out_line = (comp_res.get("compiler_output") or "").strip().splitlines()
    detail_suffix = (
        f" — {first_out_line[0][:160]}"
        if comp_res["compile_status"] != "passed" and first_out_line
        else ""
    )
    _emit(
        db,
        pid,
        job,
        "compiling",
        f"Firmware compile status: {comp_res['compile_status']}.{detail_suffix}",
        level="warning" if comp_res["compile_status"] == "unavailable" else ("error" if comp_res["compile_status"] == "failed" else "info"),
        progress=84,
    )

    # Simulation
    if run_sim:
        _emit(db, pid, job, "simulating", "Checking SPICE model availability and running ngspice...", progress=90, project_status="simulating")
        sim_res = run_ngspice_simulation(hps)
        sim_rec = SimulationRun(
            project_id=pid,
            version_number=vnum,
            engine=sim_res["engine"],
            status=sim_res["status"],
            config_json={"duration_ms": 100},
            spice_netlist=sim_res["spice_netlist"],
            measurements_json=sim_res["measurements"],
            waveforms_json=sim_res["waveforms"],
            limitations_json=sim_res["limitations"],
            logs=sim_res["logs"],
            duration_ms=sim_res["duration_ms"],
        )
        db.add(sim_rec)
        db.commit()
        db.refresh(sim_rec)
        sync_simulation(sim_rec)
        _emit(
            db,
            pid,
            job,
            "simulating",
            f"Simulation status: {sim_res['status']} ({hps.simulation.support_level}).",
            level="warning" if sim_res["status"] in ("unavailable", "unsupported") else "info",
            progress=95,
        )

    # Save Canonical HPS & Version Snapshot
    hps_rec = HardwareSpecification(
        project_id=pid,
        version_number=vnum,
        schema_version=hps.schema_version,
        hps_json=hps.model_dump(),
    )
    db.add(hps_rec)
    version = ProjectVersion(
        project_id=pid,
        version_number=vnum,
        change_summary=change_summary,
        hps_json=hps.model_dump(),
        validation_status=validation.status,
        created_by=user_id,
    )
    db.add(version)
    project.current_version = vnum
    project.name = hps.project.name
    project.description = hps.project.description
    project.board_id = hps.project.board
    project.status = "completed"
    project.last_error = None
    db.commit()
    db.refresh(hps_rec)
    db.refresh(version)
    db.refresh(project)
    sync_project(project)
    sync_hps(hps_rec)
    sync_version(version)
    return version


async def run_generation_pipeline(db: Session, project_id: str, job_id: str, user_id: str) -> None:
    """Execute the complete Prompt-to-Circuit generation pipeline."""
    project = db.get(Project, project_id)
    job = db.get(ProjectJob, job_id)
    if not project or not job:
        return

    job.status = "running"
    job.started_at = datetime.now(timezone.utc)
    db.commit()

    try:
        user_profile = db.get(Profile, user_id)
        prefs = (user_profile.preferences or {}) if user_profile else {}
        user_keys = {
            "groq": str(prefs.get("groq_api_key", "") or ""),
            "nvidia": str(prefs.get("nvidia_api_key", "") or ""),
        }

        _emit(db, project_id, job, "analyzing", "Analyzing natural-language requirements...", progress=12, project_status="analyzing")
        analysis, provider, model = await analyze_requirements(
            prompt=project.original_prompt,
            board_id=project.board_id,
            answers=project.clarification_answers,
            db=db,
            project_id=project_id,
            user_keys=user_keys,
        )
        _emit(
            db,
            project_id,
            job,
            "analyzing",
            f"Requirements extracted via {provider} ({model}). Identified {len(analysis['selected_component_ids'])} verified parts.",
            progress=26,
        )
        if _is_cancelled(db, job_id):
            raise RuntimeError("Generation cancelled by user.")

        # Planning & Pin Allocation
        _emit(db, project_id, job, "planning", "Selecting verified components and allocating conflict-free pins...", progress=38, project_status="planning")
        board = get_board_by_id(project.board_id)
        components = select_verified_components(project.board_id, analysis["selected_component_ids"])
        connections, pin_assignments, power_reqs, fw_cfg, sim_cfg = plan_circuit(project.board_id, components)

        next_version = project.current_version + 1 if db.query(ProjectVersion).filter_by(project_id=project_id).count() > 0 else 1
        hps = HardwareProjectSpec(
            schema_version="1.0",
            project=HPSProjectMeta(
                name=analysis["name"],
                description=analysis["description"],
                original_prompt=project.original_prompt,
                platform=project.platform,
                board=board["id"],
                board_name=board["name"],
                fqbn=board["fqbn"],
                logic_voltage=float(board["logic_voltage"]),
                version_number=next_version,
            ),
            requirements=[HPSRequirement(**r) for r in analysis["requirements"]],
            components=components,
            pin_assignments=pin_assignments,
            connections=connections,
            power_requirements=power_reqs,
            functional_rules=[HPSFunctionalRule(**rl) for rl in analysis["functional_rules"]],
            firmware=fw_cfg,
            simulation=sim_cfg,
            assumptions=analysis.get("assumptions", []),
        )

        if _is_cancelled(db, job_id):
            raise RuntimeError("Generation cancelled by user.")

        fw_override = await generate_arduino_firmware_with_llm(
            hps, db=db, project_id=project_id, user_keys=user_keys
        )

        persist_hps_artifacts(
            db=db,
            project=project,
            hps=hps,
            change_summary=f"Generated v{next_version} from prompt ({provider})",
            user_id=user_id,
            job=job,
            run_compile=True,
            run_sim=True,
            fw_override=fw_override,
        )

        job.status = "completed"
        job.current_stage = "completed"
        job.progress = 100
        job.finished_at = datetime.now(timezone.utc)
        _emit(db, project_id, job, "completed", f"Project v{next_version} generation completed.", progress=100, project_status="completed")
    except Exception as exc:
        logger.exception("Pipeline failed for project %s", project_id)
        db.rollback()
        job = db.get(ProjectJob, job_id)
        project = db.get(Project, project_id)
        if job:
            job.status = "cancelled" if "cancelled" in str(exc).lower() else "failed"
            job.error_message = str(exc)
            job.finished_at = datetime.now(timezone.utc)
        if project:
            project.status = "failed"
            project.last_error = str(exc)
        db.commit()
        _emit(db, project_id, job, "failed", f"Pipeline stopped: {exc}", level="error")
