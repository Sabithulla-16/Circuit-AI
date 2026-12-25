from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.hardware.catalogue import get_board_by_id
from app.models.db_models import Project
from app.schemas.hps import HardwareProjectSpec
from app.services.circuit_planner import plan_circuit
from app.services.component_selector import select_verified_components
from app.services.llm.router import ModelRouter
from app.services.pipeline import persist_hps_artifacts


async def handle_assistant_message(
    db: Session,
    project: Project,
    hps: HardwareProjectSpec,
    user_message: str,
    user_id: str,
    apply_changes: bool = True,
    user_keys: Optional[Dict[str, str]] = None,
) -> Tuple[str, Optional[str], Optional[int], str, str]:
    """
    Answer engineering questions using the canonical HPS, or apply requested hardware revisions
    (e.g., adding an OLED display, buzzer, push button, or switching Arduino board) as a new version.
    """
    msg = user_message.lower()
    current_comp_ids = [c.component_id for c in hps.components if c.category != "board"]
    new_comp_ids = list(current_comp_ids)
    new_board_id = hps.project.board
    change_notes: List[str] = []

    if apply_changes:
        if any(k in msg for k in ["add oled", "add an oled", "ssd1306"]):
            if "oled_ssd1306_i2c" not in new_comp_ids:
                new_comp_ids.append("oled_ssd1306_i2c")
                change_notes.append("Added OLED 0.96\" SSD1306 (I2C) display")
        if any(k in msg for k in ["add lcd", "add an lcd", "16x2"]):
            if "lcd_16x2_i2c" not in new_comp_ids:
                new_comp_ids.append("lcd_16x2_i2c")
                change_notes.append("Added I2C LCD 16x2 display")
        if any(k in msg for k in ["add buzzer", "add a buzzer", "alarm"]):
            if "buzzer_active_5v" not in new_comp_ids:
                new_comp_ids.append("buzzer_active_5v")
                change_notes.append("Added 5V active piezo buzzer")
        if any(k in msg for k in ["add manual", "manual control", "add button", "override button"]):
            if "push_button" not in new_comp_ids:
                new_comp_ids.append("push_button")
                change_notes.append("Added tactile push button for manual override")
        if any(k in msg for k in ["mega", "2560"]) and any(k in msg for k in ["switch", "replace", "change", "use"]):
            if new_board_id != "arduino_mega_2560":
                new_board_id = "arduino_mega_2560"
                change_notes.append("Switched target board to Arduino Mega 2560")
        elif "nano" in msg and any(k in msg for k in ["switch", "replace", "change", "use"]):
            if new_board_id != "arduino_nano_classic":
                new_board_id = "arduino_nano_classic"
                change_notes.append("Switched target board to Arduino Nano Classic")
        elif "leonardo" in msg and any(k in msg for k in ["switch", "replace", "change", "use"]):
            if new_board_id != "arduino_leonardo":
                new_board_id = "arduino_leonardo"
                change_notes.append("Switched target board to Arduino Leonardo")

    if change_notes:
        board = get_board_by_id(new_board_id)
        components = select_verified_components(new_board_id, new_comp_ids)
        connections, pin_assignments, power_reqs, fw_cfg, sim_cfg = plan_circuit(new_board_id, components)
        next_ver = hps.project.version_number + 1
        updated = hps.model_copy(deep=True)
        updated.project.board = board["id"]
        updated.project.board_name = board["name"]
        updated.project.fqbn = board["fqbn"]
        updated.project.version_number = next_ver
        updated.components = components
        updated.connections = connections
        updated.pin_assignments = pin_assignments
        updated.power_requirements = power_reqs
        updated.firmware = fw_cfg
        updated.simulation = sim_cfg

        summary = "; ".join(change_notes)
        persist_hps_artifacts(
            db=db,
            project=project,
            hps=updated,
            change_summary=f"Assistant revision: {summary}",
            user_id=user_id,
            run_compile=True,
            run_sim=True,
        )
        reply = (
            f"Updated your project to **v{next_ver}**: {summary}.\n\n"
            f"- Components: {len(updated.components)} parts\n"
            f"- Connections: {len(updated.connections)} nets/wires\n"
            f"- ERC Validation: **{updated.validation.status.upper()}**\n\n"
            "All schematics, wiring diagrams, BOM, assembly guide, and firmware were regenerated from the updated HPS."
        )
        return reply, summary, next_ver, "deterministic-hps", "revision-engine"

    # Try LLM for contextual explanation when configured
    router = ModelRouter(user_keys=user_keys)
    if router.any_configured():
        hps_compact = {
            "project": hps.project.model_dump(),
            "components": [{"ref": c.ref_des, "name": c.name, "role": c.role, "v": c.nominal_voltage, "ma": c.typical_current_ma} for c in hps.components],
            "connections": [{"net": c.net_name, "from": f"{c.from_ref}.{c.from_pin}", "to": f"{c.to_ref}.{c.to_pin}", "notes": c.notes} for c in hps.connections],
            "validation": hps.validation.model_dump(),
            "firmware_pins": hps.firmware.pin_definitions,
        }
        try:
            resp = await router.generate(
                task="explanation",
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are an expert electronics engineer embedded inside Prompt-to-Circuit AI. "
                            "Answer the user's question strictly using the provided canonical HPS JSON. "
                            "Never invent pin numbers or electrical specifications. "
                            "Format clearly using Markdown (tables for pinouts/specs, bullet lists, and code blocks). "
                            "Finish your response completely without trailing off."
                        ),
                    },
                    {"role": "user", "content": f"Current HPS:\n{json.dumps(hps_compact)}\n\nQuestion: {user_message}"},
                ],
                db=db,
                project_id=project.id,
                temperature=0.25,
                max_tokens=2048,
            )
            if resp:
                return resp.text, None, None, resp.provider, resp.model
        except Exception:
            pass

    # Deterministic HPS-aware explanation fallback
    comp_lines = [f"- **{c.ref_des} ({c.name})**: {c.role} ({c.nominal_voltage}V, ~{c.typical_current_ma}mA)" for c in hps.components]
    pin_lines = [f"- `{k}` → `{v}`" for k, v in hps.firmware.pin_definitions.items()]
    if "why" in msg or "explain" in msg or "pin" in msg or "component" in msg:
        text = (
            f"### {hps.project.name} (v{hps.project.version_number})\n"
            f"This design runs on **{hps.project.board_name}** (`{hps.project.fqbn}`) with ERC status **{hps.validation.status.upper()}**.\n\n"
            f"**Selected Components:**\n" + "\n".join(comp_lines) + "\n\n"
            f"**Pin Assignments:**\n" + ("\n".join(pin_lines) if pin_lines else "- Power/ground connections only") + "\n\n"
            "_Tip: You can ask me to `add OLED display`, `add buzzer`, `add manual button`, or `switch to Arduino Mega` to regenerate the HPS._"
        )
        return text, None, None, "deterministic-hps", "explainer"

    return (
        f"I inspected **{hps.project.name} v{hps.project.version_number}** ({len(hps.components)} components, {len(hps.connections)} connections, ERC: {hps.validation.status.upper()}). "
        "Try asking *\"Explain this circuit\"*, *\"Why is each pin used?\"*, *\"Add an OLED display\"*, *\"Add a buzzer\"*, *\"Add manual button\"*, or *\"Switch to Arduino Mega\"*.",
        None,
        None,
        "deterministic-hps",
        "explainer",
    )
