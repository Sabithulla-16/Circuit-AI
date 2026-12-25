from __future__ import annotations

import os
import platform
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import Any, Dict

from app.core.config import get_settings

# Serialize Arduino compiles to avoid memory spikes (OOM) on 512 MB hosting tiers.
_COMPILE_LOCK = threading.Lock()


def _sandbox_env(tmp_dir: Path) -> Dict[str, str]:
    """
    Build a minimal allowlisted environment for arduino-cli with ZERO server secrets
    (no SUPABASE_*, GROQ_API_KEY, NVIDIA_API_KEY, SECRET_KEY, or API_KEY_ENCRYPTION_KEY).
    """
    env: Dict[str, str] = {
        "PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
        "TMPDIR": str(tmp_dir),
        "TEMP": str(tmp_dir),
        "TMP": str(tmp_dir),
    }
    # Preserve Arduino data/user directories so pre-installed cores & libraries remain readable
    # while isolating sketch compilation inside tmp_dir.
    if os.environ.get("HOME"):
        env["HOME"] = os.environ["HOME"]
    if os.environ.get("USERPROFILE"):
        env["USERPROFILE"] = os.environ["USERPROFILE"]
    if os.environ.get("LOCALAPPDATA"):
        env["LOCALAPPDATA"] = os.environ["LOCALAPPDATA"]
    if os.environ.get("APPDATA"):
        env["APPDATA"] = os.environ["APPDATA"]
    for k in ("ARDUINO_DIRECTORIES_DATA", "ARDUINO_DIRECTORIES_USER", "ARDUINO_DIRECTORIES_DOWNLOADS"):
        if os.environ.get(k):
            env[k] = os.environ[k]
    return env


def _limit_resources() -> None:
    """Apply conservative POSIX resource limits to prevent runaway compiler processes (Linux/macOS)."""
    try:
        import resource

        # Max 120s CPU time, max 256 MB per created output file
        resource.setrlimit(resource.RLIMIT_CPU, (120, 120))
        resource.setrlimit(resource.RLIMIT_FSIZE, (256 * 1024 * 1024, 256 * 1024 * 1024))
    except Exception:
        pass


def _run_compile(cli: str, fqbn: str, sketch_dir: Path, build_dir: Path, tmp_dir: Path, timeout_s: int) -> subprocess.CompletedProcess[str]:
    cmd = [cli, "compile", "--jobs", "1", "--fqbn", fqbn, "--output-dir", str(build_dir), str(sketch_dir)]
    kwargs: Dict[str, Any] = {
        "cwd": str(sketch_dir),
        "env": _sandbox_env(tmp_dir),
        "capture_output": True,
        "text": True,
        "timeout": timeout_s,
        "check": False,
    }
    if platform.system() != "Windows":
        kwargs["preexec_fn"] = _limit_resources
    return subprocess.run(cmd, **kwargs)


def compile_arduino_firmware(source_code: str, fqbn: str = "arduino:avr:uno") -> Dict[str, Any]:
    """
    Compile Arduino firmware using the real `arduino-cli` binary inside an isolated temp directory.
    - Runs with a scrubbed environment (zero secrets).
    - Applies CPU/file-size resource limits on POSIX hosts.
    - Does NOT perform runtime network library installs during compile.
    - Temp directory is always deleted immediately after compilation.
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
        tmp_path = Path(tmpdir)
        sketch_dir = tmp_path / "sketch"
        build_dir = tmp_path / "build"
        sketch_dir.mkdir(parents=True, exist_ok=True)
        build_dir.mkdir(parents=True, exist_ok=True)
        ino_path = sketch_dir / "sketch.ino"
        ino_path.write_text(source_code, encoding="utf-8")

        try:
            with _COMPILE_LOCK:
                proc = _run_compile(cli, fqbn, sketch_dir, build_dir, tmp_path, compile_timeout)
                output = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()

            if proc.returncode == 0:
                hex_files = list(build_dir.glob("*.hex"))
                bin_bytes = hex_files[0].read_bytes() if hex_files else None
                return {
                    "compile_status": "passed",
                    "board_fqbn": fqbn,
                    "compiler_output": output or "Compilation succeeded.",
                    "binary_bytes": bin_bytes,
                }
            return {
                "compile_status": "failed",
                "board_fqbn": fqbn,
                "compiler_output": output or f"Compilation failed with exit code {proc.returncode}.",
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
