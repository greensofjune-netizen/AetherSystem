import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from aether_api import validation_sandbox


class ValidationSnapshotTests(unittest.TestCase):
    def test_validation_request_normalizes_check_aliases(self) -> None:
        files, runtime, checks = validation_sandbox.prepare_validation_request(
            {"sample.py": "pass"}, "Python 3.15", ["lint", "tests", "test", "compile"]
        )
        self.assertEqual(files, {"sample.py": "pass"})
        self.assertEqual(runtime, "Python 3.15")
        self.assertEqual(checks, ["lint", "test", "compile"])

    def test_build_check_is_node_only_and_compile_check_is_python_only(self) -> None:
        self.assertEqual(
            validation_sandbox.prepare_validation_request(
                {"package.json": "{}"}, "TypeScript 24", ["build"]
            )[2],
            ["build"],
        )
        with self.assertRaises(validation_sandbox.ValidationSandboxError):
            validation_sandbox.prepare_validation_request({"sample.py": "pass"}, "Python 3.15", ["build"])
        with self.assertRaises(validation_sandbox.ValidationSandboxError):
            validation_sandbox.prepare_validation_request({"package.json": "{}"}, "TypeScript 24", ["compile"])

    def test_validation_request_rejects_malformed_runtime_and_checks(self) -> None:
        for runtime, checks in (
            (None, ["lint"]),
            ("unsupported", ["lint"]),
            ("Python 3.15", None),
            ("Python 3.15", []),
            ("Python 3.15", [["lint"]]),
        ):
            with self.subTest(runtime=runtime, checks=checks), self.assertRaises(
                validation_sandbox.ValidationSandboxError
            ):
                validation_sandbox.prepare_validation_request({"sample.py": "pass"}, runtime, checks)

    def test_rejects_paths_that_escape_snapshot(self) -> None:
        with self.assertRaises(validation_sandbox.ValidationSandboxError):
            validation_sandbox.normalize_validation_snapshot({"../outside.py": "pass"})

    def test_rejects_snapshots_over_file_limit(self) -> None:
        snapshot = {f"{index}.py": "pass" for index in range(validation_sandbox.MAX_VALIDATION_FILES + 1)}
        with self.assertRaises(validation_sandbox.ValidationSandboxError):
            validation_sandbox.normalize_validation_snapshot(snapshot)

    def test_dependency_context_contains_manifests_only(self) -> None:
        manifests = validation_sandbox._dependency_manifests("Python 3.15", {
            "requirements.txt": "idna==3.10\n",
            "src/main.py": "private workspace source",
        })

        self.assertEqual(manifests, {"requirements.txt": "idna==3.10\n"})

    def test_python_direct_url_dependencies_are_rejected(self) -> None:
        with self.assertRaisesRegex(validation_sandbox.ValidationSandboxError, "Direct URL"):
            validation_sandbox._dependency_manifests("Python 3.15", {
                "requirements.txt": "sample @ https://example.invalid/sample.whl\n",
            })

    def test_npm_dependencies_require_a_registry_lockfile(self) -> None:
        package = json.dumps({"name": "fixture", "dependencies": {"is-number": "7.0.0"}})
        lock = json.dumps({
            "name": "fixture",
            "lockfileVersion": 3,
            "packages": {
                "": {"name": "fixture", "dependencies": {"is-number": "7.0.0"}},
                "node_modules/is-number": {
                    "version": "7.0.0",
                    "resolved": "https://registry.npmjs.org/is-number/-/is-number-7.0.0.tgz",
                },
            },
        })
        manifests = validation_sandbox._dependency_manifests("TypeScript 24", {
            "package.json": package,
            "package-lock.json": lock,
            "src/index.ts": "private workspace source",
        })

        self.assertEqual(set(manifests), {"package.json", "package-lock.json"})
        self.assertNotIn("src/index.ts", manifests)

    def test_npm_lockfile_rejects_non_registry_sources(self) -> None:
        package = json.dumps({"name": "fixture", "dependencies": {"sample": "1.0.0"}})
        lock = json.dumps({
            "lockfileVersion": 3,
            "packages": {
                "": {"name": "fixture", "dependencies": {"sample": "1.0.0"}},
                "node_modules/sample": {
                    "version": "1.0.0",
                    "resolved": "https://packages.example.invalid/sample.tgz",
                },
            },
        })
        with self.assertRaisesRegex(validation_sandbox.ValidationSandboxError, "registry.npmjs.org"):
            validation_sandbox._dependency_manifests("TypeScript 24", {
                "package.json": package,
                "package-lock.json": lock,
            })

    def test_npm_package_json_rejects_direct_dependency_urls(self) -> None:
        package = json.dumps({
            "name": "fixture",
            "dependencies": {"sample": "https://example.invalid/sample.tgz"},
        })
        lock = json.dumps({
            "lockfileVersion": 3,
            "packages": {"": {"name": "fixture"}},
        })
        with self.assertRaisesRegex(validation_sandbox.ValidationSandboxError, "source is not allowed"):
            validation_sandbox._dependency_manifests("TypeScript 24", {
                "package.json": package,
                "package-lock.json": lock,
            })

    def test_dependency_installer_mounts_only_manifest_directory(self) -> None:
        commands: list[list[str]] = []

        def fake_runner(command, **_kwargs):
            commands.append(command)
            return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_directory = root / "manifests"
            dependency_directory = root / "dependencies"
            validation_sandbox._install_workspace_dependencies(
                "Python 3.15",
                "runner:local",
                {"requirements.txt": "idna==3.10\n"},
                manifest_directory,
                dependency_directory,
                runner=fake_runner,
            )

            install_command = commands[0]
            mounts = [install_command[index + 1] for index, value in enumerate(install_command[:-1]) if value == "--mount"]
            self.assertTrue(any(str(manifest_directory) in mount and "readonly" in mount for mount in mounts))
            self.assertTrue(any(str(dependency_directory) in mount and "readonly" not in mount for mount in mounts))
            self.assertNotIn(str(root / "source"), " ".join(install_command))
            self.assertIn("--network", install_command)
            self.assertIn("bridge", install_command)
            self.assertIn("--only-binary=:all:", install_command)
            self.assertEqual([path.name for path in manifest_directory.iterdir()], ["requirements.txt"])


