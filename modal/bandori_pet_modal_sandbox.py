"""Modal sandbox smoke runner for BANDORI-PET-REV.

This does not vendor the Live2D model pack. It verifies the repo can be
provisioned in a Linux/Modal headless environment, compiles Python sources,
imports non-GUI support modules, and records the expected model-pack gate.

Run from repo root:
    modal run modal/bandori_pet_modal_sandbox.py
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import modal

APP_NAME = "bandori-pet-rev-sandbox"
REPO_ROOT = Path("/workspace/BANDORI-PET-REV")

image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install(
        "git",
        "ffmpeg",
        "xvfb",
        "luajit",
        "libgl1",
        "libegl1",
        "libopengl0",
        "libxkbcommon-x11-0",
        "libxcb-cursor0",
        "libxcb-icccm4",
        "libxcb-image0",
        "libxcb-keysyms1",
        "libxcb-render-util0",
        "libxcb-xinerama0",
        "libasound2",
        "portaudio19-dev",
        "build-essential",
    )
    .pip_install(
        "PySide6>=6.5.0",
        "PyOpenGL>=3.1.0",
        "Pillow>=9.0.0",
        "darkdetect>=0.8.0",
        "PySide6-Fluent-Widgets>=1.11.0",
        "PySideSix-Frameless-Window>=0.8.0",
        "zstandard>=0.22.0",
        "lupa>=2.2",
        "numpy>=1.23.0",
        "requests>=2.31.0",
        "sounddevice>=0.4.6",
        "soundfile>=0.12.1",
        "pyautogui>=0.9.54",
        "pyperclip>=1.8.2",
    )
    .add_local_dir("/opt/data/workspace/github-forks/BANDORI-PET-REV", remote_path=str(REPO_ROOT), copy=True)
)

app = modal.App(APP_NAME, image=image)


def run(cmd: list[str], *, cwd: Path = REPO_ROOT, timeout: int = 120) -> dict:
    proc = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True, timeout=timeout)
    return {
        "cmd": cmd,
        "returncode": proc.returncode,
        "stdout_tail": proc.stdout[-4000:],
        "stderr_tail": proc.stderr[-4000:],
    }


@app.function(timeout=600, cpu=4, memory=8192)
def smoke() -> dict:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ.setdefault("PYTHONUNBUFFERED", "1")

    checks: list[dict] = []
    checks.append(run(["python", "-m", "compileall", "-q", "."], timeout=240))

    import_code = """
import os
os.environ['QT_QPA_PLATFORM']='offscreen'
import config_manager, model_manager, i18n_manager, relationship_memory, ai_event_bus, ai_status_server
print('imports-ok')
print('models_dir_exists=', model_manager.models_dir_exists())
""".strip()
    checks.append(run(["python", "-c", import_code], timeout=120))

    qapp_code = """
import os
os.environ['QT_QPA_PLATFORM']='offscreen'
from PySide6.QtWidgets import QApplication
app=QApplication([])
print('qapplication-offscreen-ok')
""".strip()
    checks.append(run(["python", "-c", qapp_code], timeout=120))

    status = "pass" if all(c["returncode"] == 0 for c in checks) else "fail"
    return {
        "ok": status == "pass",
        "status": status,
        "app": APP_NAME,
        "repo_root": str(REPO_ROOT),
        "note": "Full Live2D runtime requires the external GPL-compatible/non-commercial model pack mounted at repo models/; this smoke intentionally verifies the headless code/dependency layer only.",
        "checks": checks,
    }


@app.local_entrypoint()
def main():
    result = smoke.remote()
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if not result.get("ok"):
        raise SystemExit(1)
