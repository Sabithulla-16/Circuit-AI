from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.core.security import decrypt_api_key, encrypt_api_key, hash_api_key, mask_api_key
from app.hardware.catalogue import BOARDS_DATA, COMPONENTS_DATA
from app.services.supabase_client import SupabaseError, get_supabase_client


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _uuid() -> str:
    return str(uuid.uuid4())


# ---------------------------------------------------------------------------
# Catalogue (Boards, Board Pins, Components)
# ---------------------------------------------------------------------------

def seed_catalogue_to_supabase() -> None:
    """Idempotently upsert verified boards, board_pins, and components into Supabase."""
    sb = get_supabase_client()
    sb.rest_upsert_strict("boards", BOARDS_DATA, on_conflict="id")

    pin_rows: List[Dict[str, Any]] = []
    for b in BOARDS_DATA:
        for p in b.get("pins", []) or b.get("metadata_json", {}).get("pins", []):
            if isinstance(p, dict) and p.get("pin_name"):
                pin_rows.append({
                    "board_id": b["id"],
                    "pin_name": p["pin_name"],
                    "pin_type": p.get("pin_type", "digital"),
                    "capabilities": p.get("capabilities", []),
                    "voltage": float(p.get("voltage", b["logic_voltage"])),
                    "max_current_ma": float(p.get("max_current_ma", b["recommended_pin_current_ma"])),
                })
    if pin_rows:
        try:
            sb.rest_upsert_strict("board_pins", pin_rows, on_conflict="board_id,pin_name")
        except SupabaseError:
            # Allows startup before user applies the new additive migration; strict errors still raised on app routes.
            pass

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
    sb.rest_upsert_strict("components", comp_rows, on_conflict="id")


def list_boards() -> List[Dict[str, Any]]:
    sb = get_supabase_client()
    return sb.rest_select_strict("boards", {"order": "name.asc"})


def list_components(category: Optional[str] = None, q: Optional[str] = None) -> List[Dict[str, Any]]:
    sb = get_supabase_client()
    params: Dict[str, str] = {"order": "category.asc,name.asc"}
    if category and category != "all":
        params["category"] = f"eq.{category}"
    rows = sb.rest_select_strict("components", params)
    if q:
        ql = q.lower().strip()
        rows = [
            r for r in rows
            if ql in str(r.get("name", "")).lower()
            or ql in str(r.get("model_number", "")).lower()
            or ql in str(r.get("description", "")).lower()
        ]
    return rows


def get_component(component_id: str) -> Optional[Dict[str, Any]]:
    sb = get_supabase_client()
    rows = sb.rest_select_strict("components", {"id": f"eq.{component_id}", "limit": "1"})
    return rows[0] if rows else None


# ---------------------------------------------------------------------------
# Profiles & Encrypted/Hashed User API Keys
# ---------------------------------------------------------------------------

def get_profile(user_id: str) -> Optional[Dict[str, Any]]:
    sb = get_supabase_client()
    rows = sb.rest_select_strict("profiles", {"id": f"eq.{user_id}", "limit": "1"})
    return rows[0] if rows else None


def upsert_profile(user_id: str, email: str, full_name: str = "") -> Dict[str, Any]:
    existing = get_profile(user_id)
    now = _now_iso()
    if existing:
        if full_name and not existing.get("full_name"):
            sb = get_supabase_client()
            updated = sb.rest_update_strict(
                "profiles",
                {"id": f"eq.{user_id}"},
                {"full_name": full_name, "updated_at": now},
            )
            return updated[0] if updated else existing
        return existing

    sb = get_supabase_client()
    row = {
        "id": user_id,
        "email": email,
        "full_name": full_name or email.split("@")[0],
        "preferences": {},
        "created_at": now,
        "updated_at": now,
    }
    res = sb.rest_upsert_strict("profiles", row, on_conflict="id")
    return res[0] if res else row


