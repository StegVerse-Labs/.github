#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CENSUS = ROOT / "control" / "quantum-wallet-signature-census.json"

REQUIRED = {
    "STEGFIN-EIP1193-USER-WALLET-HANDOFF",
    "STEGID-DEVICE-WALLET-CAPABILITY",
}
BASE_ENUMERATED_PATHS_RESOLVED = "BASE_ENUMERATED_PATHS_QUANTUM_VULNERABLE_CHAIN_CONSTRAINED"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def validate() -> dict:
    census = json.loads(CENSUS.read_text(encoding="utf-8"))
    require(census["schema"] == "stegverse.quantum-wallet-signature-census/v1", "invalid schema")
    require(census["goal_id"] == "QUANTUM-RESILIENCE-001", "invalid goal_id")
    require(census["issue"] == "StegVerse-Labs/.github#1013", "invalid issue")
    require(census["wallet_signing_authority"] == "USER_ONLY", "invalid wallet_signing_authority")
    require(census["wallet_broadcast_authority"] == "USER_ONLY", "invalid wallet_broadcast_authority")
    require(census["wallet_key_export_authority"] == "NONE", "invalid wallet_key_export_authority")
    require(census["credential_authority"] == "TV/TVC", "invalid credential_authority")
    require(census["authority_effect"] == "NONE_CENSUS_ONLY", "invalid authority_effect")
    require(census["pqc_deployment_claim"] is False, "invalid pqc_deployment_claim")
    require(census["quantum_safe_claim"] is False, "invalid quantum_safe_claim")

    by_id = {}
    for row in census["surfaces"]:
        surface_id = row["id"]
        require(surface_id not in by_id, f"duplicate surface id: {surface_id}")
        by_id[surface_id] = row
        for field in (
            "stegverse_signs",
            "stegverse_broadcasts_automatically",
            "private_key_exported_to_stegverse",
            "seed_exported_to_stegverse",
        ):
            require(row[field] is False, f"{surface_id}: invalid {field}")
        require(surface_id in REQUIRED, f"unknown surface id: {surface_id}")
    require(REQUIRED <= set(by_id), "missing required surface")

    wallet = by_id["STEGFIN-EIP1193-USER-WALLET-HANDOFF"]
    require(wallet["signer_execution_location"] == "EXTERNAL_INJECTED_EIP1193_WALLET_PROVIDER", "invalid wallet signer_execution_location")
    require(wallet["signature_algorithm"] == "NOT_ESTABLISHED_BY_STEGVERSE_SOURCE", "invalid wallet signature_algorithm")
    require(
        wallet["quantum_state"] in {"QUANTUM_SAFETY_UNKNOWN", BASE_ENUMERATED_PATHS_RESOLVED},
        "invalid wallet quantum_state",
    )
    if wallet["quantum_state"] == BASE_ENUMERATED_PATHS_RESOLVED:
        finding = wallet["base_finding"]
        require(finding["chain_id"] == "0x2105", "invalid Base finding chain_id")
        require(finding["scope"] == "ENUMERATED_PATHS_ONLY", "invalid Base finding scope")
        for field in ("finding", "signer_paths", "eoa_public_key_exposure", "erc1271_scope", "migration_lever"):
            require(bool(finding[field]), f"missing Base finding {field}")

    capability = by_id["STEGID-DEVICE-WALLET-CAPABILITY"]
    require(capability["signer_execution_location"] == "NO_SIGNING_PERFORMED_BY_CAPABILITY_DECISION", "invalid capability signer_execution_location")

    refs = census["observed_non_authoritative_references"]
    require(any(row["reference"] == "ecdsa_secp256k1" for row in refs), "missing ecdsa_secp256k1 reference")
    require(all("NOT_PROOF" in row["classification"] or "NOT_RUNTIME_PROOF" in row["classification"] for row in refs), "invalid reference classification")
    require(bool(census["residual_unresolved_scope"]), "missing residual_unresolved_scope")

    return {
        "status": "PASS_QUANTUM_WALLET_SIGNATURE_CENSUS",
        "goal_id": census["goal_id"],
        "surface_count": len(census["surfaces"]),
        "wallet_signing_authority": census["wallet_signing_authority"],
        "wallet_broadcast_authority": census["wallet_broadcast_authority"],
        "quantum_safe_claim": False,
        "pqc_deployment_claim": False,
        "authority_effect": census["authority_effect"],
    }


if __name__ == "__main__":
    print(json.dumps(validate(), sort_keys=True))
