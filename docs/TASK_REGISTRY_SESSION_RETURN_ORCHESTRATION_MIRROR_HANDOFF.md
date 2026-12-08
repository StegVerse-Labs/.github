Discharge is a filed receipt in the coordination folder; an in-chat summary discharges nothing.
Author append by CODEX, 2026-12-08, at first touch under Amendment04 F-3; historical handoff bytes preserved below.

# Task Registry Session Return Orchestration Mirror Handoff

Goal Task ID: `TASK-REGISTRY-SESSION-RETURN-ORCHESTRATION-001`
Parent: `TASK-REGISTRY-CHECKIN-EVENT-HISTORY-001`
Canonical issue: `StegVerse-Labs/.github#1411`
Implementation PR: `StegVerse-Labs/.github#1412`
Merge commit: `bba6467fd324ba0b97ec759c76b65bb9a73ef2fa`
Status: `ACTIVE / CHECKED_OUT / SESSION-CLOSE COORDINATOR MERGED_VALIDATED / FOOTER-HANDOFF RETURN RECEIPT GATE MERGED_VALIDATED`

## Objective
Bind normal voluntary session close to the merged Task Registry RETURNED/CHECK_OUT ledger so handoff/footer completion cannot silently relinquish work outside the anti-collision history.

## Merged implementation
- `scripts/materialize_task_session_close.py`
- `data/task-session-close-orchestration-contract.json`
- `tests/test_task_registry_session_close_orchestration.py`
- `data/canonical-task-records/TASK-REGISTRY-SESSION-RETURN-ORCHESTRATION-001.json`

The coordinator validates the exact Task Registry disposition, exact task identity, and `authority_effect=NONE`, delegates to the merged `record_task_registry_session_return.py`, requires the returned canonical `event_sha256`, and only then emits `stegverse.task-session-close/v1` with `footer_handoff_emission_admissible=true` and `required_pre_footer_return_event_sha256`.

The child orchestration contract is anchored to `data/task-coordination-policy.json#session_close_contract`. Its ordering requires canonical continuity materialization, exact disposition validation, hash-linked return append, return-event hash verification, and only then footer/handoff emission. Failed return recording blocks session-close/footer admission. No second collision engine is introduced.

## Validation and merge evidence
PR #1412 merged on 2026-09-11 as `bba6467fd324ba0b97ec759c76b65bb9a73ef2fa`. Final exact-head validation passed the deterministic repository suite, organization-control lane, and Heartbeat validation before merge.

The previous handoff wording that exact-head validation and merge were still pending was stale and is superseded by this merged state.

## Authority
Task/session close evidence is coordination only. WorkerCoordinator remains claim/fence authority; Interlock/InTr remains transition authority; TV/TVC remains credential authority; Organization owns runtime/observed reality; Master Records is limited to organization records and reconstruction.; HB remains observability only; GitHub runtime authority remains NONE.

## Remaining
1. preserve this merged session-close coordinator as the sole footer/handoff return gate;
2. project it into future product-specific UI/session emitters only by reuse, without changing ledger/evaluator semantics;
3. continue sovereign KV event-history custody through `TASK-REGISTRY-SOVEREIGN-KV-EVENT-CUSTODY-001` rather than creating another session-return mechanism.

## Manual work
None.


## 2026-12-08 — existing owner-return cycle, CODEX S13 source preflight

