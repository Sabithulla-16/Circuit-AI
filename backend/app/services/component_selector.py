from __future__ import annotations

from typing import Dict, List

from app.hardware.catalogue import get_board_by_id, get_component_by_id
from app.schemas.hps import HPSComponent


def _ref_prefix(component_id: str, category: str) -> str:
    if component_id.startswith("resistor"):
        return "R"
    if component_id.startswith("capacitor"):
        return "C"
    if component_id.startswith("led") or "rgb_led" in component_id:
        return "D"
    if component_id.startswith("diode"):
        return "D"
    if component_id.startswith("transistor") or component_id.startswith("mosfet"):
        return "Q"
    if "relay" in component_id:
        return "K"
    if "button" in component_id:
        return "SW"
    if "motor" in component_id or "servo" in component_id:
        return "M"
    if "buzzer" in component_id:
        return "BZ"
    if category == "display":
        return "DISP"
    if category == "sensor":
        return "S"
    return "U"


def select_verified_components(board_id: str, component_ids: List[str]) -> List[HPSComponent]:
    """Instantiate typed HPSComponent objects strictly from the verified catalogue."""
    board = get_board_by_id(board_id)
    selected: List[HPSComponent] = [
        HPSComponent(
            ref_des="U1",
            component_id=board["id"],
            name=board["name"],
            category="board",
            manufacturer="Arduino",
            model_number=board["mcu"],
            quantity=1,
            role="Primary microcontroller board",
            operating_voltage_min=board["operating_voltage"],
            operating_voltage_max=board["operating_voltage"],
            nominal_voltage=board["operating_voltage"],
            typical_current_ma=45.0,
            max_current_ma=board["max_5v_rail_ma"],
            interface_type="mcu",
            kicad_symbol=board.get("kicad_symbol"),
            kicad_footprint=board.get("kicad_footprint"),
            datasheet_url=board.get("datasheet_url"),
            simulation_support="partial",
            simulation_notes="Digital MCU pins are represented as voltage sources in ngspice; ATmega firmware execution is not simulated.",
            verification_status="verified",
            pins=[],
        )
    ]

    prefix_counters: Dict[str, int] = {"U": 1}

    for cid in dict.fromkeys(component_ids):
        comp = get_component_by_id(cid)
        if not comp:
            continue
        prefix = _ref_prefix(cid, comp["category"])
        prefix_counters[prefix] = prefix_counters.get(prefix, 0) + 1
        ref_des = f"{prefix}{prefix_counters[prefix]}"
        extra = comp.get("extra_json") or {}

        selected.append(
            HPSComponent(
                ref_des=ref_des,
                component_id=comp["id"],
                name=comp["name"],
                category=comp["category"],
                manufacturer=comp["manufacturer"],
                model_number=comp["model_number"],
                quantity=1,
                role=comp["description"][:140],
                operating_voltage_min=comp["operating_voltage_min"],
                operating_voltage_max=comp["operating_voltage_max"],
                nominal_voltage=comp["nominal_voltage"],
                typical_current_ma=comp["typical_current_ma"],
                max_current_ma=comp["max_current_ma"],
                interface_type=comp["interface_type"],
                kicad_symbol=comp.get("kicad_symbol"),
                kicad_footprint=comp.get("kicad_footprint"),
                datasheet_url=comp.get("datasheet_url"),
                simulation_support=comp.get("simulation_support", "unsupported"),
                simulation_notes=comp.get("simulation_notes", ""),
                verification_status=comp.get("verification_status", "verified"),
                value=extra.get("value"),
                pins=comp.get("pins_json", []),
            )
        )
    return selected
