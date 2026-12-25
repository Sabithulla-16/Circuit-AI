from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, List, Optional

from app.hardware.catalogue import BOARDS_DATA, COMPONENTS_DATA
from app.services.supabase_client import get_supabase_client

logger = logging.getLogger(__name__)


def _iso(dt: Any) -> Optional[str]:
    if dt is None:
        return None
    if isinstance(dt, datetime):
        return dt.isoformat()
    return str(dt)


def sync_catalogue() -> None:
    """Idempotently push verified boards & components to Supabase public tables."""
    sb = get_supabase_client()
    if not sb.has_service_key:
        return
    try:
        sb.rest_upsert("boards", BOARDS_DATA, on_conflict="id")
        comp_rows = [
            {
                "id": c["id"],
                "name": c["name"],
                "category": c["category"],
                "manufacturer": c["manufacturer"],
                "model_number": c["model_number"],
                "description": c.get("description", ""),
                "operating_voltage_min": c["operating_voltage_min"],
                "operating_voltage_max": c["operating_voltage_max"],
                "nominal_voltage": c["nominal_voltage"],
                "typical_current_ma": c["typical_current_ma"],
                "max_current_ma": c["max_current_ma"],
                "interface_type": c.get("interface_type", "digital"),
                "kicad_symbol": c.get("kicad_symbol"),
                "kicad_footprint": c.get("kicad_footprint"),
                "datasheet_url": c.get("datasheet_url"),
                "simulation_support": c.get("simulation_support", "unsupported"),
                "simulation_notes": c.get("simulation_notes", ""),
                "verification_status": c.get("verification_status", "verified"),
                "last_verified": c.get("last_verified", "2025-01-15"),
                "requires_driver": c.get("requires_driver", False),
                "required_libraries": c.get("required_libraries", []),
                "pins_json": c.get("pins_json", []),
                "extra_json": c.get("extra_json", {}),
            }
            for c in COMPONENTS_DATA
        ]
        sb.rest_upsert("components", comp_rows, on_conflict="id")
    except Exception as exc:
        logger.warning("Supabase catalogue sync skipped: %s", exc)


def sync_profile(p: Any) -> None:
    sb = get_supabase_client()
    if not sb.has_service_key:
        return
    try:
        sb.rest_upsert(
            "profiles",
            {
                "id": p.id,
                "email": p.email,
                "full_name": p.full_name or "",
                "preferences": p.preferences or {},
                "created_at": _iso(p.created_at),
                "updated_at": _iso(p.updated_at),
            },
            on_conflict="id",
        )
    except Exception as exc:
        logger.warning("Supabase profile sync skipped: %s", exc)


def sync_project(p: Any) -> None:
    sb = get_supabase_client()
    if not sb.has_service_key:
        return
    try:
        sb.rest_upsert(
            "projects",
            {
                "id": p.id,
                "user_id": p.user_id,
                "name": p.name,
                "description": p.description or "",
                "original_prompt": p.original_prompt,
                "platform": p.platform,
                "board_id": p.board_id,
                "status": p.status,
                "current_version": p.current_version,
                "clarification_questions": p.clarification_questions or [],
                "clarification_answers": p.clarification_answers or {},
                "preferences": p.preferences or {},
                "last_error": p.last_error,
                "created_at": _iso(p.created_at),
                "updated_at": _iso(p.updated_at),
            },
            on_conflict="id",
        )
    except Exception as exc:
        logger.warning("Supabase project sync skipped: %s", exc)


def delete_project(project_id: str) -> None:
    sb = get_supabase_client()
    if not sb.has_service_key:
        return
    try:
        sb.rest_delete("projects", {"id": f"eq.{project_id}"})
    except Exception as exc:
        logger.warning("Supabase project delete skipped: %s", exc)


def sync_version(v: Any) -> None:
    sb = get_supabase_client()
    if not sb.has_service_key:
        return
    try:
        sb.rest_upsert(
            "project_versions",
            {
                "id": v.id,
                "project_id": v.project_id,
                "version_number": v.version_number,
                "change_summary": v.change_summary,
                "hps_json": v.hps_json,
                "validation_status": v.validation_status,
                "created_by": v.created_by,
                "created_at": _iso(v.created_at),
            },
            on_conflict="id",
        )
    except Exception as exc:
        logger.warning("Supabase version sync skipped: %s", exc)


def sync_hps(h: Any) -> None:
    sb = get_supabase_client()
    if not sb.has_service_key:
        return
    try:
        sb.rest_upsert(
            "hardware_specifications",
            {
                "id": h.id,
                "project_id": h.project_id,
                "version_number": h.version_number,
                "schema_version": h.schema_version,
                "hps_json": h.hps_json,
                "created_at": _iso(h.created_at),
            },
            on_conflict="id",
        )
    except Exception as exc:
        logger.warning("Supabase hps sync skipped: %s", exc)


