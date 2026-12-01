from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path


class _EmbedAudit(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.script_count = 0
        self.external_resources: list[str] = []
        self.landmarks: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "script":
            self.script_count += 1
        if tag in {"header", "nav", "main", "footer"}:
            self.landmarks.add(tag)
        for name, value in attrs:
            if name in {"href", "src"} and value is not None:
                if value.startswith(("http://", "https://", "//")):
                    self.external_resources.append(value)


def test_wix_api_website_is_static_and_keeps_api_private() -> None:
    embed_path = Path(__file__).resolve().parents[1] / "website" / "wix-embed.html"
    content = embed_path.read_text(encoding="utf-8")
    audit = _EmbedAudit()
    audit.feed(content)

    assert audit.script_count == 0
    assert audit.external_resources == []
    assert "AETHER_API_TOKEN" in content
    assert "does not proxy requests" in content
    assert "API access is not hosted here" in content


def test_public_matrix_site_has_local_assets_and_evidence_labels() -> None:
    root = Path(__file__).resolve().parents[1] / "website"
    content = (root / "index.html").read_text(encoding="utf-8")
    audit = _EmbedAudit()
    audit.feed(content)
    css = (root / "matrix-site.css").read_text(encoding="utf-8")
    script = (root / "matrix-site.js").read_text(encoding="utf-8")
    worker = (root.parent / "worker" / "index.js").read_text(encoding="utf-8")

    assert audit.landmarks == {"header", "nav", "main", "footer"}
    assert audit.external_resources == ["https://aetherengineapi.com.co/"]
    assert audit.script_count == 1
    assert 'href="#main-content"' in content
    assert 'aria-current="page"' in content
    assert "Synthetic telemetry explorer" in content
    assert "No live private telemetry" in content
    assert "No private access" in content
    assert 'id="telemetry-table"' in content
    assert "content-visibility: auto" in css
    assert "@container" in css
    assert "prefers-reduced-motion" in css
    assert "connect-src 'none'" in worker
    assert "SITE_ASSETS" in worker
    assert "fetch(" not in script
    assert "d3." not in script
