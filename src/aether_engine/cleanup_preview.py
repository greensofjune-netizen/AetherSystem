"""Bounded, non-destructive local cleanup preview."""

from __future__ import annotations

import os
import platform
from datetime import datetime, timezone

MAX_ENTRIES = 500


def temporary_files_preview() -> dict[str, object]:
    result: dict[str, object] = {
        "capturedAt": datetime.now(timezone.utc).isoformat(),
        "status": "unavailable",
        "scope": "windows_user_temp_top_level_regular_files",
        "fileCount": 0,
        "totalBytes": 0,
        "entriesSkipped": 0,
        "truncated": False,
        "actionsExecuted": False,
        "limitations": [
            "Preview only; no files are deleted or modified.",
            "Temporary files can be in use; size is not a safe deletion estimate.",
            "Only top-level regular files are counted; directories and links are excluded.",
        ],
    }
    if platform.system() != "Windows":
        result["status"] = "unsupported_platform"
        return result
    temp_dir = os.environ.get("TEMP")
    if not temp_dir:
        return result
    file_count = total_bytes = skipped = 0
    truncated = False
    try:
        with os.scandir(temp_dir) as entries:
            for index, entry in enumerate(entries):
                if index >= MAX_ENTRIES:
                    truncated = True
                    break
                try:
                    if entry.is_file(follow_symlinks=False):
                        file_count += 1
                        total_bytes += entry.stat(follow_symlinks=False).st_size
                except OSError:
                    skipped += 1
    except OSError:
        return result
    result.update({
        "status": "partial" if skipped or truncated else "available",
        "fileCount": file_count,
        "totalBytes": total_bytes,
        "entriesSkipped": skipped,
        "truncated": truncated,
    })
    return result