from __future__ import annotations

from typing import Any, Dict, List

from app.schemas.hps import HardwareProjectSpec

COLOR_NAMES = {
    "#ef4444": "Red (5V Power)",
    "#64748b": "Black / Gray (GND)",
    "#f59e0b": "Amber (Analog)",
    "#eab308": "Yellow (Analog)",
    "#22c55e": "Green (PWM)",
    "#38bdf8": "Blue (Digital / I2C SDA)",
    "#818cf8": "Indigo (Clock / I2C SCL)",
    "#f97316": "Orange (Control / Relay)",
    "#a78bfa": "Violet (Button / Input)",
    "#14b8a6": "Teal (Data)",
}


def generate_assembly_guide(hps: HardwareProjectSpec) -> Dict[str, Any]:
    """Generate a thorough, bench-ready numbered assembly guide matching the canonical HPS 1:1."""
    tools = [
        "Solderless breadboard (half-size or full-size)",
        "Jumper wires (male-to-male and male-to-female as required by modules)",
        f"USB data cable compatible with {hps.project.board_name}",
        "Digital multimeter (to verify 5V rail voltage and continuity before power-up)",
    ]
    if hps.power_requirements.external_supply_recommended:
        tools.append("Regulated external 5V DC power supply (with common GND jumper to Arduino)")

    comp_lookup = {c.ref_des: c for c in hps.components}
    steps: List[Dict[str, Any]] = []
    step_num = 1

    # Phase 1: Preparation
    steps.append({
        "step": step_num,
        "phase": "Preparation",
        "title": "Unplug power and verify BOM parts",
        "details": (
            f"Disconnect USB and any external power from the {hps.project.board_name} ({hps.project.fqbn}). "
            f"Lay out all {len(hps.components)} components on an anti-static surface and match each part's model number against the BOM tab."
        ),
        "wire": None,
        "warning": "Never insert or move jumper wires while the board is energized.",
    })
    step_num += 1

    if hps.power_requirements.external_supply_recommended:
        steps.append({
            "step": step_num,
            "phase": "Power Architecture",
            "title": "Prepare dedicated external power supply",
            "details": (
                f"{hps.power_requirements.external_supply_reason or 'Use a regulated external 5V supply.'} "
                f"Estimated typical load is {hps.power_requirements.estimated_typical_ma} mA and peak load is {hps.power_requirements.estimated_peak_ma} mA. "
                "Always tie the external supply negative (-) terminal to Arduino GND so logic levels share a common reference."
            ),
            "wire": "Black / Gray (Common GND)",
            "warning": "Do NOT power pumps, motors, or high-current loads directly from Arduino GPIO or 5V pins.",
        })
        step_num += 1

    # Phase 2: Breadboard Rails
    steps.append({
        "step": step_num,
        "phase": "Power Rails",
        "title": "Establish breadboard 5V and GND distribution rails",
        "details": (
            f"Use a red jumper to connect {hps.project.board_name} `5V` → breadboard `+` rail. "
            f"Use a black jumper to connect {hps.project.board_name} `GND` → breadboard `−` rail. "
            "If using a full-size breadboard, bridge any split in the center of the power rails."
        ),
        "wire": "Red (5V) & Black (GND)",
        "warning": "Double-check that 5V and GND are never bridged together.",
    })
    step_num += 1

    # Phase 3: Exact connection-by-connection wiring
    for idx, conn in enumerate(hps.connections, start=1):
        src_c = comp_lookup.get(conn.from_ref)
        dst_c = comp_lookup.get(conn.to_ref)
        src_label = f"{conn.from_ref} ({src_c.name if src_c else conn.from_ref})"
        dst_label = f"{conn.to_ref} ({dst_c.name if dst_c else conn.to_ref})"
        color_lbl = COLOR_NAMES.get(conn.wire_color, conn.signal_type.upper())

        polarity_warn = None
        if conn.to_ref.startswith("D") and conn.to_pin == "A":
            polarity_warn = "LED polarity: Anode (+) is the longer leg and goes toward the resistor/MCU pin."
        elif conn.to_ref.startswith("D") and conn.to_pin == "K":
            polarity_warn = "LED polarity: Cathode (−) is the shorter leg / flat edge and connects to GND."
        elif conn.net_name == "VCC_3V3":
            polarity_warn = "3.3V ONLY — connecting this module to 5V can permanently damage it."

        steps.append({
            "step": step_num,
            "phase": "Wiring",
            "title": f"Wire #{idx}: {conn.net_name} ({conn.from_ref}.{conn.from_pin} → {conn.to_ref}.{conn.to_pin})",
            "details": (
                f"Connect **{src_label}** pin `{conn.from_pin}` to **{dst_label}** pin `{conn.to_pin}`. "
                f"{conn.notes or f'Signal class: {conn.signal_type}.'}"
            ),
            "wire": color_lbl,
            "warning": polarity_warn,
        })
        step_num += 1

    # Phase 4: Pre-Power Safety Check
    steps.append({
        "step": step_num,
        "phase": "Inspection",
        "title": "Continuity and polarity inspection (power still OFF)",
        "details": (
            "Visually trace every jumper wire against the Wiring Diagram tab and the pin-to-pin table. "
            "If you have a multimeter, measure resistance between the 5V and GND rails — it should NOT read 0 Ω (short circuit)."
        ),
        "wire": None,
        "warning": "If resistance between 5V and GND is near 0 Ω, find and fix the short before plugging in USB.",
    })
    step_num += 1

    # Phase 5: Firmware Upload
    libs = ", ".join(hps.firmware.libraries) if hps.firmware.libraries else "None (uses built-in Arduino core only)"
    steps.append({
        "step": step_num,
        "phase": "Firmware",
        "title": f"Upload firmware to {hps.project.board_name}",
        "details": (
            f"Open the Firmware tab (or `firmware/src/main.ino` from the exported ZIP) in Arduino IDE. "
            f"Select board **{hps.project.board_name}** (`{hps.project.fqbn}`) and the correct USB serial port. "
            f"Required libraries: {libs}. Click Upload."
        ),
        "wire": None,
        "warning": None,
    })
    step_num += 1

    # Phase 6: Testing & Calibration
    pin_summary = ", ".join(f"{k}={v}" for k, v in hps.firmware.pin_definitions.items()) or "see HPS"
    steps.append({
        "step": step_num,
        "phase": "Testing",
        "title": "Verify live telemetry and calibrate thresholds",
        "details": (
            f"Open Serial Monitor at **{hps.firmware.serial_baud} baud**. "
            f"Active signal pins: `{pin_summary}`. "
            "Confirm readings respond cleanly when you stimulate each sensor (e.g., cover LDR, test soil probe, press override button), "
            "then adjust threshold constants in `main.ino` if needed for your environment."
        ),
        "wire": None,
        "warning": "Automated ERC checks do not guarantee physical safety or functionality. Always verify hardware limits before unattended operation.",
    })

    troubleshooting = [
        ("No Serial Monitor output", f"Confirm baud rate is `{hps.firmware.serial_baud}`, USB cable carries data (not charge-only), and the correct COM port is selected."),
        ("Sensor reading stuck at 0 or 1023", "Verify 5V/GND rails reach the sensor and check analog signal jumper seating (e.g., A0 midpoint for LDR divider)."),
        ("OLED / I2C LCD stays blank", "Confirm SDA/SCL pins match the board (Uno/Nano: A4/A5, Mega: D20/D21). Try alternate I2C address (`0x3C` vs `0x3D` for OLED, `0x27` vs `0x3F` for LCD)."),
        ("Arduino resets when actuator activates", "Inrush current is dipping the 5V rail. Move the actuator to a dedicated external 5V supply with common GND."),
    ]

    md = [
        f"# Assembly Guide — {hps.project.name}",
        "",
        f"**Board:** {hps.project.board_name} (`{hps.project.fqbn}`)  ",
        f"**HPS Version:** v{hps.schema_version} (Rev {hps.project.version_number})  ",
        f"**ERC Status:** {hps.validation.status.upper()}  ",
        f"**Power Budget:** {hps.power_requirements.estimated_typical_ma} mA typ / {hps.power_requirements.estimated_peak_ma} mA peak",
        "",
        "## Required Tools",
        *[f"- {t}" for t in tools],
        "",
        "## Bill of Materials",
        "| Ref | Component | Model / Value | Qty | Nominal V |",
        "| --- | --- | --- | --- | --- |",
        *[f"| {c.ref_des} | {c.name} | {c.value or c.model_number} | {c.quantity} | {c.nominal_voltage}V |" for c in hps.components],
        "",
        "## Step-by-Step Instructions",
    ]
    for s in steps:
        wire_info = f" _[Wire: {s['wire']}]_" if s.get("wire") else ""
        md.append(f"### Step {s['step']} ({s['phase']}): {s['title']}{wire_info}")
        md.append(s["details"])
        if s["warning"]:
            md.append(f"> **Caution:** {s['warning']}")
        md.append("")

    md.append("## Troubleshooting")
    for issue, fix in troubleshooting:
        md.append(f"- **{issue}:** {fix}")

    return {
        "tools": tools,
        "steps": steps,
        "troubleshooting": [{"issue": i, "fix": f} for i, f in troubleshooting],
        "markdown": "\n".join(md),
    }