def sync_validation(r: Any) -> None:
    sb = get_supabase_client()
    if not sb.has_service_key:
        return
    try:
        sb.rest_upsert(
            "validation_reports",
            {
                "id": r.id,
                "project_id": r.project_id,
                "version_number": r.version_number,
                "status": r.status,
                "checks_json": r.checks_json,
                "summary_json": r.summary_json,
                "created_at": _iso(r.created_at),
            },
            on_conflict="id",
        )
    except Exception as exc:
        logger.warning("Supabase validation sync skipped: %s", exc)


def sync_firmware(fw: Any) -> None:
    sb = get_supabase_client()
    if not sb.has_service_key:
        return
    try:
        sb.rest_upsert(
            "firmware_artifacts",
            {
                "id": fw.id,
                "project_id": fw.project_id,
                "version_number": fw.version_number,
                "board_fqbn": fw.board_fqbn,
                "filename": fw.filename,
                "source_code": fw.source_code,
                "libraries_json": fw.libraries_json,
                "compile_status": fw.compile_status,
                "compiler_output": fw.compiler_output,
                "binary_path": fw.binary_path,
                "created_at": _iso(fw.created_at),
            },
            on_conflict="id",
        )
    except Exception as exc:
        logger.warning("Supabase firmware sync skipped: %s", exc)


def sync_simulation(s: Any) -> None:
    sb = get_supabase_client()
    if not sb.has_service_key:
        return
    try:
        sb.rest_upsert(
            "simulation_runs",
            {
                "id": s.id,
                "project_id": s.project_id,
                "version_number": s.version_number,
                "engine": s.engine,
                "status": s.status,
                "config_json": s.config_json,
                "spice_netlist": s.spice_netlist,
                "measurements_json": s.measurements_json,
                "waveforms_json": s.waveforms_json,
                "limitations_json": s.limitations_json,
                "logs": s.logs,
                "duration_ms": s.duration_ms,
                "created_at": _iso(s.created_at),
            },
            on_conflict="id",
        )
    except Exception as exc:
        logger.warning("Supabase simulation sync skipped: %s", exc)


def sync_export(e: Any) -> None:
    sb = get_supabase_client()
    if not sb.has_service_key:
        return
    try:
        sb.rest_upsert(
            "project_exports",
            {
                "id": e.id,
                "project_id": e.project_id,
                "version_number": e.version_number,
                "filename": e.filename,
                "storage_key": e.storage_key,
                "size_bytes": e.size_bytes,
                "included_files_json": e.included_files_json,
                "created_at": _iso(e.created_at),
            },
            on_conflict="id",
        )
    except Exception as exc:
        logger.warning("Supabase export sync skipped: %s", exc)


def sync_assistant_message(m: Any) -> None:
    sb = get_supabase_client()
    if not sb.has_service_key:
        return
    try:
        sb.rest_upsert(
            "assistant_messages",
            {
                "id": m.id,
                "project_id": m.project_id,
                "role": m.role,
                "content": m.content,
                "changes_summary": m.changes_summary,
                "new_version_number": m.new_version_number,
                "provider": m.provider,
                "model": m.model,
                "created_at": _iso(m.created_at),
            },
            on_conflict="id",
        )
    except Exception as exc:
        logger.warning("Supabase assistant sync skipped: %s", exc)


def _parse_dt(val: Any) -> Optional[datetime]:
    if not val:
        return None
    try:
        return datetime.fromisoformat(str(val).replace("Z", "+00:00"))
    except Exception:
        return None


