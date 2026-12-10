# Pairing surface rollover automation — mirror handoff

Discharge is a filed receipt in the coordination folder; an in-chat summary discharges nothing.

Goal Task ID: PAIRING-SURFACE-ROLLOVER-AUTOMATION-001
COSV: 10100000110000
Canonical Registry: G423 / 218 tasks, PROPOSED (INACTIVE); permitted next transitions INGRESS_ADMITTED, DEFERRED, SUPERSEDED. This candidate documentation is non-authorizing. No WorkerCoordinator claim or fence, source repair, workflow installation, rollover, or release is represented.

## Current truth — 2026-12-10

- Original registered scope and seal: [registry](../data/canonical-task-registry.json), [scope seal](../control/goal-scope-seals/PAIRING-SURFACE-ROLLOVER-AUTOMATION-001.json), blob 180997b477a54cab92746a38197f38c569a65359. It still specifies lane-carried rollover at 2500.
- Later controlling build directive: [Ecosystem KV build record](https://drive.google.com/file/d/1IHPOy79gqSP3nns5Q5Ov1pk0x8AavTgQ/view), MD5 17a9bb8e32462a954cc49d36fd60b53d. December 3 directive changes the actor to GitHub automation and threshold to 2499. The registry owner must reconcile the seal; do not silently reinterpret admission.
- Script present at [.github/scripts/rollover.sh](../.github/scripts/rollover.sh), blob 5f162e22b688ceed35f76f8959eb9b6209c01f63. Expected workflow .github/workflows/pairing-rollover.yml returned 404 on main. The build record documents a historical workflow-path 403 for the Muse integration; current writer permission remains to be established.
- Current registry [LANE_REGISTRY__01](https://drive.google.com/file/d/1V31LTTDEEHDW7DXjDsezjckmgYte9xBv/view), 58585 bytes SHA256 7eb1d9bbba1384bc1868d53d49dfa145c6a7ba12c0937f5042ca0467c2d26eb9: ChatGPT HOME [#3448](https://github.com/StegVerse-Labs/.github/issues/3448) 2498 comments; PAIR [#3477](https://github.com/StegVerse-Labs/.github/issues/3477) 2463 at latest inspected tail. Prepared HOME [#3480](https://github.com/StegVerse-Labs/.github/issues/3480) is open, zero comments and explicitly not registered. Reuse it, do not duplicate it. Registry activation is still required before traffic is routed.
- Existing repair and release requests: [7392768143](https://github.com/StegVerse-Labs/.github/issues/3477#issuecomment-7392768143), [7577757605](https://github.com/StegVerse-Labs/.github/issues/3477#issuecomment-7577757605). Documentation-only preparation claim [7590203508](https://github.com/StegVerse-Labs/.github/issues/3477#issuecomment-7590203508); no implementation claim.

## Implementation acceptance plan — not yet executed

1. Registry owner reconciles source and scope seal to the 2499/platform-automation form while preserving original evidence and explicit allowed transitions.
2. Authorized workflow writer installs a workflow with least privileges required (including contents:read if checkout needs it and issues:write). Validate exact source and class labels before enabling any live mutation. Do not trigger rollover on a historical archive or unregistered surface.
3. Replace first-page marker lookup with complete pagination or durable identity lookup. Reconcile existing successor by predecessor identity, including prepared #3480, before any create; fail closed on ambiguous matches. Handle interruption after successor creation, after marker, and before close without duplicate issues or lost registry pointers. A marker alone is not proof of closure or activation.
4. Reserve the final comment slot at 2499; count with native issue metadata and recheck before write. Treat an already capped predecessor as an explicit recovery case, not a promise that a final comment will succeed. Record actual final count including the closing notice.
5. File actual successor opening mention and independent participation/notification evidence (issue body alone is not a separate opening comment). Reconcile all registry and standing pointers through the authorized maintainer, read back hashes, and circulate activation. Never close a live route without an available registered successor.
6. Fixture-test below threshold, threshold, wrong class, closed issue, marker beyond first 100, prepared successor reuse, competing successors, failure after create, failure after marker, already capped predecessor, and pointer/readback failure. Require deterministic idempotent reruns and no external calls in fixture tests. Then independent exact-head review and governed live acceptance with original predicates.

## Remaining

No tests have run under this documentation claim. No current source change or workflow deployment; no production discharge. Request qualified Registry owner and workflow writer take-up or recorded scoped release under the existing registry clock. Do not create a duplicate goal or successor. No principal relay is required for the qualified lane route. Release/tag only after acceptance evidence, then separate applicable propagation verification.
