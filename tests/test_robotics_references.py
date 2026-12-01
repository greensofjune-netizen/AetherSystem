import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ROBOTICS = ROOT / "robotics"


def load_ros_reference():
    path = ROBOTICS / "ros2" / "engine_trajectory_bridge.py"
    spec = importlib.util.spec_from_file_location("engine_trajectory_bridge", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def executable_lines(path: Path) -> str:
    lines = []
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.lstrip()
        if stripped.startswith(("!", ";", "//")):
            continue
        if "!" in stripped and path.suffix in {".mod", ".src"}:
            stripped = stripped.split("!", 1)[0]
        if ";" in stripped and path.suffix == ".src":
            stripped = stripped.split(";", 1)[0]
        lines.append(stripped)
    return "\n".join(lines).casefold()


def test_ros_reference_preview_is_bounded_and_non_publishing():
    module = load_ros_reference()

    preview = module.trajectory_preview(
        [0.0, -0.785, 1.57, 0.0, 0.785, 0.0], duration_sec=2
    )

    assert preview["scope"] == "REFERENCE_ONLY_NO_ROS2_PUBLISH"
    assert preview["published"] is False
    assert preview["joint_names"] == [f"joint_{index}" for index in range(1, 7)]
    assert preview["points"][0]["time_from_start"] == {"sec": 2, "nanosec": 0}
    with pytest.raises(ValueError, match="six finite"):
        module.trajectory_preview([0.0] * 5)
    with pytest.raises(ValueError, match="finite"):
        module.trajectory_preview([0.0, 0.0, float("nan"), 0.0, 0.0, 0.0])
    with pytest.raises(RuntimeError, match="publishing is disabled"):
        module.publish_after_external_approval()


def test_robotics_sources_have_no_network_or_motion_side_effects():
    rust = (
        ROBOTICS / "engine_kinematics_bridge" / "src" / "main.rs"
    ).read_text(encoding="utf-8")
    ros = (
        ROBOTICS / "ros2" / "engine_trajectory_bridge.py"
    ).read_text(encoding="utf-8")
    abb = executable_lines(ROBOTICS / "abb" / "EngineBridge.mod")
    kuka = executable_lines(ROBOTICS / "kuka" / "engine_bridge.src")
    fanuc = executable_lines(ROBOTICS / "fanuc" / "ENGINE_SOCK.kl")

    for forbidden in ("UdpSocket", "send_to(", "TcpStream", "tokio::net"):
        assert forbidden not in rust
    assert "trajectory_msgs.msg" not in ros
    assert "rclpy" not in ros
    assert ".publish(" not in ros
    assert "movel" not in abb
    assert "movej" not in abb
    assert "socket" not in abb
    assert " lin " not in f" {kuka} "
    assert " ptp " not in f" {kuka} "
    assert "eki_" not in kuka
    for forbidden in (
        "msg_connect",
        "msg_disco",
        "open file",
        "read file_var",
        "set_pos_reg",
        "set_int_reg",
    ):
        assert forbidden not in fanuc


def test_robotics_safety_contract_covers_physical_gate():
    contract = json.loads((ROBOTICS / "safety_contract.json").read_text())

    assert contract["scope"] == "REFERENCE_ONLY_NO_PHYSICAL_ACTUATION"
    assert "bind_network_socket" in contract["blocked"]
    assert "execute_abb_motion" in contract["blocked"]
    assert "execute_kuka_motion" in contract["blocked"]
    assert "execute_fanuc_motion" in contract["blocked"]
    assert "write_fanuc_position_or_integer_register" in contract["blocked"]
    assert "verified emergency stop and safety PLC interlocks" in contract[
        "required_before_physical_use"
    ]
    assert "action-specific human approval" in contract[
        "required_before_physical_use"
    ]


def test_rust_reference_has_local_round_trip_expectations():
    source = (
        ROBOTICS / "engine_kinematics_bridge" / "src" / "main.rs"
    ).read_text(encoding="utf-8")
    expected = "[450.000,-120.500,300.000,180.000,0.000,90.000,250.0]"

    assert expected in source
    assert "velocity_mm_s < 0.0" in source
    assert "value.is_finite()" in source
    assert "#[cfg(test)]" in source


def test_fanuc_reference_validates_and_previews_without_io():
    path = ROBOTICS / "fanuc" / "engine_sock_frame.py"
    spec = importlib.util.spec_from_file_location("engine_sock_frame", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    preview = module.controller_preview([450.0, -120.5, 300.0, 180.0, 0.0, 90.0])

    assert preview["payload"] == "450.000 -120.500 300.000 180.000 0.000 90.000"
    assert preview["socket_opened"] is False
    assert preview["position_register_written"] is False
    assert preview["handshake_triggered"] is False
    assert preview["motion_executed"] is False
    with pytest.raises(ValueError, match="six finite"):
        module.controller_preview([1.0] * 5)


def test_gcode_export_is_bounded_reviewed_and_no_overwrite(tmp_path):
    import sys
    from importlib.util import module_from_spec, spec_from_file_location

    path = ROBOTICS / "gcode" / "engine_gcode_export.py"
    spec = spec_from_file_location("engine_gcode_export", path)
    assert spec is not None and spec.loader is not None
    module = module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    profile = module.MachineProfile.from_json(
        ROBOTICS / "gcode" / "reference_machine_profile.json"
    )
    frames = [
        (0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
        (100.0, 100.0, -2.5, 0.0, 0.0, 0.0),
    ]
    destination = tmp_path / "engine_toolpath.gcode"

    with pytest.raises(ValueError, match="Explicit review"):
        module.build_gcode(
            frames,
            profile,
            velocity_mm_s=40.0,
            human_reviewed_profile=False,
        )
    exported = module.export_gcode_file(
        destination,
        frames,
        profile,
        velocity_mm_s=40.0,
        human_reviewed_profile=True,
    )
    text = exported.read_text(encoding="utf-8")

    assert "G21" in text
    assert "G90" in text
    assert "G1 X100.000 Y100.000 Z-2.500 F2400.0" in text
    assert "M30" in text
    commands = {
        line.split()[0]
        for line in text.splitlines()
        if line and not line.startswith(";")
    }
    assert "M3" not in commands and "M5" not in commands
    assert "G20" not in text
    with pytest.raises(FileExistsError):
        module.export_gcode_file(
            destination,
            frames,
            profile,
            velocity_mm_s=40.0,
            human_reviewed_profile=True,
        )
    with pytest.raises(ValueError, match="outside"):
        module.build_gcode(
            [(101.0, 0.0, 0.0, 0.0, 0.0, 0.0)],
            profile,
            velocity_mm_s=40.0,
            human_reviewed_profile=True,
        )
    with pytest.raises(RuntimeError, match="serial/CNC streaming is disabled"):
        module.stream_to_cnc()


def test_gcode_sources_contain_no_serial_transport():
    rust = (
        ROBOTICS
        / "engine_kinematics_bridge"
        / "src"
        / "gcode.rs"
    ).read_text(encoding="utf-8")
    python = (
        ROBOTICS / "gcode" / "engine_gcode_export.py"
    ).read_text(encoding="utf-8")

    assert "serialport" not in rust
    assert "serial_streaming_status" in rust
    assert "ctypes.CDLL" not in python
    assert "Live serial/CNC streaming is disabled" in python


def test_tomato_support_spec_has_unproven_load_and_machine_gates():
    import sys
    from importlib.util import module_from_spec, spec_from_file_location

    path = ROBOTICS / "farm" / "farm_design_validator.py"
    spec = spec_from_file_location("farm_design_validator", path)
    assert spec is not None and spec.loader is not None
    module = module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)

    report = module.progress_report(ROBOTICS / "farm" / "T-FARM-001.spec.json")

    assert report["status"] == "PARAMETRIC_DRAFT_NOT_LOAD_RATED"
    assert report["load_rating_proven"] is False
    assert report["machine_profile_proven"] is False
    assert report["slicer_preview_proven"] is False
    assert report["physical_print_proven"] is False
    assert report["field_result_proven"] is False
    assert report["selected_material"] == "PETG"
    assert report["gcode_export_allowed"] is False


def test_tomato_openscad_reference_has_no_claimed_physical_rating():
    source = (
        ROBOTICS / "farm" / "T_FARM_SUPPORT_001.scad"
    ).read_text(encoding="utf-8")
    spec = json.loads(
        (ROBOTICS / "farm" / "T-FARM-001.spec.json").read_text()
    )

    assert "PARAMETRIC_DRAFT_NOT_LOAD_RATED" in source
    assert "ground_penetrating_tip" in spec["geometric_controls"]
    assert spec["geometric_controls"]["ground_penetrating_tip"] is False
    assert "supports 2-4 kg" in spec["blocked_claims"]
    assert spec["physical_actions"] == (
        "BLOCKED_PENDING_MACHINE_PROFILE_SIMULATION_AND_APPROVAL"
    )


def test_tomato_base_candidates_keep_geometry_status_and_limits_explicit():
    source = (ROBOTICS / "farm" / "T_FARM_SUPPORT_001.scad").read_text(
        encoding="utf-8"
    )
    spec = json.loads((ROBOTICS / "farm" / "T-FARM-001.spec.json").read_text())
    comparison = spec["base_candidate_comparison"]
    original, reference = comparison["candidates"]

    assert comparison["selection_status"] == "UNDECIDED_PENDING_REVIEW"
    assert comparison["structural_stability_or_root_safety_proven"] is False
    assert (original["base_width_mm"], original["base_depth_mm"]) == (30, 50)
    assert original["geometry_status"] == "NOT_MODELED"
    assert (reference["base_width_mm"], reference["base_depth_mm"]) == (50, 50)
    assert spec["design_targets"]["base_width_mm"] == reference["base_width_mm"]
    assert spec["design_targets"]["base_depth_mm"] == reference["base_depth_mm"]
    assert "post_outer_d = 42;" in source
    assert "base_width = 50;" in source
    assert "base_depth = 50;" in source
    assert original["base_width_mm"] < 42
