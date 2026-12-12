"""All-In-One (AIO) single-port runner for AP Community 360 Facility Map.

Loads backend/.env separately, builds frontend/dist if requested or missing,
and starts FastAPI (Uvicorn) serving both /<path>/api/v1/* and static dist/.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"
FRONTEND_DIR = ROOT_DIR / "frontend"
BACKEND_ENV = BACKEND_DIR / ".env"
FRONTEND_ENV = FRONTEND_DIR / ".env"


def load_env_file(path: Path) -> dict[str, str]:
    """Parse KEY=VALUE pairs from an env file without external dependencies."""
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key:
            values[key] = val
    return values


def resolve_backend_python() -> str:
    """Prefer backend/.venv Python if present, otherwise current interpreter."""
    win_py = BACKEND_DIR / ".venv" / "Scripts" / "python.exe"
    if win_py.is_file():
        return str(win_py)
    unix_py = BACKEND_DIR / ".venv" / "bin" / "python"
    if unix_py.is_file():
        return str(unix_py)
    return sys.executable


def build_frontend(base_path: str) -> None:
    """Build React Vite static bundle into frontend/dist with VITE_BASE_PATH."""
    npm_cmd = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm_cmd:
        raise RuntimeError("npm was not found in PATH; cannot build frontend.")

    env = os.environ.copy()
    env["VITE_BASE_PATH"] = base_path

    if not (FRONTEND_DIR / "node_modules").is_dir():
        print("[AIO] Installing frontend dependencies...")
        subprocess.run([npm_cmd, "install"], cwd=str(FRONTEND_DIR), env=env, check=True)

    print(f"[AIO] Building frontend static dist (VITE_BASE_PATH='{base_path or '/'}')...")
    subprocess.run([npm_cmd, "run", "build"], cwd=str(FRONTEND_DIR), env=env, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Facility Map AIO (single port)")
    parser.add_argument("--build", action="store_true", help="Force rebuild of frontend/dist")
    parser.add_argument("-p", "--port", type=int, default=None, help="Port to bind the server (overrides APP_PORT)")
    parser.add_argument("-H", "--host", type=str, default=None, help="Host to bind (overrides APP_HOST)")
    parser.add_argument("--base-path", type=str, default=None, help="Subpath prefix (overrides APP_BASE_PATH/VITE_BASE_PATH)")
    args = parser.parse_args()

    # Load backend/.env into environment (existing shell env vars take precedence)
    backend_vars = load_env_file(BACKEND_ENV)
    for k, v in backend_vars.items():
        os.environ.setdefault(k, v)

    frontend_vars = load_env_file(FRONTEND_ENV)
    base_path = (
        args.base_path
        if args.base_path is not None
        else (
            os.environ.get("VITE_BASE_PATH")
            or frontend_vars.get("VITE_BASE_PATH")
            or os.environ.get("APP_BASE_PATH", "")
        )
    )
    if base_path:
        os.environ["APP_BASE_PATH"] = base_path

    dist_index = FRONTEND_DIR / "dist" / "index.html"
    if args.build or not dist_index.is_file():
        build_frontend(base_path)

    host = args.host or os.environ.get("APP_HOST", "0.0.0.0")
    port = str(args.port) if args.port is not None else os.environ.get("APP_PORT", "8000")
    workers = os.environ.get("APP_WORKERS", "1")
    py_exe = resolve_backend_python()

    norm_prefix = f"/{base_path.strip('/')}" if base_path.strip("/") else ""
    print(f"[AIO] Starting single-port server at http://{host}:{port}{norm_prefix}/")
    print(f"[AIO] API base: http://{host}:{port}{norm_prefix}/api/v1")

    cmd = [
        py_exe,
        "-m",
        "uvicorn",
        "app.main:app",
        "--host",
        host,
        "--port",
        port,
        "--workers",
        workers,
    ]
    subprocess.run(cmd, cwd=str(BACKEND_DIR), env=os.environ.copy(), check=True)


if __name__ == "__main__":
    main()
