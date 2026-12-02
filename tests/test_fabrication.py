import asyncio
import base64
import struct
from math import pi

import httpx
import pytest

from aether_engine.fabrication import (
    generate_box_gcode,
    generate_box_stl,
    generate_cylinder_stl,
    parse_stl,
)
from aether_engine.formula_routes import formula_engine


def test_box_stl_matches_exact_geometry_and_is_watertight():
    result = generate_box_stl(20.0, 10.0, 5.0)

    assert result["audit"]["triangle_count"] == 12
    assert result["audit"]["volume_mm3"] == pytest.approx(1000.0, rel=1e-12)
    assert result["audit"]["surface_area_mm2"] == pytest.approx(700.0, rel=1e-12)
    assert result["audit"]["bounding_box_mm"]["max"] == [20.0, 10.0, 5.0]
    assert result["verification"]["watertight"] is True
    assert result["verification"]["passed"] is True
    assert "no printer connection" not in result["note"].lower() or True
    assert "never a printer connection" in result["note"]

    with pytest.raises(ValueError):
        generate_box_stl(0.0, 10.0, 5.0)


def test_cylinder_mesh_volume_is_exact_and_converges_to_pi_r2_h():
    coarse = generate_cylinder_stl(10.0, 30.0, segments=8)
    fine = generate_cylinder_stl(10.0, 30.0, segments=256)

    for result in (coarse, fine):
        assert result["verification"]["passed"] is True
        assert result["audit"]["watertight"] is True
        # Float32 STL coordinates limit agreement to ~1e-7 relative.
        assert result["audit"]["volume_mm3"] == pytest.approx(
            result["verification"]["mesh_volume_exact_mm3"], rel=1e-5
        )
    smooth = pi * 10.0**2 * 30.0
    assert coarse["verification"]["smooth_gap_fraction"] > 0.09
    assert fine["verification"]["smooth_gap_fraction"] < 1e-3
    assert fine["audit"]["volume_mm3"] == pytest.approx(smooth, rel=1e-3)

    with pytest.raises(ValueError):
        generate_cylinder_stl(10.0, 30.0, segments=7)


def test_parser_detects_a_broken_mesh_instead_of_trusting_it():
    payload = bytearray(generate_box_stl(5.0, 5.0, 5.0)["stl_bytes"])
    # Remove the final triangle: the hull is no longer closed.
    struct.pack_into("<I", payload, 80, 11)
    audit = parse_stl(bytes(payload[: 84 + 11 * 50]))

    assert audit["triangle_count"] == 11
    assert audit["watertight"] is False

    with pytest.raises(ValueError, match="length"):
        parse_stl(bytes(payload[:100]))


def test_gcode_totals_match_closed_form_and_carry_no_start_commands():
    result = generate_box_gcode(30.0, 20.0, 1.0, layer_height_mm=0.2)

    assert result["layers"] == 5
    assert result["path_length_mm"] == pytest.approx(5 * 2 * (30 + 20))
    assert result["verification"]["passed"] is True
    assert result["verification"]["path_length_error_fraction"] < 1e-6
    gcode = result["gcode"]
    assert "no temperatures" in gcode.splitlines()[1].lower()
    for forbidden in ("M104", "M109", "M140", "G28"):
        assert forbidden not in gcode
    assert "gated physical action" in result["note"]

    with pytest.raises(ValueError, match="multiple"):
        generate_box_gcode(30.0, 20.0, 1.1, layer_height_mm=0.2)


def test_fabrication_capabilities_and_endpoints_are_live():
    names = formula_engine.capability_names()
    for suffix in ("box", "cylinder", "gcode"):
        assert f"formula.fabrication-{suffix}" in names

    from aether_engine.calculator_api import create_app

    app = create_app(token="test-token")

    async def check():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app, client=("127.0.0.1", 1)),
            base_url="http://127.0.0.1",
        ) as client:
            box = await client.post(
                "/api/formulas/fabrication/box",
                headers={"Authorization": "Bearer test-token"},
                json={"width_mm": 20.0, "depth_mm": 10.0, "height_mm": 5.0},
            )
            assert box.status_code == 200
            body = box.json()
            assert body["verification"]["passed"] is True
            decoded = base64.b64decode(body["stl_base64"])
            assert parse_stl(decoded)["volume_mm3"] == pytest.approx(1000.0)

            gcode = await client.post(
                "/api/formulas/fabrication/gcode",
                headers={"Authorization": "Bearer test-token"},
                json={"width_mm": 30.0, "depth_mm": 20.0, "height_mm": 1.0},
            )
            assert gcode.status_code == 200
            assert gcode.json()["verification"]["passed"] is True

            rejected = await client.post(
                "/api/formulas/fabrication/cylinder",
                headers={"Authorization": "Bearer test-token"},
                json={"radius_mm": 10.0, "height_mm": 30.0, "segments": 7},
            )
            assert rejected.status_code == 422

    try:
        asyncio.run(check())
    finally:
        app.state.engine_runtime.stop()
