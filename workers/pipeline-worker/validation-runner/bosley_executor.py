from __future__ import annotations

import json
import sys
from typing import BinaryIO

from aether_api.validation_sandbox import (
    ValidationSandboxError,
    prepare_validation_request,
    run_workspace_checks,
)

MAX_REQUEST_BYTES = 2 * 1024 * 1024


def execute_request(stream: BinaryIO) -> dict[str, object]:
    raw = stream.read(MAX_REQUEST_BYTES + 1)
    if len(raw) > MAX_REQUEST_BYTES:
        return {"success": False, "summary": "Validation request exceeds the size limit."}
    try:
        request = json.loads(raw)
        if not isinstance(request, dict) or set(request) != {"files", "runtime", "checks"}:
            raise ValidationSandboxError("Invalid validation request.")
        files, runtime, checks = prepare_validation_request(
            request["files"], request["runtime"], request["checks"]
        )
    except (UnicodeDecodeError, json.JSONDecodeError, ValidationSandboxError):
        return {"success": False, "summary": "Invalid validation request."}
    success, summary = run_workspace_checks(files, runtime, checks)
    return {"success": success, "summary": summary[:1000]}


def main() -> int:
    result = execute_request(sys.stdin.buffer)
    sys.stdout.write(json.dumps(result, ensure_ascii=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())