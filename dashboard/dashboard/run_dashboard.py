"""Run the local API and Streamlit together; stop both with Ctrl+C."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.request import urlopen


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8501, help="Dashboard port")
    parser.add_argument("--api-port", type=int, default=8000, help="Local API port")
    args = parser.parse_args()
    if not (1 <= args.port <= 65535 and 1 <= args.api_port <= 65535) or args.port == args.api_port:
        parser.error("Choose two different ports between 1 and 65535")
    directory = Path(__file__).resolve().parent
    api = subprocess.Popen([sys.executable, str(directory / "api.py"), "--port", str(args.api_port)])
    ui = None
    origin = f"http://127.0.0.1:{args.api_port}"
    try:
        for _ in range(100):
            if api.poll() is not None:
                raise RuntimeError("API could not start. Check its output or choose --api-port.")
            try:
                with urlopen(origin + "/api/v1/meta", timeout=1) as response:
                    if response.status == 200:
                        break
            except OSError:
                time.sleep(0.1)
        else:
            raise RuntimeError("Local API did not become ready")
        environment = dict(os.environ, DASHBOARD_API_URL=origin)
        print(f"Dashboard: http://127.0.0.1:{args.port} | API: {origin}/api/v1/meta", flush=True)
        ui = subprocess.Popen([
            sys.executable, "-m", "streamlit", "run", str(directory / "app.py"),
            "--server.address", "127.0.0.1", "--server.port", str(args.port),
            "--server.headless", "true", "--browser.gatherUsageStats", "false",
        ], env=environment, cwd=str(directory.parent))
        while ui.poll() is None:
            if api.poll() is not None:
                raise RuntimeError("API stopped; stopping dashboard too")
            time.sleep(0.25)
        return ui.returncode
    except KeyboardInterrupt:
        return 0
    finally:
        for process in (ui, api):
            if process is not None and process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


if __name__ == "__main__":
    raise SystemExit(main())