def hydrate_user_from_supabase(db: Any, user_id: str) -> None:
    """
    Re-hydrate a user's profile preferences and all owned projects + child artifacts from
    Supabase REST tables into the local SQLite cache after an ephemeral Render restart/redeploy.
    Strictly scoped to `user_id`.
    """
    from app.models.db_models import (
        AssistantMessage,
        FirmwareArtifact,
        HardwareSpecification,
        Profile,
        Project,
        ProjectExport,
        ProjectVersion,
        SimulationRun,
        ValidationReport,
    )

    sb = get_supabase_client()
    if not sb.has_service_key:
        return
    try:
        # 1. Restore user profile preferences (incl. BYO API keys & defaults)
        prof_rows = sb.rest_select("profiles", params={"id": f"eq.{user_id}", "limit": "1"})
        if prof_rows:
            rp = prof_rows[0]
            local_p = db.get(Profile, user_id)
            if local_p:
                if rp.get("full_name"):
                    local_p.full_name = rp["full_name"]
                if isinstance(rp.get("preferences"), dict):
                    local_p.preferences = {**rp["preferences"], **(local_p.preferences or {})}
                db.commit()

        # 2. Restore user's projects
        proj_rows = sb.rest_select("projects", params={"user_id": f"eq.{user_id}"})
        if not proj_rows:
            return
        for row in proj_rows:
            pid = row["id"]
            if db.get(Project, pid):
                continue
            db.add(
                Project(
                    id=pid,
                    user_id=row["user_id"],
                    name=row.get("name", "Untitled Project"),
                    description=row.get("description") or "",
                    original_prompt=row.get("original_prompt") or "",
                    platform=row.get("platform") or "arduino",
                    board_id=row.get("board_id") or "arduino_uno_r3",
                    status=row.get("status") or "completed",
                    current_version=int(row.get("current_version") or 1),
                    clarification_questions=row.get("clarification_questions") or [],
                    clarification_answers=row.get("clarification_answers") or {},
                    preferences=row.get("preferences") or {},
                    last_error=row.get("last_error"),
                    created_at=_parse_dt(row.get("created_at")),
                    updated_at=_parse_dt(row.get("updated_at")),
                )
            )
            db.commit()

            # 3. Hydrate child artifacts for this newly restored project
            for vr in sb.rest_select("project_versions", params={"project_id": f"eq.{pid}"}):
                if not db.get(ProjectVersion, vr["id"]):
                    db.add(ProjectVersion(
                        id=vr["id"], project_id=pid,
                        version_number=int(vr["version_number"]),
                        change_summary=vr.get("change_summary") or "",
                        hps_json=vr.get("hps_json") or {},
                        validation_status=vr.get("validation_status") or "pending",
                        created_by=vr.get("created_by") or user_id,
                        created_at=_parse_dt(vr.get("created_at")),
                    ))
            for hr in sb.rest_select("hardware_specifications", params={"project_id": f"eq.{pid}"}):
                if not db.get(HardwareSpecification, hr["id"]):
                    db.add(HardwareSpecification(
                        id=hr["id"], project_id=pid,
                        version_number=int(hr["version_number"]),
                        schema_version=hr.get("schema_version") or "1.0",
                        hps_json=hr.get("hps_json") or {},
                        created_at=_parse_dt(hr.get("created_at")),
                    ))
            for rr in sb.rest_select("validation_reports", params={"project_id": f"eq.{pid}"}):
                if not db.get(ValidationReport, rr["id"]):
                    db.add(ValidationReport(
                        id=rr["id"], project_id=pid,
                        version_number=int(rr["version_number"]),
                        status=rr.get("status") or "passed",
                        checks_json=rr.get("checks_json") or [],
                        summary_json=rr.get("summary_json") or {},
                        created_at=_parse_dt(rr.get("created_at")),
                    ))
            for fr in sb.rest_select("firmware_artifacts", params={"project_id": f"eq.{pid}"}):
                if not db.get(FirmwareArtifact, fr["id"]):
                    db.add(FirmwareArtifact(
                        id=fr["id"], project_id=pid,
                        version_number=int(fr["version_number"]),
                        board_fqbn=fr.get("board_fqbn") or "arduino:avr:uno",
                        filename=fr.get("filename") or "main.ino",
                        source_code=fr.get("source_code") or "",
                        libraries_json=fr.get("libraries_json") or [],
                        compile_status=fr.get("compile_status") or "not_compiled",
                        compiler_output=fr.get("compiler_output") or "",
                        binary_path=fr.get("binary_path"),
                        created_at=_parse_dt(fr.get("created_at")),
                    ))
            for sr in sb.rest_select("simulation_runs", params={"project_id": f"eq.{pid}"}):
                if not db.get(SimulationRun, sr["id"]):
                    db.add(SimulationRun(
                        id=sr["id"], project_id=pid,
                        version_number=int(sr["version_number"]),
                        engine=sr.get("engine") or "ngspice",
                        status=sr.get("status") or "unsupported",
                        config_json=sr.get("config_json") or {},
                        spice_netlist=sr.get("spice_netlist") or "",
                        measurements_json=sr.get("measurements_json") or {},
                        waveforms_json=sr.get("waveforms_json") or [],
                        limitations_json=sr.get("limitations_json") or [],
                        logs=sr.get("logs") or "",
                        duration_ms=sr.get("duration_ms"),
                        created_at=_parse_dt(sr.get("created_at")),
                    ))
            for er in sb.rest_select("project_exports", params={"project_id": f"eq.{pid}"}):
                if not db.get(ProjectExport, er["id"]):
                    db.add(ProjectExport(
                        id=er["id"], project_id=pid,
                        version_number=int(er["version_number"]),
                        filename=er.get("filename") or "export.zip",
                        storage_key=er.get("storage_key") or "",
                        size_bytes=int(er.get("size_bytes") or 0),
                        included_files_json=er.get("included_files_json") or [],
                        created_at=_parse_dt(er.get("created_at")),
                    ))
            for mr in sb.rest_select("assistant_messages", params={"project_id": f"eq.{pid}"}):
                if not db.get(AssistantMessage, mr["id"]):
                    db.add(AssistantMessage(
                        id=mr["id"], project_id=pid,
                        role=mr.get("role") or "user",
                        content=mr.get("content") or "",
                        changes_summary=mr.get("changes_summary"),
                        new_version_number=mr.get("new_version_number"),
                        provider=mr.get("provider"),
                        model=mr.get("model"),
                        created_at=_parse_dt(mr.get("created_at")),
                    ))
            db.commit()
    except Exception as exc:
        db.rollback()
        logger.warning("Supabase hydrate failed for user %s: %s", user_id, exc)
