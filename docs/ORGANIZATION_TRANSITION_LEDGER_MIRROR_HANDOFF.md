# Organization Transition Ledger Mirror Handoff

Organization: `StegVerse-Labs`

Every state transition that occurs within the organization emits an organization-level receipt. Repository transitions remain owned and replayable in their originating repositories and retain their exact repository receipt linkage; canonical governed transitions that are not repository transitions are hash-bound directly as their own source transition and are not relabeled as repository transitions.

Contract: `.stegverse/transition-ledger/org-contract.json`  
Recorder/rollup: `resident-runtime/aggregate_repo_transition.py`

The organization ledger accepts:
- `stegverse.repo-transition-receipt/v1`
- `stegverse.canonical-state-transition-receipt/v1`

Both produce the existing `stegverse.organization-transition-receipt/v1` append-only/hash-linked chain. The receipt preserves the exact source receipt schema, source transition digest, transition identity, and previous organization receipt hash. Repository-specific fields remain populated only when the source really is a repository transition.

Under `ORGANIZATION-ROLE-RUNTIME-REALITY-DEPLOYMENT-001` the organization is the `runtime_reality_authority`, and this ledger root — under the organization ledger lock, written by manifest-directed append — is its locus. A transition within the organization is real when it is appended here.

`master-records` is the recorder of released organization batch receipts: it takes batches this organization has independently verified and released, for durable cross-organization custody and complex reconstruction. It is not a gate on this organization's runtime reality and is never awaited. An unavailable recorder yields `DURABLE_QUEUE_OR_EVENT_EPHEMERAL_MATERIALIZATION` with `always_on_receiver_required: false`; it does not downgrade an appended organization transition. Canonical state-transition custody still records and verifies this organization receipt before attempting the Master Records lane, and a Master Records organization record remains its own evidence class that organization recording never implies. Organization replay remains independent of ecosystem replay. Recording creates no transition, execution, credential, routing, publication, or governance authority.

See `docs/ORGANIZATION_ROLE_RUNTIME_REALITY_DEPLOYMENT.md`.

Only the organization receipt and evidence required for ecosystem reconstruction propagate upward. Absence of retained runtime receipts remains UNKNOWN until authentic runtime evidence establishes the state.

### Registration conformance receipt for #3662

[TVC #580](https://github.com/StegVerse-Labs/TVC/pull/580) pins the single-task fixture at `ce06df766e2e4d6dbc76ad50b4952c7004c0b3e8`. The [main-push producer](https://github.com/StegVerse-Labs/TVC/actions/runs/52409217910/job/162116781008) passed 28 tests without skips. The request carries the unmodified receipt `adb402d04f95c9dd651b7993b4f5a28b70093b4f62d5c11ed606362847ea30b6`. Confirm its source and organization transition on the published ledger before using it. Registration changes require a fresh ratchet run on each rebased branch.

### Site authorization conformance evidence for #3665

[TVC #581 main push](https://github.com/StegVerse-Labs/TVC/actions/runs/52410240149/job/162120214777) tested Labs `084444c54e2c7a51b6fed06a66d09e90f96ef47c` with the isolated #3662 fixture. All 28 tests passed without skips. The writer request carries the original sealed receipt `sha256:a0a9462d9cefe7989fa55031bb1446476373fe64b159b07ad37709e454f1218d`. Preserve #3666's separate registration receipt on the ledger first. Require hosted writer readback and matching consumer output before crediting conformance. No custody, claim, fence, P4 decision or release follows from this evidence.
