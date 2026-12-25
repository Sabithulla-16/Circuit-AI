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
