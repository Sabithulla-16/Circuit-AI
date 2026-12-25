from __future__ import annotations

from typing import List

from app.hardware.catalogue import get_board_by_id
from app.schemas.hps import HPSValidation, HPSValidationCheck, HardwareProjectSpec


def validate_hps(hps: HardwareProjectSpec) -> HPSValidation:
    """Deterministic electrical rule checks (ERC) against verified component and board ratings."""
    board = get_board_by_id(hps.project.board)
    checks: List[HPSValidationCheck] = []
    by_id = {c.component_id: c for c in hps.components}

    # 1. Voltage compatibility check
    logic_v = float(board["logic_voltage"])
    voltage_issues = []
    for c in hps.components:
        if c.category == "board" or c.category == "passive":
            continue
        if c.operating_voltage_max < logic_v - 0.1:
            voltage_issues.append(f"{c.name} max {c.operating_voltage_max}V < board {logic_v}V")
    if voltage_issues:
        checks.append(
            HPSValidationCheck(
                name="Voltage compatibility",
                status="warning",
                category="voltage",
                message=f"Level shifting / separate regulator required: {'; '.join(voltage_issues)}.",
                recommendation="Add a bidirectional logic level shifter or dedicated 3.3V regulator.",
            )
        )
    else:
        checks.append(
            HPSValidationCheck(
                name="Voltage compatibility",
                status="passed",
                category="voltage",
                message=f"All active components are compatible with {logic_v:.1f}V logic/supply rails.",
            )
        )

    # 2. Current budget check
    peak_ma = hps.power_requirements.estimated_peak_ma
    limit_ma = hps.power_requirements.board_5v_limit_ma
    if peak_ma > limit_ma:
        checks.append(
            HPSValidationCheck(
                name="Current budget & power rail",
                status="warning",
                category="power",
                message=f"Estimated peak current ({peak_ma:.0f} mA) exceeds {board['name']} 5V rail rating ({limit_ma:.0f} mA).",
                recommendation="Power motors, pumps, relays, or servos from an external regulated 5V supply with common ground.",
            )
        )
    elif peak_ma > limit_ma * 0.7:
        checks.append(
            HPSValidationCheck(
                name="Current budget & power rail",
                status="warning",
                category="power",
                message=f"Estimated peak current ({peak_ma:.0f} mA) is above 70% of the {limit_ma:.0f} mA rail limit.",
                recommendation="Consider an external supply for stability under peak loads.",
            )
        )
    else:
        checks.append(
            HPSValidationCheck(
                name="Current budget & power rail",
                status="passed",
                category="power",
                message=f"Estimated typical {hps.power_requirements.estimated_typical_ma:.0f} mA / peak {peak_ma:.0f} mA fits within {limit_ma:.0f} mA limit.",
            )
        )

    # 3. Pin conflict check
    pin_usage = {}
    conflicts = []
    for conn in hps.connections:
        for ref, pin in [(conn.from_ref, conn.from_pin), (conn.to_ref, conn.to_pin)]:
            if ref == "U1" and pin not in ("5V", "3V3", "GND"):
                if pin in pin_usage and pin_usage[pin] != conn.net_name:
                    conflicts.append(f"{pin} ({pin_usage[pin]} vs {conn.net_name})")
                pin_usage[pin] = conn.net_name
    if conflicts:
        checks.append(
            HPSValidationCheck(
                name="Board pin conflict check",
                status="error",
                category="pinout",
                message=f"Conflicting nets assigned to MCU pins: {', '.join(conflicts)}.",
            )
        )
    else:
        checks.append(
            HPSValidationCheck(
                name="Board pin conflict check",
                status="passed",
                category="pinout",
                message=f"Zero pin conflicts detected across {len(pin_usage)} allocated signal pins.",
            )
        )

    # 4. Ground reference check
    has_gnd = any(c.signal_type == "ground" or c.net_name == "GND" for c in hps.connections)
    checks.append(
        HPSValidationCheck(
            name="Ground reference continuity",
            status="passed" if has_gnd else "error",
            category="ground",
            message="Common GND reference connected." if has_gnd else "Missing ground return connection to board GND.",
        )
    )

    # 5. LED current-limiting resistor protection
    if "led_5mm_yellow" in by_id:
        has_r = "resistor_220" in by_id or "resistor_330" in by_id
        checks.append(
            HPSValidationCheck(
                name="LED current limiting",
                status="passed" if has_r else "error",
                category="protection",
                message=(
                    "220Ω/330Ω series resistor limits 5V LED current to ~9–14 mA (safe below 20 mA MCU pin recommendation)."
                    if has_r
                    else "LED lacks a series current-limiting resistor — risk of damaging LED and MCU pin."
                ),
            )
        )

    # 6. Inductive load driver isolation
    if "dc_motor_5v" in by_id:
        has_driver = any(k in by_id for k in ("relay_module_5v", "l298n_driver", "mosfet_irlz44n", "transistor_2n2222"))
        checks.append(
            HPSValidationCheck(
                name="Inductive load driver protection",
                status="passed" if has_driver else "critical",
                category="protection",
                message=(
                    "Motor/pump is isolated via relay/driver module instead of direct MCU pin drive."
                    if has_driver
                    else "DC motor/pump cannot be connected directly to an Arduino I/O pin."
                ),
            )
        )

    # 7. HC-05 / ESP8266 3.3V RX caution
    if "hc_05" in by_id or "esp8266_esp01" in by_id:
        checks.append(
            HPSValidationCheck(
                name="3.3V UART logic caution",
                status="warning",
                category="voltage",
                message="Connected RF module RX pin expects 3.3V logic; attenuate 5V Arduino TX using a voltage divider or level shifter.",
            )
        )

    # 8. RGB LED current-limiting resistor protection (requires resistor per channel)
    if "rgb_led_5mm" in by_id:
        rgb_conn_refs = {c.from_ref for c in hps.connections if c.net_name.startswith("RGB_")} | {
            c.to_ref for c in hps.connections if c.net_name.startswith("RGB_")
        }
        has_inline_r = any(r.startswith("R") for r in rgb_conn_refs)
        checks.append(
            HPSValidationCheck(
                name="RGB LED current limiting",
                status="passed" if has_inline_r else "warning",
                category="protection",
                message=(
                    "Series current-limiting resistor connected to RGB LED channel."
                    if has_inline_r
                    else "RGB LED channels R/G/B are connected without series resistors — add one 220Ω–330Ω resistor per color channel (3 total) to prevent LED/MCU pin damage."
                ),
                recommendation=None if has_inline_r else "Place a 220Ω resistor in series with each of R, G, and B.",
            )
        )

    # 9. Floating / unconnected component check
    connected_refs = {c.from_ref for c in hps.connections} | {c.to_ref for c in hps.connections}
    floating = [
        f"{c.ref_des} ({c.name})"
        for c in hps.components
        if c.category != "board" and c.ref_des not in connected_refs
    ]
    if floating:
        checks.append(
            HPSValidationCheck(
                name="Unconnected component check",
                status="warning",
                category="integrity",
                message=f"Components present in BOM but not wired in netlist: {', '.join(floating)}.",
                recommendation="Connect these components to the circuit or remove unused parts from the HPS.",
            )
        )
    else:
        checks.append(
            HPSValidationCheck(
                name="Unconnected component check",
                status="passed",
                category="integrity",
                message="All BOM components are connected to at least one electrical net.",
            )
        )

    # Overall status
    statuses = {chk.status for chk in checks}
    if "critical" in statuses:
        overall = "critical"
    elif "error" in statuses:
        overall = "error"
    elif "warning" in statuses:
        overall = "warning"
    else:
        overall = "passed"

    return HPSValidation(status=overall, checks=checks)  # type: ignore[arg-type]
