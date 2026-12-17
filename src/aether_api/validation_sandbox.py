"""Run fixed workspace lint/test commands in network-isolated containers."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tomllib
from pathlib import Path, PurePosixPath
from typing import Any, Callable
from urllib.parse import urlparse
from uuid import uuid4

MAX_VALIDATION_FILES = 80
MAX_VALIDATION_BYTES = 262_144
MAX_VALIDATION_PATH = 512
VALIDATION_IMAGES = {
    "Python 3.15": "aethersystem-validation-python:local",
    "TypeScript 24": "aethersystem-validation-node:local",
}
VALIDATION_CHECKS = {"lint", "test", "tests", "compile", "build"}


class ValidationSandboxError(RuntimeError):
    """Raised when workspace data or sandbox setup is not safe to run."""


def normalize_validation_snapshot(snapshot: Any) -> dict[str, str]:
    if not isinstance(snapshot, dict) or not snapshot:
        raise ValidationSandboxError("Validation snapshot is empty or invalid.")
    if len(snapshot) > MAX_VALIDATION_FILES:
        raise ValidationSandboxError("Validation snapshot has too many files.")

    normalized: dict[str, str] = {}
    total_bytes = 0
    for raw_path, content in snapshot.items():
        if (
            not isinstance(raw_path, str)
            or not raw_path
            or len(raw_path) > MAX_VALIDATION_PATH
            or "\\" in raw_path
            or not isinstance(content, str)
        ):
            raise ValidationSandboxError("Validation snapshot contains an invalid file.")
        path = PurePosixPath(raw_path)
        if path.is_absolute() or not path.parts or ".." in path.parts or str(path) != raw_path:
            raise ValidationSandboxError("Validation file paths must remain inside the workspace.")
        if path.parts[0] == "node_modules":
            raise ValidationSandboxError("Workspace snapshots must not include node_modules.")
        total_bytes += len(content.encode("utf-8"))
        if total_bytes > MAX_VALIDATION_BYTES:
            raise ValidationSandboxError("Validation snapshot exceeds the 256 KB limit.")
        normalized[raw_path] = content
    return normalized


def prepare_validation_request(
    snapshot: Any,
    runtime: object,
    checks: object,
) -> tuple[dict[str, str], str, list[str]]:
    files = normalize_validation_snapshot(snapshot)
    if not isinstance(runtime, str) or runtime not in VALIDATION_IMAGES:
        raise ValidationSandboxError("Validation runtime is not supported.")
    runtime_checks = (
        {"lint", "test", "tests", "compile"}
        if runtime == "Python 3.15"
        else {"lint", "test", "tests", "build"}
    )
    if (
        not isinstance(checks, list)
        or not checks
        or any(not isinstance(check, str) or check not in runtime_checks for check in checks)
    ):
        raise ValidationSandboxError("Requested validation checks are not supported.")
    normalized_checks = list(dict.fromkeys("test" if check == "tests" else check for check in checks))
    return files, runtime, normalized_checks


def _dependency_manifests(runtime: str, files: dict[str, str]) -> dict[str, str]:
    if runtime == "Python 3.15":
        requirements: list[str] = []
        try:
            from pip._vendor.packaging.requirements import (
                InvalidRequirement,
                Requirement,
            )
        except ImportError as error:
            raise ValidationSandboxError("Python dependency manifest parser is unavailable.") from error

        for manifest_name in ("requirements.txt", "requirements-dev.txt", "requirements-test.txt"):
            content = files.get(manifest_name, "")
            for raw_line in content.splitlines():
                line = raw_line.split("#", 1)[0].strip()
                if not line:
                    continue
                if line.startswith("-"):
                    raise ValidationSandboxError("Requirements options and nested files are not allowed in the sandbox.")
                try:
                    requirement = Requirement(line)
                except InvalidRequirement as error:
                    raise ValidationSandboxError(f"Invalid Python requirement: {line[:120]}") from error
                if requirement.url:
                    raise ValidationSandboxError("Direct URL and VCS Python dependencies are not allowed.")
                requirements.append(str(requirement))

        pyproject = files.get("pyproject.toml")
        if pyproject:
            try:
                project_data = tomllib.loads(pyproject)
            except tomllib.TOMLDecodeError as error:
                raise ValidationSandboxError("pyproject.toml is invalid.") from error
            project = project_data.get("project", {})
            if not project and project_data.get("tool", {}).get("poetry"):
                raise ValidationSandboxError("Poetry dependencies must be exported to requirements.txt for sandbox checks.")
            project_requirements = list(project.get("dependencies", []))
            optional = project.get("optional-dependencies", {})
            for group in ("dev", "test", "tests"):
                project_requirements.extend(optional.get(group, []))
            for line in project_requirements:
                try:
                    requirement = Requirement(line)
                except InvalidRequirement as error:
                    raise ValidationSandboxError(f"Invalid pyproject dependency: {str(line)[:120]}") from error
                if requirement.url:
                    raise ValidationSandboxError("Direct URL and VCS Python dependencies are not allowed.")
                requirements.append(str(requirement))

        if not requirements:
            return {}
        return {"requirements.txt": "\n".join(dict.fromkeys(requirements)) + "\n"}

    if runtime == "TypeScript 24":
        package_json = files.get("package.json")
        lock_name = "npm-shrinkwrap.json" if "npm-shrinkwrap.json" in files else "package-lock.json"
        lock_content = files.get(lock_name)
        if package_json is None and lock_content is None:
            return {}
        if package_json is None or lock_content is None:
            raise ValidationSandboxError("Node dependencies require both package.json and a lockfile.")
        try:
            package_data = json.loads(package_json)
            lock_data = json.loads(lock_content)
        except json.JSONDecodeError as error:
            raise ValidationSandboxError("Node dependency manifests must contain valid JSON.") from error
        if package_data.get("workspaces"):
            raise ValidationSandboxError("Node workspaces are not supported by the isolated dependency resolver.")
        has_dependencies = any(package_data.get(name) for name in ("dependencies", "devDependencies", "optionalDependencies"))
        if not has_dependencies:
            return {}
        for section in ("dependencies", "devDependencies", "optionalDependencies"):
            for package_name, specifier in package_data.get(section, {}).items():
                if not isinstance(specifier, str) or specifier.lower().startswith((
                    "http:", "https:", "git:", "git+", "github:", "file:", "link:", "workspace:",
                )):
                    raise ValidationSandboxError(f"Node dependency source is not allowed: {package_name}.")
        if lock_data.get("lockfileVersion") not in {2, 3} or not isinstance(lock_data.get("packages"), dict):
            raise ValidationSandboxError("Node dependencies require a package-lock v2/v3 lockfile.")
        for package in lock_data["packages"].values():
            if isinstance(package, dict) and package.get("link"):
                raise ValidationSandboxError("Node workspace links are not allowed in the sandbox lockfile.")
            resolved = package.get("resolved") if isinstance(package, dict) else None
            if resolved and (urlparse(resolved).scheme != "https" or urlparse(resolved).hostname != "registry.npmjs.org"):
                raise ValidationSandboxError("Node lockfiles may resolve packages only from registry.npmjs.org.")
        return {"package.json": package_json, "package-lock.json": lock_content}

    raise ValidationSandboxError(f"Validation runtime is not supported: {runtime}.")


def _run_validation_container(
    command: list[str],
    *,
    runner: Callable[..., subprocess.CompletedProcess[str]],
    timeout: int,
) -> subprocess.CompletedProcess[str]:
    container_name = f"aether-validation-{uuid4().hex}"
    try:
        return runner(
            [*command[:2], "--name", container_name, *command[2:]],
            capture_output=True, text=True, timeout=timeout, check=False,
        )
    except subprocess.TimeoutExpired as error:
        try:
            removal = runner(
                ["docker", "rm", "--force", container_name],
                capture_output=True, text=True, timeout=30, check=False,
            )
        except (OSError, subprocess.SubprocessError) as cleanup_error:
            raise ValidationSandboxError(
                f"Could not confirm removal of timed-out container {container_name}."
            ) from cleanup_error
        if removal.returncode != 0:
            raise ValidationSandboxError(
                f"Could not confirm removal of timed-out container {container_name}."
            ) from error
        raise ValidationSandboxError("Validation container timed out and was removed.") from error


def _install_workspace_dependencies(
    runtime: str,
    image: str,
    manifests: dict[str, str],
    manifest_directory: Path,
    dependency_directory: Path,
    *,
    runner: Callable[..., subprocess.CompletedProcess[str]],
) -> None:
    manifest_directory.mkdir()
    dependency_directory.mkdir()
    for name, content in manifests.items():
        (manifest_directory / name).write_text(content, encoding="utf-8")

    if runtime == "Python 3.15":
        install_command = [
            "python", "-m", "pip", "install", "--disable-pip-version-check",
            "--no-cache-dir", "--only-binary=:all:", "--target", "/deps",
            "-r", "/manifests/requirements.txt",
        ]
    else:
        install_command = [
            "sh", "-lc",
            "mkdir -p /deps/project && "
            "cp /manifests/package.json /deps/project/package.json && "
            "cp /manifests/package-lock.json /deps/project/package-lock.json && "
            "npm ci --prefix /deps/project --ignore-scripts --no-audit --no-fund --cache /tmp/npm-cache && "
            "mv /deps/project/node_modules /deps/node_modules",
        ]

    installed = _run_validation_container([
        "docker", "run", "--rm", "--network", "bridge", "--read-only",
        "--pids-limit", "32", "--memory", "512m", "--cpus", "1",
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
        "--tmpfs", "/tmp:rw,nosuid,size=128m",
        "--mount", f"type=bind,source={manifest_directory.resolve()},target=/manifests,readonly",
        "--mount", f"type=bind,source={dependency_directory.resolve()},target=/deps",
        "--env", "HOME=/tmp", "--env", "PIP_CACHE_DIR=/tmp/pip-cache",
        "--env", "npm_config_cache=/tmp/npm-cache",
        image, *install_command,
    ], runner=runner, timeout=600)
    if installed.returncode != 0:
        detail = (installed.stderr or installed.stdout or "dependency install failed").strip()[-400:]
        raise ValidationSandboxError(f"Dependency installation failed: {detail}")


def _ensure_runner_image(
    runtime: str,
    runner: Callable[..., subprocess.CompletedProcess[str]],
) -> str:
    image = VALIDATION_IMAGES.get(runtime)
    if image is None:
        raise ValidationSandboxError(f"Validation runtime is not supported: {runtime}.")

    repository_root = Path(__file__).resolve().parents[2]
    build_context = repository_root / "workers" / "pipeline-worker" / "validation-runner"
    dockerfile = build_context / ("Dockerfile.python" if runtime == "Python 3.15" else "Dockerfile.node")
    source_files = [dockerfile]
    if runtime == "TypeScript 24":
        source_files.append(build_context / "node_runner.mjs")
    fingerprint = hashlib.sha256()
    for source_file in source_files:
        fingerprint.update(source_file.name.encode("utf-8"))
        fingerprint.update(source_file.read_bytes())
    source_hash = fingerprint.hexdigest()

    inspect = runner(
        [
            "docker", "image", "inspect", "--format",
            '{{ index .Config.Labels "org.aether.validation.source-hash" }}', image,
        ],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if inspect.returncode == 0 and inspect.stdout.strip() == source_hash:
        return image

    build = runner(
        [
            "docker", "build", "--label",
            f"org.aether.validation.source-hash={source_hash}",
            "--tag", image, "--file", str(dockerfile), str(build_context),
        ],
        capture_output=True,
        text=True,
        timeout=600,
        check=False,
    )
    if build.returncode != 0:
        detail = (build.stderr or build.stdout or "image build failed").strip()[-400:]
        raise ValidationSandboxError(f"Could not build the local validation image: {detail}")
    return image


def _container_command(
    sandbox_directory: Path,
    image: str,
    command: list[str],
    runtime: str,
    dependency_directory: Path | None,
) -> list[str]:
    args = [
        "docker", "run", "--rm",
        "--network", "none",
        "--read-only",
        "--pids-limit", "64",
        "--memory", "512m",
        "--cpus", "1",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
        "--tmpfs", "/workspace:rw,nosuid,nodev,size=256m,uid=65534,gid=65534",
        "--mount", f"type=bind,source={sandbox_directory.resolve()},target=/input,readonly",
        "--workdir", "/workspace",
        "--user", "65534:65534",
        "--env", "HOME=/tmp",
        "--env", "TMPDIR=/tmp",
        "--env", "PYTHONDONTWRITEBYTECODE=1",
        "--env", "RUFF_CACHE_DIR=/tmp/ruff-cache",
    ]
    if runtime == "Python 3.15":
        args.extend(["--env", "PYTHONPATH=/workspace:/workspace/src:/opt/aether-validation-deps"])
        if dependency_directory is not None:
            args.extend([
                "--mount",
                f"type=bind,source={dependency_directory.resolve()},target=/opt/aether-validation-deps,readonly",
            ])
    elif dependency_directory is not None:
        (sandbox_directory / "node_modules").mkdir(exist_ok=True)
        args.extend([
            "--mount",
            f"type=bind,source={(dependency_directory / 'node_modules').resolve()},target=/workspace/node_modules,readonly",
        ])
    args.extend(
        [
            image,
            "sh",
            "-c",
            "find /input -mindepth 1 -maxdepth 1 ! -name node_modules -exec cp -a {} /workspace/ \\; && exec \"$@\"",
            "validation-runner",
            *command,
        ]
    )
    return args


def _node_check_command(check: str) -> list[str]:
    return ["node", "/opt/aether-validation-runner.mjs", check, "/workspace"]


def run_workspace_checks(
    snapshot: Any,
    runtime: str,
    checks: list[str],
    *,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> tuple[bool, str]:
    repository_root = Path(__file__).resolve().parents[2]
    sandbox_root = Path(os.environ.get("AETHER_SANDBOX_ROOT", repository_root)).resolve()
    sandbox_root.mkdir(parents=True, exist_ok=True)
    sandbox_directory = sandbox_root / f".aether-validation-{uuid4().hex}"
    dependency_directory: Path | None = None
    manifest_directory: Path | None = None
    try:
        files, runtime, normalized_checks = prepare_validation_request(snapshot, runtime, checks)
        manifests = (
            _dependency_manifests(runtime, files)
            if any(check in {"test", "build"} for check in normalized_checks)
            else {}
        )
        image = _ensure_runner_image(runtime, runner)

        try:
            sandbox_directory.mkdir()
            if manifests:
                dependency_directory = sandbox_root / f".aether-validation-deps-{uuid4().hex}"
                manifest_directory = sandbox_root / f".aether-validation-manifests-{uuid4().hex}"
                _install_workspace_dependencies(
                    runtime,
                    image,
                    manifests,
                    manifest_directory,
                    dependency_directory,
                    runner=runner,
                )
            root = sandbox_directory.resolve()
            for relative_path, content in files.items():
                destination = (root / PurePosixPath(relative_path)).resolve()
                if root not in destination.parents:
                    raise ValidationSandboxError("Validation file escaped its workspace snapshot.")
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_text(content, encoding="utf-8")

            summaries: list[str] = []
            failures: list[str] = []
            for check in normalized_checks:
                if runtime == "Python 3.15":
                    if check == "lint":
                        command = ["ruff", "check", "--ignore", "EXE002", "--output-format", "concise", "/workspace"]
                    elif check == "compile":
                        command = [
                            "python",
                            "-c",
                            "import ast; from pathlib import Path; files=list(Path('/workspace').rglob('*.py')); "
                            "[ast.parse(path.read_text(encoding='utf-8'), filename=str(path)) for path in files]; "
                            "print(f'Parsed {len(files)} Python files.')",
                        ]
                    else:
                        command = ["pytest", "-q", "-p", "no:cacheprovider", "/workspace"]
                else:
                    command = _node_check_command(check)

                result = _run_validation_container(
                    _container_command(sandbox_directory, image, command, runtime, dependency_directory),
                    runner=runner, timeout=90,
                )
                output = (result.stdout + result.stderr).strip()
                if result.returncode != 0:
                    detail = output[-500:] or f"exit code {result.returncode}"
                    failures.append(f"{check} failed: {detail}")
                else:
                    summaries.append(f"{check} passed")
            if failures:
                return False, "; ".join([*summaries, *failures])[:1000]
            return True, "; ".join(summaries)
        finally:
            for temporary_directory in (sandbox_directory, dependency_directory, manifest_directory):
                if temporary_directory is not None and temporary_directory.exists():
                    shutil.rmtree(temporary_directory)
    except (OSError, subprocess.SubprocessError, ValidationSandboxError) as error:
        return False, str(error)[:1000]