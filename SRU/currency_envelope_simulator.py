"""Non-operational currency-envelope simulator for SRU design discussions.

This module does not connect to a payment rail, authenticate a sender, create a
digital signature, attest to post-quantum security, or move funds. Its SHA-256
fingerprint is an unkeyed checksum for demonstration only.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

_PLATFORM_PROFILES = {
    "DOMESTIC_CBDC_BRIDGE": "Illustrative domestic CBDC bridge profile",
    "DOMESTIC_FED_WIRE": "Illustrative domestic fiat rail profile",
    "DECENTRALIZED_BTC": "Illustrative Bitcoin-like UTXO profile",
    "DECENTRALIZED_EVM": "Illustrative EVM-like account profile",
}

_SIMULATION_NOTICE = (
    "Simulation only: no payment rail, authentication, digital signature, "
    "post-quantum cryptography, or funds movement is implemented."
)


class CurrencyEnvelopeSimulator:
    """Describe an example envelope without implying a real transaction."""

    def simulate(self, payment_payload: Mapping[str, Any]) -> dict[str, Any]:
        """Return metadata and an unkeyed fingerprint for a JSON payload."""
        if not isinstance(payment_payload, Mapping):
            raise TypeError("payment_payload must be a mapping.")

        target_currency = payment_payload.get(
            "currency_asset_id", "DECENTRALIZED_EVM"
        )
        if not isinstance(target_currency, str):
            raise ValueError("currency_asset_id must be a string.")

        profile = _PLATFORM_PROFILES.get(target_currency)
        if profile is None:
            raise ValueError(
                f"Target currency profile {target_currency!r} is not recognized."
            )

        try:
            canonical_payload = json.dumps(
                payment_payload,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
                allow_nan=False,
            ).encode("utf-8")
        except (TypeError, ValueError) as error:
            raise ValueError("payment_payload must contain finite JSON values.") from error

        return {
            "simulation_only": True,
            "status": "SIMULATION_ONLY_NOT_AUTHENTICATED",
            "target_currency_profile": target_currency,
            "profile_description": profile,
            "payload_sha256": hashlib.sha256(canonical_payload).hexdigest(),
            "fingerprint_type": "UNKEYED_CHECKSUM_NOT_A_SIGNATURE",
            "authenticated": False,
            "post_quantum_security": False,
            "funds_moved": False,
            "notice": _SIMULATION_NOTICE,
        }


if __name__ == "__main__":
    example_transaction = {
        "currency_asset_id": "DOMESTIC_CBDC_BRIDGE",
        "clearing_house": "example_node",
        "amount_usd_equiv": 5_000_000.00,
    }
    print(
        json.dumps(
            CurrencyEnvelopeSimulator().simulate(example_transaction), indent=2
        )
    )