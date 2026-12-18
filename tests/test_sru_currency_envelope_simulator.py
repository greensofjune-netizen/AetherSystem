import hashlib
import json

import pytest

from SRU.currency_envelope_simulator import CurrencyEnvelopeSimulator


def test_simulation_returns_unkeyed_fingerprint_without_claiming_attestation():
    payload = {
        "currency_asset_id": "DOMESTIC_CBDC_BRIDGE",
        "amount_usd_equiv": 125.0,
    }

    result = CurrencyEnvelopeSimulator().simulate(payload)
    canonical_payload = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")

    assert result["payload_sha256"] == hashlib.sha256(canonical_payload).hexdigest()
    assert result["simulation_only"] is True
    assert result["authenticated"] is False
    assert result["post_quantum_security"] is False
    assert result["funds_moved"] is False


def test_simulation_rejects_unknown_currency_profile():
    with pytest.raises(ValueError, match="not recognized"):
        CurrencyEnvelopeSimulator().simulate({"currency_asset_id": "UNKNOWN"})


def test_simulation_rejects_non_finite_json_values():
    with pytest.raises(ValueError, match="finite JSON values"):
        CurrencyEnvelopeSimulator().simulate({"amount": float("nan")})