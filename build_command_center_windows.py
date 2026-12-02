"""Build a portable Windows Aether Command Center release candidate."""

from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

APP_NAME = "Aether Command Center"


def smoke_test(executable: Path) -> None:
    """Launch the built app in browser-preview mode and probe its loopback API."""
    with tempfile.TemporaryDirectory(prefix="command-center-smoke-") as temporary:
        process = subprocess.Popen(
            [str(executable), "--browser", "--data-directory", str(Path(temporary) / "data")],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        try:
            url = None
            deadline = time.monotonic() + 120
            assert process.stdout is not None
            while time.monotonic() < deadline:
                line = process.stdout.readline()
                if not line and process.poll() is not None:
                    raise RuntimeError("Smoke app exited before announcing its URL.")
                if "browser preview:" in line:
                    url = line.split("browser preview:", 1)[1].strip()
                    break
            if url is None:
                raise RuntimeError("Smoke app did not announce a preview URL in time.")
            with urllib.request.urlopen(url, timeout=15) as response:
                if response.status != 200 or b"Command Deck" not in response.read():
                    raise RuntimeError("Smoke page did not include the Command Deck.")
            print(f"Smoke check passed: {url.split('?')[0]}")
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()


def main() -> int:
    parser = argparse.ArgumentParser(description=f"Build {APP_NAME} for Windows.")
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path(__file__).resolve().parent / "dist",
    )
    args = parser.parse_args()
    if sys.platform != "win32":
        print("This app must be built on Windows.", file=sys.stderr)
        return 1
    application = args.output_dir.resolve() / APP_NAME
    if application.exists():
        print(f"Refusing to overwrite existing build: {application}", file=sys.stderr)
        return 1
    root = Path(__file__).resolve().parent
    try:
        with tempfile.TemporaryDirectory(prefix="command-center-build-") as temporary:
            work = Path(temporary)
            launcher = work / "command_center_entry.py"
            launcher.write_text(
                "from aether_engine.aristotle_desktop import main\n"
                "if __name__ == '__main__':\n"
                "    raise SystemExit(main())\n",
                encoding="utf-8",
            )
            command = [
                sys.executable, "-m", "PyInstaller", "--onedir", "--clean",
                "--noconfirm", f"--name={APP_NAME}",
                f"--paths={root / 'src'}", f"--paths={root}",
                f"--distpath={work / 'dist'}", f"--workpath={work / 'work'}",
                f"--specpath={work}",
                "--collect-all=webview",
                "--hidden-import=webview.platforms.edgechromium",
                "--exclude-module=torch", "--exclude-module=matplotlib",
                "--exclude-module=IPython", "--exclude-module=pytest",
                "--exclude-module=tkinter",
                f"--add-data={root / 'src' / 'aether_engine' / 'galileo_assets'};aether_engine/galileo_assets",
                f"--add-data={root / 'frontend'};aether_engine/galileo_observatory",
                f"--add-data={root / 'src' / 'aether_engine' / 'world_languages_full.json'};aether_engine",
                f"--add-data={root / 'AETHER_LEARNING_HYPOTHESIS.json'};.",
                f"--add-data={root / 'AETHER_DELIBERATION_HYPOTHESIS.json'};.",
                f"--add-data={root / 'LICENSE'};.",
                f"--add-data={root / 'THIRD_PARTY_NOTICES.md'};.",
                str(launcher),
            ]
            subprocess.run(command, cwd=root, check=True)
            built = work / "dist" / APP_NAME
            executable = built / f"{APP_NAME}.exe"
            if not executable.is_file():
                raise OSError("Build did not produce the expected executable.")
            smoke_test(executable)
            args.output_dir.mkdir(parents=True, exist_ok=True)
            import shutil

            shutil.copytree(built, application)
            smoke_test(application / f"{APP_NAME}.exe")
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"Command Center build failed: {error}", file=sys.stderr)
        return 1
    print(f"Local release candidate: {application / (APP_NAME + '.exe')}")
    print("Unsigned local build; loopback-only with a per-session token.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
