from __future__ import annotations

import csv
import io
from typing import Any, Dict, List

from app.schemas.hps import HardwareProjectSpec


def generate_wiring_data(hps: HardwareProjectSpec) -> Dict[str, Any]:
    """Build React Flow compatible nodes/edges and exact connection table strictly from HPS."""
    nodes: List[Dict[str, Any]] = []
    edges: List[Dict[str, Any]] = []

    mcu = next((c for c in hps.components if c.category == "board"), None)
    peripherals = [c for c in hps.components if c.category != "board"]

    # Unique MCU pins used
    mcu_pins = sorted(
        {
            p
            for conn in hps.connections
            for r, p in [(conn.from_ref, conn.from_pin), (conn.to_ref, conn.to_pin)]
            if r == "U1"
        }
    )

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
        comp_pins = sorted(
            {
                p
                for conn in hps.connections
                for r, p in [(conn.from_ref, conn.from_pin), (conn.to_ref, conn.to_pin)]
                if r == comp.ref_des
            }
        )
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
    for conn in hps.connections:
        edges.append(
            {
                "id": conn.id,
                "source": conn.from_ref,
                "target": conn.to_ref,
                "label": f"{conn.from_pin} → {conn.to_pin} ({conn.net_name})",
                "animated": conn.signal_type in ("pwm", "analog", "i2c", "uart"),
                "style": {"stroke": conn.wire_color, "strokeWidth": 2},
                "data": {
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
