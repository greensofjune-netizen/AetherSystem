import json

from aether_engine.foundation import build_release_manifest, foundation_status
from aether_engine.public_readiness import public_readiness_manifest


def test_foundation_status_discloses_every_gate(tmp_path):
    status = foundation_status()
    assert status["foundationEdition"] is True
    assert len(status["gates"]) == 6
    ids = {gate["id"] for gate in status["gates"]}
    assert ids == {"credits", "access", "persistence", "independent_review", "release_record", "consent"}


def test_release_manifest_is_hashable_and_explicit(tmp_path):
    manifest = build_release_manifest(str(tmp_path))
    assert manifest["release"] == "Aetheria Foundation Edition"
    assert manifest["manifestSha256"]
    assert manifest["unverifiedClaims"]


def test_public_readiness_never_claims_endorsement(tmp_path):
    manifest = public_readiness_manifest(str(tmp_path))

    assert manifest["readinessLevel"] == "LOCAL_DEVELOPMENT_VERIFIED"
    assert manifest["deploymentReadiness"] == "NOT_ASSESSED"
    assert manifest["endorsement"] == "NONE_CLAIMED"
    assert manifest["academicCertification"] == "NOT_A_CERTIFICATION"
    assert "Durable cross-revision Azure database persistence." not in manifest["knownLimitations"]
    assert "No independent Darma human-review record is claimed." in manifest["knownLimitations"]


def test_public_readiness_consumes_bom_encoded_cloud_preflight(tmp_path):
    snapshot = {
        "revision": "0000008",
        "readinessLevel": "LOCAL_DEVELOPMENT_VERIFIED",
        "deploymentReadiness": "STAGING_BLOCKED",
        "deploymentEvidence": {
            "cloudflareAccess": "PARTIAL_ORIGIN_BYPASS",
            "databasePersistence": "EPHEMERAL_SQLITE",
        },
        "knownLimitations": ["Direct API origin remains externally reachable."],
    }
    (tmp_path / ".aetheria-ready.json").write_text(
        "\ufeff" + json.dumps(snapshot),
        encoding="utf-8",
    )

    manifest = public_readiness_manifest(str(tmp_path))

    assert manifest["readinessLevel"] == "LOCAL_DEVELOPMENT_VERIFIED"
    assert manifest["deploymentReadiness"] == "STAGING_BLOCKED"
    assert manifest["snapshotRevision"] == "0000008"
    assert manifest["deploymentEvidence"]["cloudflareAccess"] == "PARTIAL_ORIGIN_BYPASS"
    assert manifest["deploymentEvidence"]["databasePersistence"] == "EPHEMERAL_SQLITE"
    assert "Direct API origin remains externally reachable." in manifest["knownLimitations"]
