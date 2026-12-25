from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.db_models import Board, Component

router = APIRouter(tags=["components"])


@router.get("/boards")
def list_boards(db: Session = Depends(get_db)):
    rows = db.query(Board).order_by(Board.name).all()
    return [
        {
            "id": b.id,
            "name": b.name,
            "platform": b.platform,
            "fqbn": b.fqbn,
            "mcu": b.mcu,
            "operating_voltage": b.operating_voltage,
            "logic_voltage": b.logic_voltage,
            "max_pin_current_ma": b.max_pin_current_ma,
            "recommended_pin_current_ma": b.recommended_pin_current_ma,
            "max_5v_rail_ma": b.max_5v_rail_ma,
            "max_3v3_rail_ma": b.max_3v3_rail_ma,
            "datasheet_url": b.datasheet_url,
            "verification_status": b.verification_status,
            "metadata": b.metadata_json,
        }
        for b in rows
    ]


@router.get("/components")
def list_components(
    category: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(Component)
    if category and category != "all":
        query = query.filter(Component.category == category)
    rows = query.order_by(Component.category, Component.name).all()
    if q:
        ql = q.lower().strip()
        rows = [
            r for r in rows
            if ql in r.name.lower() or ql in r.model_number.lower() or ql in r.description.lower()
        ]
    return [
        {
            "id": c.id,
            "name": c.name,
            "category": c.category,
            "manufacturer": c.manufacturer,
            "model_number": c.model_number,
            "description": c.description,
            "operating_voltage_min": c.operating_voltage_min,
            "operating_voltage_max": c.operating_voltage_max,
            "nominal_voltage": c.nominal_voltage,
            "typical_current_ma": c.typical_current_ma,
            "max_current_ma": c.max_current_ma,
            "interface_type": c.interface_type,
            "kicad_symbol": c.kicad_symbol,
            "kicad_footprint": c.kicad_footprint,
            "datasheet_url": c.datasheet_url,
            "simulation_support": c.simulation_support,
            "simulation_notes": c.simulation_notes,
            "verification_status": c.verification_status,
            "last_verified": c.last_verified,
            "required_libraries": c.required_libraries,
            "pins": c.pins_json,
        }
        for c in rows
    ]


@router.get("/components/{component_id}")
def get_component(component_id: str, db: Session = Depends(get_db)):
    c = db.get(Component, component_id)
    if not c:
        raise HTTPException(status_code=404, detail="Component not found.")
    return {
        "id": c.id,
        "name": c.name,
        "category": c.category,
        "manufacturer": c.manufacturer,
        "model_number": c.model_number,
        "description": c.description,
        "operating_voltage_min": c.operating_voltage_min,
        "operating_voltage_max": c.operating_voltage_max,
        "nominal_voltage": c.nominal_voltage,
        "typical_current_ma": c.typical_current_ma,
        "max_current_ma": c.max_current_ma,
        "interface_type": c.interface_type,
        "kicad_symbol": c.kicad_symbol,
        "kicad_footprint": c.kicad_footprint,
        "datasheet_url": c.datasheet_url,
        "simulation_support": c.simulation_support,
        "simulation_notes": c.simulation_notes,
        "verification_status": c.verification_status,
        "last_verified": c.last_verified,
        "required_libraries": c.required_libraries,
        "pins": c.pins_json,
    }
