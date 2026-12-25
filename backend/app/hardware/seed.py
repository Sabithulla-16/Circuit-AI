from __future__ import annotations

from sqlalchemy.orm import Session

from app.hardware.catalogue import BOARDS_DATA, COMPONENTS_DATA
from app.models.db_models import Board, BoardPin, Component


def seed_hardware_catalogue(db: Session) -> None:
    """Idempotently seed verified boards, pins, and components."""
    for b in BOARDS_DATA:
        existing = db.get(Board, b["id"])
        if not existing:
            board = Board(
                id=b["id"],
                name=b["name"],
                platform=b["platform"],
                fqbn=b["fqbn"],
                mcu=b["mcu"],
                operating_voltage=b["operating_voltage"],
                logic_voltage=b["logic_voltage"],
                max_pin_current_ma=b["max_pin_current_ma"],
                recommended_pin_current_ma=b["recommended_pin_current_ma"],
                max_5v_rail_ma=b["max_5v_rail_ma"],
                max_3v3_rail_ma=b["max_3v3_rail_ma"],
                kicad_symbol=b.get("kicad_symbol"),
                kicad_footprint=b.get("kicad_footprint"),
                datasheet_url=b.get("datasheet_url"),
                verification_status=b.get("verification_status", "verified"),
                last_verified=b.get("last_verified", "2025-01-15"),
                metadata_json=b.get("metadata_json", {}),
            )
            db.add(board)
            db.flush()

            meta = b.get("metadata_json", {})
            pwm_set = set(meta.get("pwm_pins", []))
            i2c_map = meta.get("i2c_pins", {})
            uart_map = meta.get("uart_pins", {})
            for pin in meta.get("digital_pins", []):
                caps = ["digital"]
                if pin in pwm_set:
                    caps.append("pwm")
                if pin in i2c_map.values():
                    caps.append("i2c")
                if pin in uart_map.values():
                    caps.append("uart")
                db.add(
                    BoardPin(
                        board_id=b["id"],
                        pin_name=pin,
                        pin_type="digital",
                        capabilities=caps,
                        voltage=b["logic_voltage"],
                        max_current_ma=b["recommended_pin_current_ma"],
                    )
                )
            for pin in meta.get("analog_pins", []):
                caps = ["analog", "digital"]
                if pin in i2c_map.values():
                    caps.append("i2c")
                db.add(
                    BoardPin(
                        board_id=b["id"],
                        pin_name=pin,
                        pin_type="analog",
                        capabilities=caps,
                        voltage=b["logic_voltage"],
                        max_current_ma=b["recommended_pin_current_ma"],
                    )
                )
            for p_name, p_v in [("5V", 5.0), ("3V3", 3.3), ("GND", 0.0)]:
                db.add(
                    BoardPin(
                        board_id=b["id"],
                        pin_name=p_name,
                        pin_type="ground" if p_name == "GND" else "power",
                        capabilities=["ground" if p_name == "GND" else "power"],
                        voltage=p_v,
                        max_current_ma=b["max_5v_rail_ma"] if p_name == "5V" else (b["max_3v3_rail_ma"] if p_name == "3V3" else 500.0),
                    )
                )

    for c in COMPONENTS_DATA:
        existing_c = db.get(Component, c["id"])
        if not existing_c:
            db.add(
                Component(
                    id=c["id"],
                    name=c["name"],
                    category=c["category"],
                    manufacturer=c["manufacturer"],
                    model_number=c["model_number"],
                    description=c["description"],
                    operating_voltage_min=c["operating_voltage_min"],
                    operating_voltage_max=c["operating_voltage_max"],
                    nominal_voltage=c["nominal_voltage"],
                    typical_current_ma=c["typical_current_ma"],
                    max_current_ma=c["max_current_ma"],
                    interface_type=c["interface_type"],
                    kicad_symbol=c.get("kicad_symbol"),
                    kicad_footprint=c.get("kicad_footprint"),
                    datasheet_url=c.get("datasheet_url"),
                    simulation_support=c.get("simulation_support", "unsupported"),
                    simulation_notes=c.get("simulation_notes", ""),
                    verification_status=c.get("verification_status", "verified"),
                    requires_driver=c.get("requires_driver", False),
                    required_libraries=c.get("required_libraries", []),
                    pins_json=c.get("pins_json", []),
                    extra_json=c.get("extra_json", {}),
                )
            )
    db.commit()
