from __future__ import annotations

from typing import Literal

ErrorCode = Literal[
    "VALIDATION_ERROR",
    "BAD_REQUEST",
    "NOT_FOUND",
    "CONFLICT",
    "UNAUTHORIZED",
    "FORBIDDEN",
    "INTERNAL_ERROR",
    "RATE_LIMITED",
    "SERVICE_UNAVAILABLE",
]


def error(code: ErrorCode, message: str, details: object | None = None) -> dict[str, object]:
    payload: dict[str, object] = {
        "error": {"code": code, "message": message, "details": details}
    }
    return payload


class AppError(Exception):
    def __init__(
        self,
        status_code: int,
        code: ErrorCode,
        message: str,
        details: object | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details
