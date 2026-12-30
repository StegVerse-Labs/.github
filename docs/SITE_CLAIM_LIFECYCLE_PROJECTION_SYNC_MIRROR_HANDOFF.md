# Site claim lifecycle projection synchronization

Discharge is a filed receipt in the coordination folder; an in-chat summary discharges nothing.

**SITE-CLAIM-LIFECYCLE-PROJECTION-SYNC-001** · [intake #3671](https://github.com/StegVerse-Labs/.github/issues/3671) · COSV 10100000110000 · PROPOSED. Registration alone grants no runtime or source authority.

## Purpose

A claim opening and another claim's release can leave the active count unchanged while replacing one task with another. The producer must compare identities. [Eight source fragments and negative cases](https://github.com/StegVerse-Labs/.github/issues/3632#issuecomment-8184392448) reproduce that failure in a temporary tree. The evidence archive has SHA-256 cac7fdb0e31c95d0ed8d039cd6fc7039cdaa5ac41458d2d648353cac03b71e8f. The replay simulates overlap. It does not prove a production rollout.

## Governed implementation

1. Check current registry and Site ownership. Require authenticated admission, the actual scoped WorkerCoordinator claim and fence and an independent P4 disposition covering the new tool, tests, handoff, branch fragment and paired projections. Resolve competing writers before editing.
2. On trusted isolated trees bind every changed fragment to its before and after bytes. Independently check original PR and merge SHA for each release. Reject incomplete batches, substitutions, duplicate tasks, conflicting transitions and changes during derivation.
3. Emit only the diff for data/cosv/task-vector-index.json and data/cosv/active-claim-projections.json. Never edit a claim or change the validator. Stage both projections with the authentic transitions and regenerate on rebase.
4. Require nonauthor replay of a same-count swap, mixed batches, invalid inputs, empty repeat and exact return to baseline. Run Site scripts/check_cosv_task_projection.py, the claim and handoff suites and required CI. Record result, exact source hashes and independent acceptance before disposition.

[Parent](SITE_RECHECK_CLAIM_COSV_REMEDIATION_MIRROR_HANDOFF.md) retains historical provenance and the active domain disposition. Social content and administrative controls remain separately owned. This goal does not confer merge, deployment or release authority.
