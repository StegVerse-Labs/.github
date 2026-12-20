# SV011 GB1 / GB2 registration repair candidates

Source pin: StegVerse-Labs/.github@66f16a812402a52e89dcfa07bae0edb92fec7cbe.
Registry: generation 353, 149 tasks. Source failure: run 46285606250, job 141417414929.
Owner entrypoint: https://github.com/StegVerse-Labs/.github/issues/3195

These are non-authorizing candidates. The live registration requests and Registry are not changed by this evidence package.

For each candidate, the sole semantic change is sealed_scope.schema from stegverse.dual-scope-seal/v1 to stegverse.goal-scope-seal/v1. The record, vector metrics, scope and scope_digest are unchanged. Both candidates pass the repository request schema, record schema and validate_sealed_scope. The unchanged production planner then returns REGISTRATION_PARENT_NOT_REGISTERED for both parent_task_id and root_correlation_id: SV011-GENERATION-BUILD-001 is absent from the complete G353 aggregate and its shard returns 404. No apply was executed; no registration, claim, fence, activation or production discharge is established.

The original and corrected planner receipts and validation.json retain the exact observations. Reproduce from the repository root at the source pin with:

    python docs/evidence/sv011-gb-registration-repair-20261129/reproduce.py

Required owner continuation:
1. Resolve the intended parent identity through the existing Registry registration process, or bind the existing requests to an authenticated existing parent. Do not silently remove or invent lineage.
2. Refresh observed_registry_generation from the resulting live predecessor, rerun collision analysis and plan, then apply/verify each request sequentially through the native transition. Each successful registration changes the generation; the second request must use its actual predecessor.
3. Retain derived Registry/record/vector/index/seal bytes together and independent readback. Add each task's applicable canonical mirror handoff before implementation.
4. Obtain authentic WorkerCoordinator claim/fence and capability activation proofs as required by the admitted work. Candidate schema success is not activation evidence.

GB3 remains separately returned at KV__961 (Drive 1ioswo-frpv6O1uHxasP6R5q1ZVHj3TBp): the original manifest has no source_hashes over consumed AE/RTG/GTG/TT/STCM sources. No corrected GB3 release was found in the scoped current search. Source-owner refiling and non-author readback remain required.

SOCIAL-POSTING-001 remains PROPOSED, COSV 10100000110000, completion false/false, native claim/fence null, and prompt cap 20/20 preserved. No rollover activation is asserted: live lane registry still resolves CODEX home #3471 and pairing #3472, both capped at 2500. Prepared successors are unused. All four actionable watches are untouched.
