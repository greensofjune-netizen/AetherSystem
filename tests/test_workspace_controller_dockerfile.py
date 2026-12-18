import shlex
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTEXT = ROOT / "services/workspace-controller"


def test_controller_dockerfile_copy_sources_exist_in_build_context():
    dockerfile = CONTEXT / "Dockerfile"
    for line in dockerfile.read_text(encoding="utf-8").splitlines():
        if not line.lstrip().upper().startswith("COPY "):
            continue
        parts = shlex.split(line)
        sources = [part for part in parts[1:-1] if not part.startswith("--")]
        for source in sources:
            assert (CONTEXT / source).exists(), f"Missing Docker COPY source: {source}"