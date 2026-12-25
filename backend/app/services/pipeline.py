from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from app.hardware.catalogue import get_board_by_id
from app.repositories import supabase_repo as repo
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

logger = logging.getLogger(__name__)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _emit(
    project_id: str,
    job_id: Optional[str],
    stage: str,
    message: str,
    level: str = "info",
    progress: Optional[int] = None,
    project_status: Optional[str] = None,
    payload: Optional[Dict[str, Any]] = None,
) -> None:
    repo.add_event(
        project_id=project_id,
        stage=stage,
        message=message,
        job_id=job_id,
        level=level,
        payload=payload or {},
    )
    if job_id:
        updates: Dict[str, Any] = {"current_stage": stage}
        if progress is not None:
            updates["progress"] = progress
        repo.update_job(job_id, updates)
    if project_status:
        repo.update_project(project_id, {"status": project_status})


def _is_cancelled(job_id: Optional[str]) -> bool:
    if not job_id:
        return False
    job = repo.get_job(job_id)
    return bool(job and job.get("cancel_requested"))


def _save_artifact(
    project_id: str,
    version_number: int,
    artifact_type: str,
    rel_name: str,
    content: bytes | str,
    content_type: str = "text/plain",
) -> str:
    raw = content.encode("utf-8") if isinstance(content, str) else content
    key = f"projects/{project_id}/v{version_number}/{rel_name}"
    save_local_file(key, raw, content_type=content_type)
    repo.insert_artifact(
        project_id=project_id,
        version_number=version_number,
        artifact_type=artifact_type,
        path_key=key,
        content_type=content_type,
        size_bytes=len(raw),
    )
    return key


