"""One-command development launcher for AgroVision AI (FastAPI backend + Vite frontend)."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = ROOT_DIR / "frontend"


def main() -> None:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT_DIR)

    backend_cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "backend.app.main:app",
        "--host",
        "127.0.0.1",
        "--port",
        "8000",
    ]
    frontend_cmd = ["cmd.exe", "/c", "npm.cmd", "run", "dev"]

    print("Starting AgroVision AI FastAPI backend on http://127.0.0.1:8000 ...")
    backend_proc = subprocess.Popen(backend_cmd, cwd=str(ROOT_DIR), env=env)

    print("Starting AgroVision AI React frontend on http://localhost:5173 ...")
    frontend_proc = subprocess.Popen(frontend_cmd, cwd=str(FRONTEND_DIR), env=env)

    time.sleep(3)
    try:
        webbrowser.open("http://localhost:5173")
    except Exception:
        pass

    def shutdown(_signum=None, _frame=None):
        print("\nShutting down AgroVision AI servers...")
        for proc in (frontend_proc, backend_proc):
            if proc.poll() is None:
                proc.terminate()
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    try:
        while True:
            if backend_proc.poll() is not None:
                print(f"Backend exited with code {backend_proc.returncode}")
                break
            if frontend_proc.poll() is not None:
                print(f"Frontend exited with code {frontend_proc.returncode}")
                break
            time.sleep(1)
    finally:
        for proc in (frontend_proc, backend_proc):
            if proc.poll() is None:
                proc.terminate()


if __name__ == "__main__":
    main()