The original REGISTRY-RECORD-REISSUE-001 self-registration candidate was already prepared and returned to this owner by CODEX P12 (#1411 comment 7528974594). The candidate and its sealed scope were not rebuilt or changed by this follow-through.

At immutable source `26b2f3b3911e845b5cae8b4abd40d437fc476347` (G413, 208 tasks), the existing source-only collision preflight returned the following graph. This is local source validation, using the existing `check_registry_collision_checkin.evaluate` and unmodified evaluator, with no session ID and an absent temporary event ledger. It is not an authentic AI session admission or a GitHub Actions execution receipt.

| Task | Disposition | Hard owners returned |
|---|---|---|
| TASK-REGISTRY-SESSION-RETURN-ORCHESTRATION-001 | STOP_COLLISION | TASK-REGISTRY-SOVEREIGN-KV-EVENT-CUSTODY-001; TASK-REGISTRY-CHECKIN-EVENT-HISTORY-001 |
| TASK-REGISTRY-SOVEREIGN-KV-EVENT-CUSTODY-001 | STOP_COLLISION | TASK-REGISTRY-SESSION-RETURN-ORCHESTRATION-001; CANONICAL-WORK-EXACT-INVOCATION-EVIDENCE-RECONCILIATION-001 |
| TASK-REGISTRY-CHECKIN-EVENT-HISTORY-001 | STOP_COLLISION | TASK-REGISTRY-SESSION-RETURN-ORCHESTRATION-001 |
| CANONICAL-WORK-EXACT-INVOCATION-EVIDENCE-RECONCILIATION-001 | STOP_NOT_REGISTERED | None; END_OR_REGISTER_BEFORE_MUTATION |

The first three registered records are ACTIVE/CHECKED_OUT and form a strongly connected return component. The fourth is a held shard omitted from the aggregate; the existing evaluator protects its scope, while its own re-entry cannot resolve an aggregate identity. All four raw results and five edges are retained in the proof. No ledger file was created and no canonical row or claim was mutated.

The closed implementation issues #1411, #1387 and #1423 do not establish current task/session return or runtime completion. In particular, custody's own handoff still requires `AUTHENTIC_ADMITTED_PROVIDER_WRITE_AND_EXACT_EVENT_HASH_READBACK_FROM_SOVEREIGN_KV`. Legacy CURRENT_SESSION fields do not identify a new caller or authorize it to release another session's responsibility.

Exact next condition, filed under the existing owners:

- **failure_code:** RETURNED_OWNER_GRAPH_HAS_NO_ADMISSIBLE_EXIT
- **failed_predicate:** The three registered owners reciprocally return STOP_COLLISION, and the held-shard branch returns STOP_NOT_REGISTERED; no governing per-record state resolution or actual task/session return receipt was established by this source trace.
- **required_evidence_or_repair:** Existing registry/session-return/custody owners jointly reconcile held state and actual source responsibility against retained evidence, file the governing per-owner continuation or release disposition, and reconcile the fourth shard through its original parent/registration owner. Use the existing check-in/RETURNED/custody mechanisms where applicable. Preserve all guards, holds and historical evidence; implementation issue closure alone is insufficient.
- **retry_entrypoint:** Existing #1411 intake 7528974594 and S13 update 7534020828; #1387 update 7534021171; #1423 update 7534021520; original queue `11BFmonVppGY3CQO9hIEovHxFiTDNNcwJ` and unchanged P12 candidate bundle `1_bVrcB24zNtBA0RPWACaem_ZTtcEkdES`.
- **owning_existing_goal:** TASK-REGISTRY-SESSION-RETURN-ORCHESTRATION-001 with the existing history/custody owners and original held-shard identity. The dependent REGISTRY-RECORD-REISSUE-001 remains an unapplied source request; this append creates no Goal.
- **next_attempt:** Consume the concrete graph, obtain the governing per-record resolution, then re-evaluate exact owners and re-plan the unchanged source request at the then-current generation. Do not repeat blind owner hopping, narrow its sealed scope, delete held shards, forge a return hash, or change the collision engine to clear this condition.

The existing AI ingress policy separately permits exact-generation source reconciliation, owner coordination, source-only tests and PR proposals. The authentic-origin refusal applies when an actual AI-session lifecycle admission/return is requested; it is not a prohibition of those source-only activities. Conversely, source validation does not supply authentic origin, WorkerCoordinator authority, Interlock/InTr admission or a native RETURNED event.

Proof: Ecosystem coordination file `1R2v3fkBsnDFHWVLr93iNNgxLnUH4Ud_o`, `CODEX_S13_OWNER_RETURN_RECONCILIATION.zip`, 31,010 bytes, SHA256 `454484a8734d6ca8e5e010900554d94bf71f402fc931d931b8eca88275fb5af4`; whole raw ZIP readback EXACT and all six payload hashes MATCH. It contains the 162,270-byte full trace, summary, source pins, reproducer, repair request and actual test results. The six existing `test_component010_unattested_origin_refusal` cases passed using Python unittest; pytest-style recent-event integration tests were not run because pytest is absent locally. No new test framework or dependency was installed.

The owner state above remains unchanged. This documentation append and first-touch filing term do not confer admission, release a claim, register the source request, waive a predicate or establish runtime completion. Current cycle close, claim settlement and further owner returns resolve through the registry's live pairing surface and central continuation record. Manual Work: None.
