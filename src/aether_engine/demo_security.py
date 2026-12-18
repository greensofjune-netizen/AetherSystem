"""Public demonstration security and verification checklist."""

from __future__ import annotations

from datetime import datetime, timezone


def demo_security_manifest() -> dict[str, object]:
    return {
        "generatedAtUtc": datetime.now(timezone.utc).isoformat(),
        "checks": (
            {"id": "custom_https", "status": "PASS", "evidence": "Anonymous request to preview.aetherengineapi.com.co returned HTTP 302 to the Cloudflare Access host."},
            {"id": "api_health_proxy", "status": "PARTIAL", "evidence": "The custom-host API health path redirects to Access; the direct ACA origin health route is externally reachable without Access."},
            {"id": "authenticated_workspace_api", "status": "PASS", "evidence": "Unauthenticated direct-origin /api/workspaces returned HTTP 401; application session auth remains active."},
            {"id": "public_recovery_container", "status": "NOT_VERIFIED", "evidence": "No recovery container was identified in the read-only subscription resource inventory."},
            {"id": "cloudflare_access_policy", "status": "BLOCKED", "evidence": "Custom hostname redirects to Access, but the public ACA origin bypasses Access and wildcard DNS/policy coverage is unverified."},
            {"id": "durable_application_database", "status": "BLOCKED", "evidence": "The deployed API Container App uses SQLite; no PostgreSQL resource was found in the subscription inventory."},
            {"id": "storage_backup_retention", "status": "BLOCKED", "evidence": "Azure Storage blob/container delete retention and restore policy are not configured; no management policy was found."},
            {"id": "independent_human_review", "status": "NOT_PERFORMED", "evidence": "No named reviewer has approved Darma or the Stanford scope."},
        ),
        "deploymentReadiness": "STAGING_BLOCKED",
        "demoInstruction": "Do not enable public preview access or claim staging readiness until direct-origin bypass, durable persistence, backup retention, and wildcard Access coverage are resolved and retested.",
    }
