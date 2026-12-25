from __future__ import annotations

import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List

from app.core.config import get_settings
from app.schemas.hps import HardwareProjectSpec


def generate_spice_netlist(hps: HardwareProjectSpec, duration_ms: int = 100) -> str:
    """
    Generate a real ngspice-compatible .cir netlist for supported analog subcircuits.
    Explicitly comments unsupported digital/MCU components.
    """
    by_id = {c.component_id: c for c in hps.components}
    lines = [
        f"* Prompt-to-Circuit AI — ngspice Netlist",
        f"* Project: {hps.project.name}",
        f"* HPS v{hps.schema_version} Rev {hps.project.version_number}",
        "* NOTE: ngspice simulates supported analog/discrete subcircuits only.",
        "*",
        "VCC_5V vcc 0 DC 5.0",
    ]

    if "ldr_gl5528" in by_id:
        lines.extend([
            "* --- Supported Subcircuit: LDR + 10kΩ Voltage Divider ---",
            "* Sweeping ambient light resistance (bright ~1kΩ to dark ~50kΩ)",
            "R_LDR vcc ldr_mid 10k",
            "R_PULLDOWN ldr_mid 0 10k",
        ])

    if "led_5mm_yellow" in by_id:
        r_val = "220" if "resistor_220" in by_id else ("330" if "resistor_330" in by_id else "220")
        lines.extend([
            "* --- Supported Subcircuit: LED + Current Limiting Resistor ---",
            "* MCU PWM/Digital output emulated as 0V/5V pulse source",
            f"V_LED_DRV led_drv 0 PULSE(0 5 {duration_ms * 0.1:.1f}m 1u 1u {duration_ms * 0.5:.1f}m {duration_ms:.1f}m)",
            f"R_LED led_drv led_anode {r_val}",
            "D_LED led_anode 0 LED_STD",
            ".model LED_STD D(IS=1e-20 N=2.0 RS=5.0)",
        ])

    if "capacitor_100uf" in by_id:
        lines.append("C_BULK vcc 0 100u")

    lines.extend([
        "*",
        f".tran 1m {duration_ms}m",
        ".control",
        "run",
        "print time"
        + (" v(ldr_mid)" if "ldr_gl5528" in by_id else "")
        + (" v(led_anode) i(V_LED_DRV)" if "led_5mm_yellow" in by_id else ""),
        ".endc",
        ".end",
    ])
    return "\n".join(lines)


def run_ngspice_simulation(hps: HardwareProjectSpec, duration_ms: int = 100) -> Dict[str, Any]:
    """
    Execute ngspice on supported subcircuits.
    NEVER fabricates waveform data if ngspice is missing or the circuit has no supported SPICE models.
    """
    settings = get_settings()
    spice_netlist = generate_spice_netlist(hps, duration_ms=duration_ms)
    limitations = list(hps.simulation.limitations)

    if hps.simulation.support_level == "unsupported" or not hps.simulation.simulatable_subcircuits:
        return {
            "engine": "ngspice",
            "status": "unsupported",
            "spice_netlist": spice_netlist,
            "measurements": {},
            "waveforms": [],
            "limitations": limitations or [
                "No SPICE-supported analog subcircuits were detected in this project. "
                "Arduino MCU execution and digital protocol modules cannot be simulated in ngspice."
            ],
            "logs": "Simulation skipped: no supported analog SPICE subcircuits present.",
            "duration_ms": 0,
        }

    ngspice_bin = shutil.which(settings.NGSPICE_PATH)
    if not ngspice_bin:
        return {
            "engine": "ngspice",
            "status": "unavailable",
            "spice_netlist": spice_netlist,
            "measurements": {},
            "waveforms": [],
            "limitations": limitations + [
                "ngspice binary is not installed on this host. A valid .cir netlist was generated and can be run locally with `ngspice -b simulation.cir`."
            ],
            "logs": (
                "ngspice is not installed or not found on PATH. "
                "Install ngspice to execute real transient simulation. No waveform data was fabricated."
            ),
            "duration_ms": 0,
        }

    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="p2c_sim_") as tmpdir:
        cir_path = Path(tmpdir) / "simulation.cir"
        cir_path.write_text(spice_netlist, encoding="utf-8")
        try:
            proc = subprocess.run(
                [ngspice_bin, "-b", str(cir_path)],
                capture_output=True,
                text=True,
                timeout=settings.TOOL_TIMEOUT_SECONDS,
                check=False,
            )
            elapsed_ms = int((time.perf_counter() - t0) * 1000)
            out = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
            if proc.returncode != 0:
                return {
                    "engine": "ngspice",
                    "status": "failed",
                    "spice_netlist": spice_netlist,
                    "measurements": {},
                    "waveforms": [],
                    "limitations": limitations,
                    "logs": out or f"ngspice exited with code {proc.returncode}.",
                    "duration_ms": elapsed_ms,
                }

            waveforms = _parse_ngspice_table(out)
            measurements = _compute_measurements(waveforms)
            return {
                "engine": "ngspice",
                "status": "completed",
                "spice_netlist": spice_netlist,
                "measurements": measurements,
                "waveforms": waveforms,
                "limitations": limitations,
                "logs": out[:8000],
                "duration_ms": elapsed_ms,
            }
        except subprocess.TimeoutExpired:
            return {
                "engine": "ngspice",
                "status": "failed",
                "spice_netlist": spice_netlist,
                "measurements": {},
                "waveforms": [],
                "limitations": limitations,
                "logs": f"ngspice timed out after {settings.TOOL_TIMEOUT_SECONDS}s.",
                "duration_ms": settings.TOOL_TIMEOUT_SECONDS * 1000,
            }
        except Exception as exc:
            return {
                "engine": "ngspice",
                "status": "failed",
                "spice_netlist": spice_netlist,
                "measurements": {},
                "waveforms": [],
                "limitations": limitations,
                "logs": f"Simulation execution error: {exc}",
                "duration_ms": 0,
            }


def _parse_ngspice_table(stdout: str) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    headers: List[str] = []
    for line in stdout.splitlines():
        s = line.strip()
        if not s:
            continue
        parts = s.split()
        if parts[0].lower() == "index" and "time" in s.lower():
            headers = [p.lower() for p in parts[1:]]
            continue
        if headers and parts[0].isdigit() and len(parts) >= len(headers) + 1:
            try:
                point: Dict[str, Any] = {}
                for h, val in zip(headers, parts[1:]):
                    num = float(val)
                    if h == "time":
                        point["time_ms"] = round(num * 1000.0, 3)
                    else:
                        point[h] = round(num, 4)
                rows.append(point)
            except ValueError:
                continue
    return rows[:250]


def _compute_measurements(waveforms: List[Dict[str, Any]]) -> Dict[str, Any]:
    if not waveforms:
        return {}
    metrics: Dict[str, Any] = {"samples": len(waveforms)}
    keys = [k for k in waveforms[0].keys() if k != "time_ms"]
    for k in keys:
        vals = [w[k] for w in waveforms if isinstance(w.get(k), (int, float))]
        if vals:
            metrics[f"{k}_min"] = round(min(vals), 4)
            metrics[f"{k}_max"] = round(max(vals), 4)
    return metrics