def update_profile(user_id: str, full_name: Optional[str] = None, preferences: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    current = get_profile(user_id)
    if not current:
        raise SupabaseError("Profile not found.", status_code=404)
    updates: Dict[str, Any] = {"updated_at": _now_iso()}
    if full_name is not None:
        updates["full_name"] = full_name.strip()
    if preferences is not None:
        merged = {**(current.get("preferences") or {})}
        for k, v in preferences.items():
            # Never allow raw API keys inside profiles.preferences
            if k not in ("groq_api_key", "nvidia_api_key"):
                merged[k] = v
        updates["preferences"] = merged
    sb = get_supabase_client()
    res = sb.rest_update_strict("profiles", {"id": f"eq.{user_id}"}, updates)
    return res[0] if res else {**current, **updates}


def get_user_api_key_rows(user_id: str) -> List[Dict[str, Any]]:
    sb = get_supabase_client()
    return sb.rest_select_strict("user_api_keys", {"user_id": f"eq.{user_id}"})


def get_decrypted_user_keys(user_id: str) -> Dict[str, str]:
    """Decrypt user's saved API keys strictly in memory for outbound LLM calls."""
    out: Dict[str, str] = {}
    rows = get_user_api_key_rows(user_id)
    for r in rows:
        prov = str(r.get("provider", "")).lower()
        enc = str(r.get("encrypted_key", "") or "")
        if prov and enc:
            out[prov] = decrypt_api_key(enc)
    return out


def set_user_api_key(user_id: str, provider: str, plain_key: str) -> None:
    """Save encrypted (Fernet) + hashed (SHA-256) API key in Supabase; empty string deletes it."""
    prov = provider.strip().lower()
    sb = get_supabase_client()
    val = (plain_key or "").strip()
    if not val:
        sb.rest_delete_strict("user_api_keys", {"user_id": f"eq.{user_id}", "provider": f"eq.{prov}"})
        return
    row = {
        "user_id": user_id,
        "provider": prov,
        "encrypted_key": encrypt_api_key(val),
        "key_hash": hash_api_key(val),
        "masked_preview": mask_api_key(val),
        "updated_at": _now_iso(),
    }
    sb.rest_upsert_strict("user_api_keys", row, on_conflict="user_id,provider")


# ---------------------------------------------------------------------------
# Projects
# ---------------------------------------------------------------------------

def list_projects(user_id: str, q: Optional[str] = None, status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
    sb = get_supabase_client()
    params: Dict[str, str] = {"user_id": f"eq.{user_id}", "order": "updated_at.desc"}
    if status_filter and status_filter != "all":
        params["status"] = f"eq.{status_filter}"
    rows = sb.rest_select_strict("projects", params)
    if q:
        ql = q.lower().strip()
        rows = [
            r for r in rows
            if ql in str(r.get("name", "")).lower()
            or ql in str(r.get("original_prompt", "")).lower()
            or ql in str(r.get("board_id", "")).lower()
        ]
    return rows


def get_project(project_id: str) -> Optional[Dict[str, Any]]:
    sb = get_supabase_client()
    rows = sb.rest_select_strict("projects", {"id": f"eq.{project_id}", "limit": "1"})
    return rows[0] if rows else None


def create_project(data: Dict[str, Any]) -> Dict[str, Any]:
    sb = get_supabase_client()
    now = _now_iso()
    row = {
        "id": data.get("id") or _uuid(),
        "user_id": data["user_id"],
        "name": data["name"],
        "description": data.get("description", ""),
        "original_prompt": data["original_prompt"],
        "platform": data.get("platform", "arduino"),
        "board_id": data.get("board_id", "arduino_uno_r3"),
        "status": data.get("status", "draft"),
        "current_version": int(data.get("current_version", 1)),
        "clarification_questions": data.get("clarification_questions", []),
        "clarification_answers": data.get("clarification_answers", {}),
        "preferences": data.get("preferences", {}),
        "last_error": data.get("last_error"),
        "created_at": now,
        "updated_at": now,
    }
    return sb.rest_insert_strict("projects", row)


def update_project(project_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
    sb = get_supabase_client()
    payload = {**updates, "updated_at": _now_iso()}
    rows = sb.rest_update_strict("projects", {"id": f"eq.{project_id}"}, payload)
    if not rows:
        raise SupabaseError(f"Project {project_id} not found.", status_code=404)
    return rows[0]


def delete_project(project_id: str) -> None:
    sb = get_supabase_client()
    sb.rest_delete_strict("projects", {"id": f"eq.{project_id}"})


# ---------------------------------------------------------------------------
# Jobs & Events
# ---------------------------------------------------------------------------

def create_job(project_id: str, job_type: str = "generate") -> Dict[str, Any]:
    sb = get_supabase_client()
    return sb.rest_insert_strict(
        "project_jobs",
        {
            "id": _uuid(),
            "project_id": project_id,
            "job_type": job_type,
            "status": "queued",
            "current_stage": "queued",
            "progress": 0,
            "cancel_requested": False,
            "created_at": _now_iso(),
        },
    )


def get_job(job_id: str) -> Optional[Dict[str, Any]]:
    sb = get_supabase_client()
    rows = sb.rest_select_strict("project_jobs", {"id": f"eq.{job_id}", "limit": "1"})
    return rows[0] if rows else None


def get_latest_job(project_id: str) -> Optional[Dict[str, Any]]:
    sb = get_supabase_client()
    rows = sb.rest_select_strict(
        "project_jobs",
        {"project_id": f"eq.{project_id}", "order": "created_at.desc", "limit": "1"},
    )
    return rows[0] if rows else None


def update_job(job_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
    sb = get_supabase_client()
    rows = sb.rest_update_strict("project_jobs", {"id": f"eq.{job_id}"}, updates)
    return rows[0] if rows else updates


def recover_interrupted_jobs() -> int:
    """On server startup, mark any queued/running jobs left behind by a crash/restart as failed."""
    sb = get_supabase_client()
    msg = "Interrupted by server restart. Click Retry Generation to run again."
    now = _now_iso()
    rows = sb.rest_select_strict("project_jobs", {"status": "in.(queued,running)"})
    for job in rows:
        update_job(
            job["id"],
            {
                "status": "failed",
                "current_stage": "failed",
                "error_message": msg,
                "finished_at": now,
            },
        )
        try:
            update_project(job["project_id"], {"status": "failed", "last_error": msg})
            add_event(job["project_id"], "failed", msg, job_id=job["id"], level="error")
        except SupabaseError:
            pass
    return len(rows)


def add_event(
    project_id: str,
    stage: str,
    message: str,
    job_id: Optional[str] = None,
    level: str = "info",
    payload: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    sb = get_supabase_client()
    return sb.rest_insert_strict(
        "project_events",
        {
            "project_id": project_id,
            "job_id": job_id,
            "stage": stage,
            "level": level,
            "message": message,
            "payload": payload or {},
            "created_at": _now_iso(),
        },
    )


def list_events(project_id: str, limit: int = 40, after_id: Optional[int] = None) -> List[Dict[str, Any]]:
    sb = get_supabase_client()
    params: Dict[str, str] = {
        "project_id": f"eq.{project_id}",
        "order": "id.asc" if after_id is not None else "id.desc",
        "limit": str(limit),
    }
    if after_id is not None:
        params["id"] = f"gt.{after_id}"
    return sb.rest_select_strict("project_events", params)


# ---------------------------------------------------------------------------
# HPS, Versions, Validation, Firmware, Simulations, Artifacts, Exports
# ---------------------------------------------------------------------------

def insert_hps(project_id: str, version_number: int, schema_version: str, hps_json: Dict[str, Any]) -> Dict[str, Any]:
    sb = get_supabase_client()
    return sb.rest_insert_strict(
        "hardware_specifications",
        {
            "id": _uuid(),
            "project_id": project_id,
            "version_number": version_number,
            "schema_version": schema_version,
            "hps_json": hps_json,
            "created_at": _now_iso(),
        },
    )


def get_latest_hps(project_id: str) -> Optional[Dict[str, Any]]:
    sb = get_supabase_client()
    rows = sb.rest_select_strict(
        "hardware_specifications",
        {"project_id": f"eq.{project_id}", "order": "version_number.desc,created_at.desc", "limit": "1"},
    )
    return rows[0] if rows else None


def insert_version(
    project_id: str,
    version_number: int,
    change_summary: str,
    hps_json: Dict[str, Any],
    validation_status: str,
    created_by: str,
) -> Dict[str, Any]:
    sb = get_supabase_client()
    return sb.rest_insert_strict(
        "project_versions",
        {
            "id": _uuid(),
            "project_id": project_id,
            "version_number": version_number,
            "change_summary": change_summary,
            "hps_json": hps_json,
            "validation_status": validation_status,
            "created_by": created_by,
            "created_at": _now_iso(),
        },
    )


def list_versions(project_id: str) -> List[Dict[str, Any]]:
    sb = get_supabase_client()
    return sb.rest_select_strict(
        "project_versions",
        {"project_id": f"eq.{project_id}", "order": "version_number.desc"},
    )


def get_version(project_id: str, version_id: str) -> Optional[Dict[str, Any]]:
    sb = get_supabase_client()
    rows = sb.rest_select_strict(
        "project_versions",
        {"id": f"eq.{version_id}", "project_id": f"eq.{project_id}", "limit": "1"},
    )
    return rows[0] if rows else None


def insert_validation_report(
    project_id: str,
    version_number: int,
    status: str,
    checks_json: List[Dict[str, Any]],
    summary_json: Dict[str, Any],
) -> Dict[str, Any]:
    sb = get_supabase_client()
    return sb.rest_insert_strict(
        "validation_reports",
        {
            "id": _uuid(),
            "project_id": project_id,
            "version_number": version_number,
            "status": status,
            "checks_json": checks_json,
            "summary_json": summary_json,
            "created_at": _now_iso(),
        },
    )


def insert_firmware(
    project_id: str,
    version_number: int,
    board_fqbn: str,
    filename: str,
    source_code: str,
    libraries_json: List[str],
    compile_status: str,
    compiler_output: str,
    binary_path: Optional[str] = None,
) -> Dict[str, Any]:
    sb = get_supabase_client()
    return sb.rest_insert_strict(
        "firmware_artifacts",
        {
            "id": _uuid(),
            "project_id": project_id,
            "version_number": version_number,
            "board_fqbn": board_fqbn,
            "filename": filename,
            "source_code": source_code,
            "libraries_json": libraries_json,
            "compile_status": compile_status,
            "compiler_output": compiler_output,
            "binary_path": binary_path,
            "compiled_hex_key": binary_path,
            "created_at": _now_iso(),
        },
    )


def update_firmware(firmware_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
    sb = get_supabase_client()
    rows = sb.rest_update_strict("firmware_artifacts", {"id": f"eq.{firmware_id}"}, updates)
    return rows[0] if rows else updates


def get_latest_firmware(project_id: str) -> Optional[Dict[str, Any]]:
    sb = get_supabase_client()
    rows = sb.rest_select_strict(
        "firmware_artifacts",
        {"project_id": f"eq.{project_id}", "order": "version_number.desc,created_at.desc", "limit": "1"},
    )
    return rows[0] if rows else None


def insert_simulation(
    project_id: str,
    version_number: int,
    engine: str,
    status: str,
    config_json: Dict[str, Any],
    spice_netlist: str,
    measurements_json: Dict[str, Any],
    waveforms_json: List[Dict[str, Any]],
    limitations_json: List[str],
    logs: str,
    duration_ms: Optional[int],
) -> Dict[str, Any]:
    sb = get_supabase_client()
    return sb.rest_insert_strict(
        "simulation_runs",
        {
            "id": _uuid(),
            "project_id": project_id,
            "version_number": version_number,
            "engine": engine,
            "status": status,
            "config_json": config_json,
            "spice_netlist": spice_netlist,
            "measurements_json": measurements_json,
            "waveforms_json": waveforms_json,
            "limitations_json": limitations_json,
            "logs": logs,
            "duration_ms": duration_ms,
            "created_at": _now_iso(),
        },
    )


def list_simulations(project_id: str, limit: int = 10) -> List[Dict[str, Any]]:
    sb = get_supabase_client()
    return sb.rest_select_strict(
        "simulation_runs",
        {"project_id": f"eq.{project_id}", "order": "created_at.desc", "limit": str(limit)},
    )


def insert_artifact(
    project_id: str,
    version_number: int,
    artifact_type: str,
    path_key: str,
    content_type: str,
    size_bytes: int,
    metadata_json: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    sb = get_supabase_client()
    return sb.rest_insert_strict(
        "project_artifacts",
        {
            "id": _uuid(),
            "project_id": project_id,
            "version_number": version_number,
            "artifact_type": artifact_type,
            "path_key": path_key,
            "content_type": content_type,
            "size_bytes": size_bytes,
            "metadata_json": metadata_json or {},
            "created_at": _now_iso(),
        },
    )


def insert_export(
    project_id: str,
    version_number: int,
    filename: str,
    storage_key: str,
    size_bytes: int,
    included_files_json: List[str],
) -> Dict[str, Any]:
    sb = get_supabase_client()
    return sb.rest_insert_strict(
        "project_exports",
        {
            "id": _uuid(),
            "project_id": project_id,
            "version_number": version_number,
            "filename": filename,
            "storage_key": storage_key,
            "size_bytes": size_bytes,
            "included_files_json": included_files_json,
            "created_at": _now_iso(),
        },
    )


def list_exports(project_id: str) -> List[Dict[str, Any]]:
    sb = get_supabase_client()
    return sb.rest_select_strict(
        "project_exports",
        {"project_id": f"eq.{project_id}", "order": "created_at.desc"},
    )


def get_export(project_id: str, export_id: str) -> Optional[Dict[str, Any]]:
    sb = get_supabase_client()
    rows = sb.rest_select_strict(
        "project_exports",
        {"id": f"eq.{export_id}", "project_id": f"eq.{project_id}", "limit": "1"},
    )
    return rows[0] if rows else None


def insert_assistant_message(
    project_id: str,
    role: str,
    content: str,
    changes_summary: Optional[str] = None,
    new_version_number: Optional[int] = None,
    provider: Optional[str] = None,
    model: Optional[str] = None,
) -> Dict[str, Any]:
    sb = get_supabase_client()
    return sb.rest_insert_strict(
        "assistant_messages",
        {
            "id": _uuid(),
            "project_id": project_id,
            "role": role,
            "content": content,
            "changes_summary": changes_summary,
            "new_version_number": new_version_number,
            "provider": provider,
            "model": model,
            "created_at": _now_iso(),
        },
    )


def list_assistant_messages(project_id: str) -> List[Dict[str, Any]]:
    sb = get_supabase_client()
    return sb.rest_select_strict(
        "assistant_messages",
        {"project_id": f"eq.{project_id}", "order": "created_at.asc"},
    )


def insert_ai_log(
    project_id: Optional[str],
    task: str,
    provider: str,
    model: str,
    status: str,
    latency_ms: int = 0,
    prompt_tokens: int = 0,
    completion_tokens: int = 0,
    error_message: Optional[str] = None,
) -> None:
    sb = get_supabase_client()
    try:
        sb.rest_insert_strict(
            "ai_provider_logs",
            {
                "id": _uuid(),
                "project_id": project_id,
                "task": task,
                "provider": provider,
                "model": model,
                "status": status,
                "latency_ms": latency_ms,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "error_message": error_message,
                "created_at": _now_iso(),
            },
        )
    except SupabaseError:
        # Never block user responses if telemetry insert fails before migration is applied
        pass
