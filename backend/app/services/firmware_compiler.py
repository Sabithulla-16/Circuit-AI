from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import Any, Dict, Optional

from app.core.config import get_settings

# Serialize Arduino compiles to avoid memory spikes (OOM) on 512 MB hosting tiers.
_COMPILE_LOCK = threading.Lock()

# Safe allowlist of official Arduino libraries that can be auto-installed if missing during compile.
MISSING_HEADER_TO_LIB = {
    "LiquidCrystal_I2C.h": "LiquidCrystal I2C",
    "LiquidCrystal.h": "LiquidCrystal",
    "DHT.h": "DHT sensor library",
    "Adafruit_SSD1306.h": "Adafruit SSD1306",
    "Adafruit_GFX.h": "Adafruit GFX Library",
    "Adafruit_BMP280.h": "Adafruit BMP280 Library",
    "Adafruit_MPU6050.h": "Adafruit MPU6050",
    "Adafruit_Sensor.h": "Adafruit Unified Sensor",
    "OneWire.h": "OneWire",
    "DallasTemperature.h": "DallasTemperature",
    "Servo.h": "Servo",
}


def _run_compile(cli: str, fqbn: str, sketch_dir: Path, build_dir: Path, timeout_s: int) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [cli, "compile", "--jobs", "1", "--fqbn", fqbn, "--output-dir", str(build_dir), str(sketch_dir)],
        capture_output=True,
        text=True,
        timeout=timeout_s,
        check=False,
    )


def _try_install_missing_lib(cli: str, compiler_output: str) -> Optional[str]:
    match = re.search(r"fatal error:\s*([A-Za-z0-9_.\-]+\.h):\s*No such file or directory", compiler_output)
    if not match:
        return None
    header = match.group(1)
    lib_name = MISSING_HEADER_TO_LIB.get(header)
    if not lib_name:
        return None
    try:
        proc = subprocess.run(
            [cli, "lib", "install", lib_name],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        if proc.returncode == 0:
            return lib_name
    except Exception:
        return None
    return None


def compile_arduino_firmware(source_code: str, fqbn: str = "arduino:avr:uno") -> Dict[str, Any]:
    """
    Compile Arduino firmware using the real `arduino-cli` binary inside an isolated temp directory.
    - Uses at least a 90s timeout so cold first-run compiles (Wire + GFX + SSD1306 + DHT) don't fail prematurely.
    - Automatically installs allowlisted missing libraries and retries once if a header is missing.
    - NEVER fabricates a pass result if `arduino-cli` is not installed.
    """
    settings = get_settings()
    cli = None
    for cand in (settings.ARDUINO_CLI_PATH, "arduino-cli", "/usr/local/bin/arduino-cli"):
        if cand:
            found = shutil.which(cand)
            if found:
                cli = found
                break
    if not cli:
        return {
            "compile_status": "unavailable",
            "board_fqbn": fqbn,
            "compiler_output": (
                "arduino-cli is not installed or not found on PATH on this host. "
                "Install Arduino CLI and the required board core (e.g. `arduino-cli core install arduino:avr`) "
                "to enable real firmware compilation. No compilation pass was fabricated."
            ),
            "binary_bytes": None,
        }

    compile_timeout = max(settings.TOOL_TIMEOUT_SECONDS, 90)

    with tempfile.TemporaryDirectory(prefix="p2c_fw_") as tmpdir:
        sketch_dir = Path(tmpdir) / "sketch"
        build_dir = Path(tmpdir) / "build"
        sketch_dir.mkdir(parents=True, exist_ok=True)
        build_dir.mkdir(parents=True, exist_ok=True)
        ino_path = sketch_dir / "sketch.ino"
        ino_path.write_text(source_code, encoding="utf-8")

        notes: list[str] = []
        try:
            with _COMPILE_LOCK:
                proc = _run_compile(cli, fqbn, sketch_dir, build_dir, compile_timeout)
                output = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()

                # Retry once if a cold-start transient error or allowlisted missing library occurred
                if proc.returncode != 0:
                    installed_lib = _try_install_missing_lib(cli, output)
                    if installed_lib:
                        notes.append(f"[auto-fix] Installed missing library '{installed_lib}' and retried compilation.")
                        proc = _run_compile(cli, fqbn, sketch_dir, build_dir, compile_timeout)
                        output = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
                    elif "timeout" in output.lower() or "lock" in output.lower():
                        notes.append("[auto-retry] Retrying compilation after transient build error.")
                        proc = _run_compile(cli, fqbn, sketch_dir, build_dir, compile_timeout)
                        output = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()

            prefix = ("\n".join(notes) + "\n\n") if notes else ""
            if proc.returncode == 0:
                hex_files = list(build_dir.glob("*.hex"))
                bin_bytes = hex_files[0].read_bytes() if hex_files else None
                return {
                    "compile_status": "passed",
                    "board_fqbn": fqbn,
                    "compiler_output": prefix + (output or "Compilation succeeded."),
                    "binary_bytes": bin_bytes,
                }
            return {
                "compile_status": "failed",
                "board_fqbn": fqbn,
                "compiler_output": prefix + (output or f"Compilation failed with exit code {proc.returncode}."),
                "binary_bytes": None,
            }
        except subprocess.TimeoutExpired:
            return {
                "compile_status": "failed",
                "board_fqbn": fqbn,
                "compiler_output": f"arduino-cli timed out after {compile_timeout} seconds.",
                "binary_bytes": None,
            }
        except Exception as exc:
            return {
                "compile_status": "failed",
                "board_fqbn": fqbn,
                "compiler_output": f"Compiler execution error: {exc}",
                "binary_bytes": None,
            }