def persist_hps_artifacts(
    project: Dict[str, Any],
    hps: HardwareProjectSpec,
    change_summary: str,
    user_id: str,
    job_id: Optional[str] = None,
    run_compile: bool = True,
    run_sim: bool = True,
    fw_override: Optional[tuple[str, str, str]] = None,
    db: Any = None,  # kept optional for backward signature compatibility
) -> Dict[str, Any]:
    """
    Deterministically regenerate all derived artifacts from a canonical HPS and persist
    exclusively to Supabase PostgreSQL + private Supabase Storage.
    """
    vnum = hps.project.version_number
    pid = project["id"]

    # Electrical Validation
    _emit(pid, job_id, "validating", "Running deterministic electrical rule checks (ERC)...", progress=50, project_status="validating")
    validation = validate_hps(hps)
    hps.validation = validation
    repo.insert_validation_report(
        project_id=pid,
        version_number=vnum,
        status=validation.status,
        checks_json=[c.model_dump() for c in validation.checks],
        summary_json={"total_checks": len(validation.checks), "status": validation.status},
    )

    # Netlist & Schematic Generation
    _emit(pid, job_id, "generating", "Generating KiCad schematic, SKiDL export, netlist, and SVG preview...", progress=62, project_status="generating")
    netlist = generate_netlist_data(hps)
    svg = generate_schematic_svg(hps)
    kicad_sch = generate_kicad_schematic(hps)
    kicad_pro = generate_kicad_project(hps)
    skidl_py = generate_skidl_script(hps)

    hps.artifact_refs["schematic_svg"] = _save_artifact(pid, vnum, "schematic_svg", "schematic/preview.svg", svg, "image/svg+xml")
    hps.artifact_refs["kicad_sch"] = _save_artifact(pid, vnum, "kicad_sch", "schematic/project.kicad_sch", kicad_sch)
    hps.artifact_refs["kicad_pro"] = _save_artifact(pid, vnum, "kicad_pro", "schematic/project.kicad_pro", kicad_pro, "application/json")
    hps.artifact_refs["skidl"] = _save_artifact(pid, vnum, "skidl", "schematic/circuit_skidl.py", skidl_py, "text/x-python")
    hps.artifact_refs["netlist"] = _save_artifact(pid, vnum, "netlist", "schematic/netlist.net", str(netlist["kicad_netlist"]))

    # Assembly Guide
    guide = generate_assembly_guide(hps)
    hps.artifact_refs["assembly_md"] = _save_artifact(pid, vnum, "assembly_md", "documentation/assembly-guide.md", guide["markdown"], "text/markdown")

    # Firmware Generation & Sandboxed Compilation
    _emit(pid, job_id, "compiling", "Generating and compiling Arduino C++ firmware...", progress=76, project_status="compiling")
    if fw_override is not None:
        fw_code, fw_provider, fw_model = fw_override
    else:
        fw_code = generate_arduino_firmware(hps)
        fw_provider, fw_model = "deterministic", "hps-generator"

    binary_key: Optional[str] = None
    if run_compile:
        comp_res = compile_arduino_firmware(fw_code, hps.project.fqbn)
        if fw_provider not in ("deterministic", "deterministic-fallback"):
            comp_res["compiler_output"] = (
                f"[generated by {fw_provider} · {fw_model}]\n\n" + comp_res["compiler_output"]
            )
        if comp_res["compile_status"] == "passed" and comp_res.get("binary_bytes"):
            binary_key = _save_artifact(
                pid,
                vnum,
                "firmware_hex",
                "firmware/main.hex",
                comp_res["binary_bytes"],
                "application/octet-stream",
            )
            hps.artifact_refs["firmware_hex"] = binary_key
    else:
        comp_res = {"compile_status": "not_compiled", "compiler_output": "Skipped during this step."}

    repo.insert_firmware(
        project_id=pid,
        version_number=vnum,
        board_fqbn=hps.project.fqbn,
        filename="main.ino",
        source_code=fw_code,
        libraries_json=hps.firmware.libraries,
        compile_status=comp_res["compile_status"],
        compiler_output=comp_res["compiler_output"],
        binary_path=binary_key,
    )
    first_out_line = (comp_res.get("compiler_output") or "").strip().splitlines()
    detail_suffix = (
        f" — {first_out_line[0][:160]}"
        if comp_res["compile_status"] != "passed" and first_out_line
        else ""
    )
    _emit(
        pid,
        job_id,
        "compiling",
        f"Firmware compile status: {comp_res['compile_status']}.{detail_suffix}",
        level="warning" if comp_res["compile_status"] == "unavailable" else ("error" if comp_res["compile_status"] == "failed" else "info"),
        progress=84,
    )

    # Simulation
    if run_sim:
        _emit(pid, job_id, "simulating", "Checking SPICE model availability and running ngspice...", progress=90, project_status="simulating")
        sim_res = run_ngspice_simulation(hps)
        repo.insert_simulation(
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
        _emit(
            pid,
            job_id,
            "simulating",
            f"Simulation status: {sim_res['status']} ({hps.simulation.support_level}).",
            level="warning" if sim_res["status"] in ("unavailable", "unsupported") else "info",
            progress=95,
        )

    # Save Canonical HPS & Version Snapshot
    repo.insert_hps(pid, vnum, hps.schema_version, hps.model_dump())
    version = repo.insert_version(pid, vnum, change_summary, hps.model_dump(), validation.status, user_id)

    # Honest completion status: critical ERC or failed compilation MUST NOT show "completed"
    failure_reasons = []
    if validation.status == "critical":
        failure_reasons.append("Critical electrical validation (ERC) failure detected.")
    if run_compile and comp_res["compile_status"] == "failed":
        failure_reasons.append("Firmware compilation failed.")

    final_status = "failed" if failure_reasons else "completed"
    last_error = " ".join(failure_reasons) if failure_reasons else None

    repo.update_project(
        pid,
        {
            "current_version": vnum,
            "name": hps.project.name,
            "description": hps.project.description,
            "board_id": hps.project.board,
            "status": final_status,
            "last_error": last_error,
        },
    )
    return {**version, "_final_status": final_status, "_last_error": last_error}


async def run_generation_pipeline(project_id: str, job_id: str, user_id: str) -> None:
    """Execute the complete Prompt-to-Circuit generation pipeline backed strictly by Supabase."""
    project = repo.get_project(project_id)
    job = repo.get_job(job_id)
    if not project or not job:
        return

    repo.update_job(job_id, {"status": "running", "started_at": _now_iso()})

    try:
        user_keys = repo.get_decrypted_user_keys(user_id)

        _emit(project_id, job_id, "analyzing", "Analyzing natural-language requirements...", progress=12, project_status="analyzing")
        analysis, provider, model = await analyze_requirements(
            prompt=project["original_prompt"],
            board_id=project["board_id"],
            answers=project.get("clarification_answers") or {},
            project_id=project_id,
            user_keys=user_keys,
        )

        # Pause for clarification when essential specs are missing and unanswered
        questions = analysis.get("clarification_questions") or []
        answers = project.get("clarification_answers") or {}
        unanswered = [q for q in questions if q.get("id") and q["id"] not in answers]
        if unanswered:
            repo.update_project(
                project_id,
                {
                    "status": "awaiting_clarification",
                    "clarification_questions": unanswered,
                    "last_error": None,
                },
            )
            repo.update_job(
                job_id,
                {
                    "status": "awaiting_clarification",
                    "current_stage": "awaiting_clarification",
                    "progress": 25,
                    "finished_at": _now_iso(),
                },
            )
            _emit(
                project_id,
                job_id,
                "awaiting_clarification",
                f"Paused: {len(unanswered)} clarification question(s) needed before building the circuit.",
                level="warning",
                progress=25,
                project_status="awaiting_clarification",
            )
            return

        _emit(
            project_id,
            job_id,
            "analyzing",
            f"Requirements extracted via {provider} ({model}). Identified {len(analysis['selected_component_ids'])} verified parts.",
            progress=26,
        )
        if _is_cancelled(job_id):
            raise RuntimeError("Generation cancelled by user.")

        # Planning & Pin Allocation
        _emit(project_id, job_id, "planning", "Selecting verified components and allocating conflict-free pins...", progress=38, project_status="planning")
        board = get_board_by_id(project["board_id"])
        components = select_verified_components(project["board_id"], analysis["selected_component_ids"])
        connections, pin_assignments, power_reqs, fw_cfg, sim_cfg = plan_circuit(project["board_id"], components)

        existing_versions = repo.list_versions(project_id)
        next_version = (int(project.get("current_version") or 1) + 1) if existing_versions else 1
        hps = HardwareProjectSpec(
            schema_version="1.0",
            project=HPSProjectMeta(
                name=analysis["name"],
                description=analysis["description"],
                original_prompt=project["original_prompt"],
                platform=project["platform"],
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

        if _is_cancelled(job_id):
            raise RuntimeError("Generation cancelled by user.")

        fw_override = await generate_arduino_firmware_with_llm(
            hps, project_id=project_id, user_keys=user_keys
        )

        version = persist_hps_artifacts(
            project=project,
            hps=hps,
            change_summary=f"Generated v{next_version} from prompt ({provider})",
            user_id=user_id,
            job_id=job_id,
            run_compile=True,
            run_sim=True,
            fw_override=fw_override,
        )

        final_status = version.get("_final_status", "completed")
        last_error = version.get("_last_error")
        repo.update_job(
            job_id,
            {
                "status": final_status,
                "current_stage": final_status,
                "progress": 100 if final_status == "completed" else 84,
                "error_message": last_error,
                "finished_at": _now_iso(),
            },
        )
        _emit(
            project_id,
            job_id,
            final_status,
            f"Project v{next_version} finished with status '{final_status}'."
            + (f" {last_error}" if last_error else ""),
            level="error" if final_status == "failed" else "info",
            progress=100 if final_status == "completed" else 84,
            project_status=final_status,
        )
    except Exception as exc:
        logger.exception("Pipeline failed for project %s: %s", project_id, exc)
        err_status = "cancelled" if "cancelled" in str(exc).lower() else "failed"
        try:
            repo.update_job(
                job_id,
                {
                    "status": err_status,
                    "current_stage": err_status,
                    "error_message": str(exc),
                    "finished_at": _now_iso(),
                },
            )
            repo.update_project(project_id, {"status": err_status, "last_error": str(exc)})
            _emit(project_id, job_id, err_status, f"Pipeline stopped: {exc}", level="error")
        except Exception as inner_exc:
            logger.error("Failed to record pipeline error in Supabase: %s", inner_exc)
