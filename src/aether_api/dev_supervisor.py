"""Keep the local development API available while this supervisor runs."""

from __future__ import annotations

import socket
import subprocess
import sys
import time


def api_port_available() -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        try:
            listener.bind(("127.0.0.1", 8000))
        except OSError:
            return False
        return True


def main() -> None:
    child: subprocess.Popen | None = None
    try:
        while True:
            if child is not None and child.poll() is not None:
                print(f"API exited with status {child.returncode}; checking for restart.", flush=True)
                child = None
            if child is None and api_port_available():
                print("Starting local Aether API on 127.0.0.1:8000.", flush=True)
                child = subprocess.Popen([
                    sys.executable, "-m", "uvicorn", "aether_api.api.live:app",
                    "--host", "127.0.0.1", "--port", "8000",
                ])
            time.sleep(5)
    except KeyboardInterrupt:
        pass
    finally:
        if child is not None and child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


if __name__ == "__main__":
    main()