class ValidationCommandTests(unittest.TestCase):
    def test_node_runner_image_rebuilds_when_checker_source_changes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            context = root / "workers" / "pipeline-worker" / "validation-runner"
            context.mkdir(parents=True)
            dockerfile = context / "Dockerfile.node"
            runner_source = context / "node_runner.mjs"
            dockerfile.write_text("FROM node:24-slim\n", encoding="utf-8")
            runner_source.write_text("console.log('new checker')\n", encoding="utf-8")
            expected_hash = hashlib.sha256(
                b"Dockerfile.node" + dockerfile.read_bytes()
                + b"node_runner.mjs" + runner_source.read_bytes()
            ).hexdigest()
            commands: list[list[str]] = []

            def fake_runner(command, **_kwargs):
                commands.append(command)
                if "inspect" in command:
                    return subprocess.CompletedProcess(command, 0, stdout="old-hash\n", stderr="")
                return subprocess.CompletedProcess(command, 0, stdout="built", stderr="")

            with patch.object(
                validation_sandbox,
                "__file__",
                str(root / "src" / "aether_api" / "validation_sandbox.py"),
            ):
                image = validation_sandbox._ensure_runner_image("TypeScript 24", fake_runner)

        self.assertEqual(image, "aethersystem-validation-node:local")
        build = next(command for command in commands if "build" in command)
        self.assertIn(f"org.aether.validation.source-hash={expected_hash}", build)

    def test_node_runner_image_reuses_matching_source_fingerprint(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            context = root / "workers" / "pipeline-worker" / "validation-runner"
            context.mkdir(parents=True)
            dockerfile = context / "Dockerfile.node"
            runner_source = context / "node_runner.mjs"
            dockerfile.write_text("FROM node:24-slim\n", encoding="utf-8")
            runner_source.write_text("console.log('current checker')\n", encoding="utf-8")
            expected_hash = hashlib.sha256(
                b"Dockerfile.node" + dockerfile.read_bytes()
                + b"node_runner.mjs" + runner_source.read_bytes()
            ).hexdigest()
            commands: list[list[str]] = []

            def fake_runner(command, **_kwargs):
                commands.append(command)
                return subprocess.CompletedProcess(command, 0, stdout=expected_hash, stderr="")

            with patch.object(
                validation_sandbox,
                "__file__",
                str(root / "src" / "aether_api" / "validation_sandbox.py"),
            ):
                image = validation_sandbox._ensure_runner_image("TypeScript 24", fake_runner)

        self.assertEqual(image, "aethersystem-validation-node:local")
        self.assertEqual(len(commands), 1)

    def test_validation_container_does_not_mount_docker_socket_or_pass_cloud_credentials(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            command = validation_sandbox._container_command(
                Path(directory), "runner:local", ["pytest", "/workspace"], "Python 3.15", None
            )
        environment = [
            command[index + 1]
            for index, value in enumerate(command[:-1])
            if value == "--env"
        ]
        self.assertIn("--network", command)
        self.assertEqual(command[command.index("--network") + 1], "none")
        self.assertNotIn("--privileged", command)
        self.assertFalse(any("docker.sock" in value for value in command))
        self.assertFalse(any(value.startswith(("AZURE_", "AETHER_CF_ACCESS_")) for value in environment))

    def test_validation_uses_writable_copy_and_preserves_read_only_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            command = validation_sandbox._container_command(
                Path(directory),
                "runner:local",
                ["node", "/opt/aether-validation-runner.mjs", "build", "/workspace"],
                "TypeScript 24",
                None,
            )

        tmpfs_values = [
            command[index + 1]
            for index, value in enumerate(command[:-1])
            if value == "--tmpfs"
        ]
        workspace_tmpfs = next(value for value in tmpfs_values if value.startswith("/workspace:"))
        input_mount = next(value for value in command if "target=/input" in value)
        copy_command = next(value for value in command if value.startswith("find /input"))

        self.assertIn("rw", workspace_tmpfs)
        self.assertIn("readonly", input_mount)
        self.assertIn("-name node_modules", copy_command)
        self.assertIn("exec \"$@\"", copy_command)
        self.assertIn("/workspace", command)

    def test_timed_out_container_is_removed(self) -> None:
        commands: list[list[str]] = []

        def fake_runner(command, **_kwargs):
            commands.append(command)
            if command[1] == "run":
                raise subprocess.TimeoutExpired(command, 90)
            return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

        with self.assertRaisesRegex(validation_sandbox.ValidationSandboxError, "timed out and was removed"):
            validation_sandbox._run_validation_container(
                ["docker", "run", "--rm", "runner:local"], runner=fake_runner, timeout=90
            )

        container_name = commands[0][commands[0].index("--name") + 1]
        self.assertEqual(commands[1], ["docker", "rm", "--force", container_name])

    def test_timeout_reports_unconfirmed_container_removal(self) -> None:
        def fake_runner(command, **_kwargs):
            if command[1] == "run":
                raise subprocess.TimeoutExpired(command, 90)
            return subprocess.CompletedProcess(command, 1, stdout="", stderr="daemon unavailable")

        with self.assertRaisesRegex(validation_sandbox.ValidationSandboxError, "Could not confirm removal"):
            validation_sandbox._run_validation_container(
                ["docker", "run", "--rm", "runner:local"], runner=fake_runner, timeout=90
            )

    def test_dependency_install_failure_cleans_all_temporary_directories(self) -> None:
        def failing_install(_runtime, _image, _manifests, manifest_directory, dependency_directory, *, runner):
            manifest_directory.mkdir()
            dependency_directory.mkdir()
            raise validation_sandbox.ValidationSandboxError("dependency install failed")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with (
                patch.object(validation_sandbox, "__file__", str(root / "src/aether_api/validation_sandbox.py")),
                patch.object(validation_sandbox, "_dependency_manifests", return_value={"requirements.txt": "idna==3.10"}),
                patch.object(validation_sandbox, "_ensure_runner_image", return_value="runner:local"),
                patch.object(validation_sandbox, "_install_workspace_dependencies", side_effect=failing_install),
            ):
                success, summary = validation_sandbox.run_workspace_checks(
                    {"sample.py": "pass"}, "Python 3.15", ["test"]
                )

            self.assertFalse(success)
            self.assertIn("dependency install failed", summary)
            self.assertEqual(list(root.iterdir()), [])

    def test_python_checks_use_network_isolated_read_only_container(self) -> None:
        commands: list[list[str]] = []

        def fake_runner(command, **_kwargs):
            commands.append(command)
            return subprocess.CompletedProcess(command, 0, stdout="ok", stderr="")

        with patch.object(validation_sandbox, "_ensure_runner_image", return_value="runner:local"):
            success, summary = validation_sandbox.run_workspace_checks(
                {"tests/test_sample.py": "import unittest\n"},
                "Python 3.15",
                ["lint", "test"],
                runner=fake_runner,
            )

        self.assertTrue(success)
        self.assertEqual(summary, "lint passed; test passed")
        self.assertEqual(len(commands), 2)
        self.assertIn("--network", commands[0])
        self.assertIn("none", commands[0])
        self.assertIn("--read-only", commands[0])
        self.assertTrue(any("readonly" in argument for argument in commands[0]))
        self.assertIn("ruff", commands[0])
        self.assertIn("pytest", commands[1])

    def test_rejects_unsupported_checks_without_running_container(self) -> None:
        called = False

        def fake_runner(command, **_kwargs):
            nonlocal called
            called = True
            return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

        success, summary = validation_sandbox.run_workspace_checks(
            {"main.py": "pass"},
            "Python 3.15",
            ["arbitrary-shell"],
            runner=fake_runner,
        )

        self.assertFalse(success)
        self.assertIn("not supported", summary)
        self.assertFalse(called)

    def test_bounds_aggregated_failure_summary(self) -> None:
        def fake_runner(command, **_kwargs):
            return subprocess.CompletedProcess(command, 1, stdout="x" * 700, stderr="")

        with patch.object(validation_sandbox, "_ensure_runner_image", return_value="runner:local"):
            success, summary = validation_sandbox.run_workspace_checks(
                {"sample.py": "pass"},
                "Python 3.15",
                ["lint", "test"],
                runner=fake_runner,
            )

        self.assertFalse(success)
        self.assertLessEqual(len(summary), 1000)


if __name__ == "__main__":
    unittest.main()