"""Run the private FastAPI process and public Streamlit frontend in one Render service."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time

import requests


def main() -> int:
    api = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "risk_api.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8000",
        ]
    )
    children = [api]

    def terminate_children(_signum: int, _frame: object) -> None:
        for child in children:
            if child.poll() is None:
                child.terminate()

    signal.signal(signal.SIGTERM, terminate_children)
    signal.signal(signal.SIGINT, terminate_children)

    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        if api.poll() is not None:
            raise RuntimeError(f"FastAPI exited during startup with code {api.returncode}.")
        try:
            response = requests.get("http://127.0.0.1:8000/health", timeout=2)
            if response.ok and response.json().get("model_loaded") is True:
                break
        except requests.RequestException:
            pass
        time.sleep(1)
    else:
        raise RuntimeError("FastAPI did not load the model within 90 seconds.")

    port = os.environ.get("PORT", "10000")
    streamlit = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "app/streamlit_app.py",
            "--server.address=0.0.0.0",
            f"--server.port={port}",
            "--server.headless=true",
        ]
    )
    children.append(streamlit)

    try:
        while True:
            if api.poll() is not None:
                return api.returncode or 1
            if streamlit.poll() is not None:
                return streamlit.returncode or 1
            time.sleep(0.5)
    finally:
        terminate_children(signal.SIGTERM, None)
        for child in children:
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


if __name__ == "__main__":
    raise SystemExit(main())
