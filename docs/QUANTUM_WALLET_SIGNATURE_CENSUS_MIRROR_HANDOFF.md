# Quantum Wallet / Transaction Signature Census Mirror Handoff

Repository: `StegVerse-Labs/.github`  
Parent: `QUANTUM-RESILIENCE-001` / `.github#1008`  
Issue: `#1013`  
Subgoal: `QUANTUM-WALLET-SIGNATURE-CENSUS-001`  
State: `PARTIAL_SOURCE_CENSUS_BUILT / ACTIVE_SIGNER_ALGORITHM_AND_CHAIN_CONSTRAINTS_REQUIRED`

## Current bounded wallet-census reconciliation — 2026-12-21 (CODEX-R025)

Discharge is a filed receipt in the coordination folder; an in-chat summary discharges nothing.

PR [#3590](https://github.com/StegVerse-Labs/.github/pull/3590) merged at [34bb4175073ba6444f97514ec40ac95ddd6849a6](https://github.com/StegVerse-Labs/.github/commit/34bb4175073ba6444f97514ec40ac95ddd6849a6). The [executed determination](https://github.com/StegVerse-Labs/.github/issues/3589#issuecomment-7921734538) and [merge receipt](https://github.com/StegVerse-Labs/.github/issues/3589#issuecomment-7921747334) record 22/22 expected ordinary and optimized Python outcomes. Examiner: Jordan Ephraim (Komarapu Jordan Ephraim; QuantumShield, AgentCrypt), anchor sequence 305. The canonical wallet census is `control/quantum-wallet-signature-census.json` (merged blob `4962d603c670ec702a2e555ef88885e2d2b57ca0`); the validator blob is `178679961f22e53e12c891f73d148ab64dceb891`.

For the EIP-1193 Base path (`0x2105`), the accepted named state is `BASE_ENUMERATED_PATHS_QUANTUM_VULNERABLE_CHAIN_CONSTRAINED`, scoped to `ENUMERATED_PATHS_ONLY`. It covers the enumerated classical-curve paths (EOA secp256k1, USDC EIP-3009/EIP-712 paths, and passkey P-256); an EOA public key is recoverable from first signed use. ERC-1271 contracts define their own validity checks and may in principle verify non-elliptic schemes, so this is **not** a finding about every ERC-1271 contract. The migration lever for enumerated chain constraints is outside StegVerse. The actual algorithm/key type of each admitted external wallet provider and non-enumerated networks or paths, repository-controlled verification/projection, historical signatures and non-wallet receipts remain unresolved. Earlier general `PARTIAL_EXPLICIT / QUANTUM_SAFETY_UNKNOWN` inventory statements are retained as broad or historical grades, not as negation of this bounded successor finding.

The cure rejects corrupted signing authority even under `python3 -O`, duplicate IDs, unsafe or unknown extra surfaces, arbitrary resolved states, and missing or wrongly scoped Base findings; both old clean and transitioned clean censuses pass. USER_ONLY signing and broadcast, no key export, TV/TVC credential custody, and no quantum-safe or deployed-PQC claim remain binding. Issue #3589 is closed; parent census issue #1013 was observed closed at R025 entry, but neither issue status nor this document proves all remaining inventory or runtime predicates. No new hosted CI, provider exercise, release, independent verification of R025, or canonical registry transition is asserted. The parent remains PROPOSED at G430/227. R025 is author-side documentation only; independent review is owed.

## Purpose

Inventory wallet and transaction-signature primitives while preserving the existing authority rule that wallet signing and broadcast remain explicit `USER_ONLY` actions. The census must distinguish wallet-provider/chain cryptography from StegVerse-controlled verification, capability and projection surfaces.

## Canonical census

`control/quantum-wallet-signature-census.json`

Current source-evidenced surfaces:

1. `STEGFIN-EIP1193-USER-WALLET-HANDOFF`
   - explicit wallet review/sign/broadcast handoff;
   - signer lives in an external injected EIP-1193 wallet provider;
   - StegVerse does not receive private-key or seed material;
   - automatic signing/broadcast remain false;
   - current handoff requires Base `0x2105` for the governed path;
   - the actual signature algorithm/key type is not established by StegVerse source and therefore remains `QUANTUM_SAFETY_UNKNOWN`.

2. `STEGID-DEVICE-WALLET-CAPABILITY`
   - device-specific capability decision for OBSERVE/PREPARE/SIGN/BROADCAST eligibility;
   - capability decisions do not themselves sign or broadcast;
   - identity continuity and device admission do not grant wallet authority;
   - wallet key export authority remains `NONE`;
   - decision receipts use SHA-256 commitments according to the current StegID handoff.

Repository references to `ecdsa_secp256k1` in other contexts are explicitly non-authoritative for the active USER_ONLY wallet signer unless a current wallet/runtime handoff or observed wallet evidence binds that primitive to the actual signer.

## Validator

- `scripts/validate_quantum_wallet_signature_census.py`
- `tests/test_quantum_wallet_signature_census.py`

Validation requires:

- wallet signing authority `USER_ONLY`;
- wallet broadcast authority `USER_ONLY`;
- wallet key export authority `NONE`;
- TV/TVC credential authority;
- no PQ deployment or quantum-safe claim;
- the EIP-1193 wallet signer algorithm remains unknown unless separately evidenced;
- separate secp256k1/schema references cannot be promoted into active-wallet runtime evidence.

## Remaining inventory scope

- actual signature algorithm and key type used by each admitted external wallet provider;
- chain-level account/signature constraints for all supported networks;
- repository-controlled wallet verification/projection cryptography;
- transaction-signature historical verification and migration semantics;
- non-wallet receipt signatures that may reuse blockchain-style curves.

## Migration rule

A chain- or wallet-mandated classical signature primitive is a protocol constraint, not a reason to move signing authority into StegVerse. Any mitigation must preserve explicit USER_ONLY review/sign/broadcast and separate chain constraints from StegVerse-controlled cryptography, continuity and admissibility controls.

## Completion gate

Issue #1013 remains open until active wallet/transaction signature primitives and custody semantics are bounded with current evidence and every migration disposition preserves USER_ONLY signing/broadcast authority.
