from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_microsoft_agent_bundle_keeps_license_and_pinned_source_notice():
    license_text = (ROOT / ".github/agents/LICENSE.md").read_text(encoding="utf-8")
    notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")

    assert "MIT License" in license_text
    assert "Microsoft Corporation" in license_text
    assert "microsoft/vscode-azureresourcegroups" in notices
    assert "8243a07a5728974b85abb959bba051c2bacbabe9" in notices
    assert "task.agent.md" in notices