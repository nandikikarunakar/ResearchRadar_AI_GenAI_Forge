"""Start the packaged local dashboard. Requires Python 3.11+ and the built frontend."""

import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import venv
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
ENV = ROOT / ".venv"
PYTHON = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
URL = "http://127.0.0.1:8000"


def show_when_ready():
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for _ in range(60):
        time.sleep(0.5)
        try:
            with opener.open(URL + "/api/health", timeout=1) as response:
                if json.load(response).get("version") == "2.2":
                    webbrowser.open(URL + "?v=2.2")
                    return
        except (OSError, ValueError):
            continue


def fingerprint():
    root = ROOT / "frontend"
    paths = [
        root / f
        for f in ["index.html", "vite.config.js", "package.json", "package-lock.json"]
    ]
    paths += sorted(
        (p for p in (root / "src").rglob("*") if p.is_file()),
        key=lambda p: p.relative_to(root).as_posix(),
    )
    checksum = hashlib.sha256()
    for path in paths:
        checksum.update(
            path.relative_to(root).as_posix().encode() + b"\0" + path.read_bytes()
        )
    return checksum.hexdigest()


def start():
    if sys.version_info < (3, 11):  # noqa: UP036 - guard older launchers
        raise SystemExit(
            "Please install Python 3.11 or newer. Python 3.12 is recommended."
        )
    with socket.socket() as sock:
        if sock.connect_ex(("127.0.0.1", 8000)) == 0:
            raise SystemExit(
                "Port 8000 is in use. Stop the previous server before starting the updated app."
            )
    marker = ROOT / "frontend/dist/source.sha256"
    if (
        not (ROOT / "frontend/dist/index.html").exists()
        or not marker.exists()
        or marker.read_text().strip() != fingerprint()
    ):
        npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
        if not npm:
            raise SystemExit(
                "This source checkout needs Node.js 24 to build the frontend. See README.md."
            )
        subprocess.run([npm, "ci"], cwd=ROOT / "frontend", check=True)
        subprocess.run([npm, "run", "build"], cwd=ROOT / "frontend", check=True)
        marker.write_text(fingerprint())
    if not PYTHON.exists():
        print("Creating an isolated Python environment...", flush=True)
        venv.create(ENV, with_pip=True)
    requirements = BACKEND / "requirements.txt"
    digest = hashlib.sha256(requirements.read_bytes()).hexdigest()
    marker = ENV / ".installed"
    if not marker.exists() or marker.read_text() != digest:
        subprocess.run(
            [str(PYTHON), "-m", "pip", "install", "-r", str(requirements)], check=True
        )
        marker.write_text(digest)
    if not (BACKEND / ".env").exists():
        (BACKEND / ".env").write_bytes((BACKEND / ".env.example").read_bytes())
    print("ResearchRadar AI 2.2 is starting at", URL, flush=True)
    print(
        "Keep this window open while using the app. Press Ctrl+C to stop.", flush=True
    )
    if "--no-browser" not in sys.argv:
        threading.Thread(target=show_when_ready, daemon=True).start()
    subprocess.run(
        [
            str(PYTHON),
            "-m",
            "uvicorn",
            "main:app",
            "--no-access-log",
            "--host",
            "127.0.0.1",
            "--port",
            "8000",
        ],
        cwd=BACKEND,
        check=True,
    )


if __name__ == "__main__":
    try:
        start()
    except KeyboardInterrupt:
        pass
    except subprocess.CalledProcessError as exc:
        raise SystemExit(exc.returncode)
