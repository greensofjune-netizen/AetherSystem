from __future__ import annotations

import asyncio
import subprocess
import sys
from pathlib import Path

import httpx

from aether_api.api.live import app as live_app
from aether_engine.server import app, my_custom_logic
from app import app as workspace_app


def test_workspace_entry_point_selects_live_api() -> None:
    assert workspace_app is live_app


def test_workspace_api_imports_without_repository_root_on_pythonpath() -> None:
    source_root = Path(__file__).resolve().parents[1] / "src"
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-c",
            "import sys; sys.path.insert(0, sys.argv[1]); import aether_api.api.live",
            str(source_root),
        ],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr


def _get_process(**params: str) -> httpx.Response:
    async def send_request() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            return await client.get("/process", params=params)

    return asyncio.run(send_request())


def test_custom_logic_trims_input() -> None:
    assert my_custom_logic("  hello  ") == {"result": "Processed: hello"}


def test_process_endpoint_returns_processed_input() -> None:
    response = _get_process(input_data="hello world")

    assert response.status_code == 200
    assert response.json() == {"result": "Processed: hello world"}


def test_process_endpoint_rejects_blank_input() -> None:
    response = _get_process(input_data="   ")

    assert response.status_code == 422
    assert response.json()["detail"] == "Input cannot be blank."


def test_process_endpoint_requires_input() -> None:
    response = _get_process()

    assert response.status_code == 422
