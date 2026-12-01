"""Launch the Darma desktop companion."""

from __future__ import annotations

from pathlib import Path

from .galileo_desktop import main as desktop_main


def main(*, project_directory: Path | None = None) -> int:
    return desktop_main(project_directory=project_directory, darma=True)


if __name__ == "__main__":
    raise SystemExit(main())
