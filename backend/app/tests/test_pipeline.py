from __future__ import annotations

import asyncio

from app.schemas.hps import HPSFunctionalRule, HPSProjectMeta, HPSRequirement, HardwareProjectSpec
from app.services.assembly_guide import generate_assembly_guide
from app.services.circuit_planner import plan_circuit
from app.services.component_selector import select_verified_components
from app.services.electrical_validator import validate_hps
from app.services.firmware_generator import generate_arduino_firmware
from app.services.netlist_generator import generate_netlist_data
from app.services.project_exporter import build_project_zip
from app.services.requirement_analyzer import analyze_requirements
from app.services.schematic_generator import generate_kicad_schematic, generate_schematic_svg
from app.services.simulator import generate_spice_netlist
from app.services.wiring_generator import generate_wiring_data


def test_streetlight_end_to_end():
    prompt = "Create an automatic streetlight system using Arduino Uno and an LDR. Turn on an LED when the surrounding environment becomes dark."
    analysis, _, _ = asyncio.run(analyze_requirements(prompt, "arduino_uno_r3"))

    assert "ldr_gl5528" in analysis["selected_component_ids"]
    assert "led_5mm_yellow" in analysis["selected_component_ids"]
    assert "resistor_10k" in analysis["selected_component_ids"]
    assert "resistor_220" in analysis["selected_component_ids"]

    components = select_verified_components("arduino_uno_r3", analysis["selected_component_ids"])
    connections, pin_assignments, power_reqs, fw_cfg, sim_cfg = plan_circuit("arduino_uno_r3", components)

    hps = HardwareProjectSpec(
        project=HPSProjectMeta(
            name=analysis["name"],
            description=analysis["description"],
            original_prompt=prompt,
            board="arduino_uno_r3",
            board_name="Arduino Uno R3",
            fqbn="arduino:avr:uno",
            version_number=1,
        ),
        requirements=[HPSRequirement(**r) for r in analysis["requirements"]],
        components=components,
        pin_assignments=pin_assignments,
        connections=connections,
        power_requirements=power_reqs,
        functional_rules=[HPSFunctionalRule(**rl) for rl in analysis["functional_rules"]],
        firmware=fw_cfg,
        simulation=sim_cfg,
    )

    validation = validate_hps(hps)
    hps.validation = validation
    assert validation.status == "passed"

    netlist = generate_netlist_data(hps)
    assert netlist["net_count"] >= 4
    assert "LDR_SENSE" in str(netlist["kicad_netlist"])

    svg = generate_schematic_svg(hps)
    assert "<svg" in svg and "LDR_SENSE" in svg

    kicad = generate_kicad_schematic(hps)
    assert "(kicad_sch" in kicad

    wiring = generate_wiring_data(hps)
    assert len(wiring["nodes"]) == len(components)
    assert len(wiring["edges"]) == len(connections)

    fw = generate_arduino_firmware(hps)
    assert "LDR_PIN" in fw and "LED_PIN" in fw and "analogRead" in fw

    cir = generate_spice_netlist(hps)
    assert "R_LDR" in cir and "D_LED" in cir

    guide = generate_assembly_guide(hps)
    assert len(guide["steps"]) >= 4

    fname, zip_bytes, included = build_project_zip(hps, fw, {"compile_status": "unavailable"})
    assert fname.endswith(".zip")
    assert len(zip_bytes) > 500
    assert "firmware/src/main.ino" in included
    assert "schematic/preview.svg" in included
    assert "hps.json" in included


def test_irrigation_system_includes_relay_and_manual_control():
    prompt = (
        "Create an automatic irrigation system using Arduino Uno. "
        "Monitor soil moisture and automatically turn on a water pump when the soil becomes dry. "
        "Show the moisture level and provide manual control."
    )
    analysis, _, _ = asyncio.run(analyze_requirements(prompt, "arduino_uno_r3"))
    ids = analysis["selected_component_ids"]
    assert "soil_moisture_module" in ids
    assert "relay_module_5v" in ids
    assert "dc_motor_5v" in ids
    assert "push_button" in ids
    assert "lcd_16x2_i2c" in ids
