from __future__ import annotations

import csv
import io
from typing import Any, Dict, List

from app.schemas.hps import HardwareProjectSpec


def _pin_sort(p: str) -> tuple[int, str]:
    if p == "5V":
        return (0, p)
    if p == "3V3":
        return (1, p)
    if p.startswith("A"):
        return (2, p)
    if p.startswith("D"):
        return (3, f"{int(p[1:]):02d}" if p[1:].isdigit() else p)
    if p == "GND":
        return (5, p)
    return (4, p)


def generate_wiring_data(hps: HardwareProjectSpec) -> Dict[str, Any]:
    """Build React Flow compatible nodes/edges and exact connection table matching schematic_generator 1:1."""
    nodes: List[Dict[str, Any]] = []
    edges: List[Dict[str, Any]] = []

    mcu = next((c for c in hps.components if c.category == "board"), None)
    peripherals = [c for c in hps.components if c.category != "board"]

    # Unique MCU pins used — sorted identically to schematic_generator.py
    mcu_pins: List[str] = []
    for conn in hps.connections:
        if conn.from_ref == "U1" and conn.from_pin not in mcu_pins:
            mcu_pins.append(conn.from_pin)
        if conn.to_ref == "U1" and conn.to_pin not in mcu_pins:
            mcu_pins.append(conn.to_pin)
    if not mcu_pins:
        mcu_pins = ["5V", "GND"]
    mcu_pins.sort(key=_pin_sort)

    nodes.append(
        {
            "id": "U1",
            "type": "hardwareNode",
            "position": {"x": 80, "y": 100},
            "data": {
                "ref_des": "U1",
                "name": mcu.name if mcu else hps.project.board_name,
                "model": mcu.model_number if mcu else "MCU",
                "category": "board",
                "voltage": f"{hps.project.logic_voltage}V",
                "pins": mcu_pins,
                "datasheet_url": mcu.datasheet_url if mcu else None,
            },
        }
    )

    for idx, comp in enumerate(peripherals):
        col = idx % 2
        row = idx // 2
        # Preserve exact pin order from hps.connections (matches schematic_generator.py 1:1)
        comp_pins: List[str] = []
        for conn in hps.connections:
            if conn.from_ref == comp.ref_des and conn.from_pin not in comp_pins:
                comp_pins.append(conn.from_pin)
            if conn.to_ref == comp.ref_des and conn.to_pin not in comp_pins:
                comp_pins.append(conn.to_pin)
        if not comp_pins:
            comp_pins = [p["name"] for p in comp.pins[:4]] or ["1", "2"]
        nodes.append(
            {
                "id": comp.ref_des,
                "type": "hardwareNode",
                "position": {"x": 460 + col * 310, "y": 60 + row * 170},
                "data": {
                    "ref_des": comp.ref_des,
                    "name": comp.name,
                    "model": comp.value or comp.model_number,
                    "category": comp.category,
                    "voltage": f"{comp.nominal_voltage}V",
                    "current_ma": f"{comp.typical_current_ma} mA",
                    "pins": comp_pins,
                    "simulation_support": comp.simulation_support,
                    "datasheet_url": comp.datasheet_url,
                },
            }
        )

    connection_table: List[Dict[str, str]] = []
    for idx, conn in enumerate(hps.connections):
        wire_num = idx + 1
        edges.append(
            {
                "id": conn.id,
                "source": conn.from_ref,
                "target": conn.to_ref,
                "label": f"{wire_num}",
                "animated": conn.signal_type in ("pwm", "analog", "i2c", "uart"),
                "style": {"stroke": conn.wire_color, "strokeWidth": 2},
                "data": {
                    "wire_index": wire_num,
                    "net_name": conn.net_name,
                    "from_pin": conn.from_pin,
                    "to_pin": conn.to_pin,
                    "signal_type": conn.signal_type,
                    "notes": conn.notes,
                },
            }
        )
        connection_table.append(
            {
                "id": conn.id,
                "net": conn.net_name,
                "source": f"{conn.from_ref} {conn.from_pin}",
                "destination": f"{conn.to_ref} {conn.to_pin}",
                "signal_type": conn.signal_type,
                "wire_color": conn.wire_color,
                "notes": conn.notes,
            }
        )

    return {
        "nodes": nodes,
        "edges": edges,
        "connections": connection_table,
    }


def generate_connections_csv(hps: HardwareProjectSpec) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["ID", "Net", "Source Ref", "Source Pin", "Destination Ref", "Destination Pin", "Signal Type", "Notes"])
    for c in hps.connections:
        writer.writerow([c.id, c.net_name, c.from_ref, c.from_pin, c.to_ref, c.to_pin, c.signal_type, c.notes])
    return buf.getvalue()
