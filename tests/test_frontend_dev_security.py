from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_vite_dev_servers_keep_default_host_validation():
    configs = (
        ROOT / "frontend/aether-web/vite.config.ts",
        ROOT / "services/web/vite.config.ts",
    )

    for config in configs:
        source = config.read_text(encoding="utf-8")
        assert "host: true" in source
        assert "allowedHosts: true" not in source
        assert "allowedHosts: false" not in source