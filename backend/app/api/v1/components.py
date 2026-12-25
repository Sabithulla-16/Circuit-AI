from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.repositories import supabase_repo as repo
from app.services.supabase_client import SupabaseError

router = APIRouter(tags=["components"])


@router.get("/boards")
def list_boards():
    try:
        rows = repo.list_boards()
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return [
        {
            "id": b["id"],
            "name": b["name"],
            "platform": b.get("platform", "arduino"),
            "fqbn": b["fqbn"],
            "mcu": b["mcu"],
            "operating_voltage": b["operating_voltage"],
            "logic_voltage": b["logic_voltage"],
            "max_pin_current_ma": b["max_pin_current_ma"],
            "recommended_pin_current_ma": b["recommended_pin_current_ma"],
            "max_5v_rail_ma": b["max_5v_rail_ma"],
            "max_3v3_rail_ma": b["max_3v3_rail_ma"],
            "datasheet_url": b.get("datasheet_url"),
            "verification_status": b.get("verification_status", "verified"),
            "metadata": b.get("metadata_json") or {},
        }
        for b in rows
    ]


@router.get("/components")
def list_components(
    category: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
):
    try:
        rows = repo.list_components(category=category, q=q)
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return [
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
            "required_libraries": c.get("required_libraries") or [],
            "pins": c.get("pins_json") or [],
        }
        for c in rows
    ]


@router.get("/components/{component_id}")
def get_component(component_id: str):
    try:
        c = repo.get_component(component_id)
    except SupabaseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    if not c:
        raise HTTPException(status_code=404, detail="Component not found.")
    return {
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
        "required_libraries": c.get("required_libraries") or [],
        "pins": c.get("pins_json") or [],
    }
