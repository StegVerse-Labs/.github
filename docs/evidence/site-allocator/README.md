# Site native allocator review

Discharge is a filed receipt in the coordination folder; an in-chat summary discharges nothing.

This proposal adds three non-queued catalog rows for existing G435 goals. It creates no new canonical goal, runtime request, reservation, admission, claim, fence or policy. Branch names are review candidates. Recheck the IDs and current owner scope before adoption.

| Catalog candidate | Existing goal | Original custody reference |
| --- | --- | --- |
| TASK-2026-0017 | SITE-SOCIAL-PRESENCE-BOOTSTRAP-REMEDIATION-001 | INTR-MAT-3c244a8672c45815167048b1 |
| TASK-2026-0018 | SITE-MAIN-MERGE-GATE-ENFORCEMENT-001 | INTR-MAT-e4859152588201a8a312f2fa |
| TASK-2026-0019 | SITE-RECHECK-CLAIM-COSV-REMEDIATION-001 | [Parent disposition pending](https://github.com/StegVerse-Labs/.github/issues/3632) |

Run `python3 -I docs/evidence/site-allocator/preflight.py` in this checkout before admission. It checks the proposed state and intentionally stops if the catalog, goal binding, receipt state or consumer changes. It uses the repository validator, catalog checks and allocator eligibility function. No live allocation runs.

## Owner sequence

1. Reconcile prior consumption with the original custody owner at [#3451](https://github.com/StegVerse-Labs/.github/issues/3451#issuecomment-8077499247). Require verified TV/TVC origin, bilateral emission and authentic admission for each goal. Keep the superseded parent draft inactive.
2. Independently ratify the exact Site branch and affected paths through [P4](https://github.com/StegVerse-org/.github/issues/166#issuecomment-8069130364). The six social files exclude the separately evidenced #1713 release, new claim fragment and both COSV projections. Reconcile those separately before combined integration. The administrative scope excludes source changes. Neither item covers Step 1B. Obtain its RTG and orchestration scope separately.
3. Only after owner admission and collision review may the owner queue the corresponding row. Keep both text specimens outside runtime paths until then. Refresh the catalog floor if the scope changes. For each admitted target, check the active consumer routing table and capture PR dry-run evidence before dispatch. The writer watches request paths, while the dry run watches consumer changes. A filename match alone cannot establish consumption. With the explicit selector from [#3652](https://github.com/StegVerse-Labs/.github/pull/3652), keep targeted routes separate from the legacy list. The preflight requires an exact route identity and TARGET_TASK_NOT_QUEUED for a recognized proposed task. An unlisted fixture must return NO_REQUEST. Never auto-enumerate unrelated requests. Account for the existing untargeted ranked allocator before enabling any row.
4. Require a real organization grant for the same task and scope, read it back and project via scripts/worker_claim_grant_projection_transition.py and scripts/project_worker_claim_into_canonical_task.py. Check the live fence and collisions again. A catalog floor only checks source freshness.
5. For [#3638](https://github.com/StegVerse-Labs/.github/issues/3638#issuecomment-8077944968), require separate administrative authorization and unique trusted contexts. Confirm denial of missing, failed, stale, skipped and ambiguous results. For [#3632](https://github.com/StegVerse-Labs/.github/issues/3632#issuecomment-8078026104), verify the exact PR head and current base, protected merge and current-main Bootstrap. Maintain source handoffs and release only on independent evidence.

## Proposed parent maintenance catalog binding (owner review only)

The provisional `TASK-2026-0019` references the existing sealed `SITE-RECHECK-CLAIM-COSV-REMEDIATION-001` record at G435. This is a proposed source identity, not a reservation, request, claim or grant. Its two exclusive paths are the existing domain claim fragment and COSV adoption handoff. The README is an intentionally shared implementation/maintenance surface already present in TASK-2026-0017; a second exclusive README scope conflicts. Do not infer shared-path coverage or approve a combined branch from non-overlapping catalog paths. The three new claim/projection paths still require explicit owner coverage based on the real claim, never the specimen filename.

Run `python3 -I docs/evidence/site-allocator/parent_preflight.py` for bounded parent/child scope and collision checks. Do not queue this row, add a request, resurrect the superseded parent request-only draft, or reuse the child's materialization. The existing owner must determine whether the already-evidenced native terminalization-only route suffices for parent maintenance or whether separate real parent admission/grant is required for the combined PR; return the native disposition using the existing #3632/#3451 intake. Independently ratify the actual single Site branch claim and all eleven paths on P4. Recheck candidate number, source floor, scope, and current generation before any adoption. No scope extension to TASK-2026-0018, RTG or merge controls.

## Combined branch review

The [independent review request](https://github.com/StegVerse-org/.github/issues/166#issuecomment-8078527705) covers eleven paths. The parent preflight checks the common branch and lists the three paths that neither proposed scope covers. The filename of the new claim is provisional. Recompute this comparison against the ratified claim before use. The scope check also rejects a changed branch, a duplicate path or a request for direct push. The administrative row cannot substitute for either Site task.


## Source-only targeted allocator correction — 2026-12-26 CST

The proposed parent catalog route is now represented in the selector as
`org-claim-allocator-site-recheck-001.json` / candidate routing label
`RESIDENT-EXEC-ORG-CLAIM-ALLOCATOR-SITE-RECHECK-001`, for provisional TASK-2026-0019.
The label and path are source declarations, not an actual owner-issued request,
origin, admission, or authorized claim filename. No request file is added;
both TASK-2026-0017 and TASK-2026-0019 remain proposed. The separate
TASK-2026-0018 record remains untouched.

Before either remediation route can be selected, the existing allocator must
observe a queued source catalog and the actual canonical task's matching
aggregate/shard ingress projection. The child must bind the original
INTR-MAT-3c244a8672c45815167048b1 and canonical request/payload hashes; the
parent must not reuse those. These source checks are consistency gates only;
native TV/TVC origin/emission, admission and consumption authentication,
current WorkerCoordinator lease/fence, and independent P4 ratification are
separate and remain required. Do not construct an admission projection from
this document or a test fixture.

The existing writer's targeted retry accepts `request_path`, the SHA-256 of
the exact committed raw bytes in `request_sha256`, and the exact
`target_task_id`. All three are required for a targeted retry. The writer
checks the live main head before selecting and again before consuming.
A dispatch with all three inputs blank retains the legacy selection.
Reconcile native prior consumption and concurrent scope and lease activity
before any actual retry. The existing prior-grant and scope replay checks
still apply.

Review tests: `python -m unittest discover -s tests -p test_site_request_selection.py -v`.
Existing reviewed archive, actual eleven-path P4 coverage, and Site #1760
execution gates remain unchanged. No application changes, registry transition,
new intake or production invocation.

## Enforcement original-ingress binding

The existing TASK-2026-0018 route joins the same matching, unclaimed canonical ingress projection check as TASK-2026-0017 and TASK-2026-0019. Its original request/payload canonical hashes (not the raw file checksums) and materialization are pinned from [the original #3638 intake](https://github.com/StegVerse-Labs/.github/issues/3638#issuecomment-8056902478). Parent maintenance refuses any reuse of either held original ingress identity. The exact-byte retry, legacy blank dispatch, Gallery check and scope boundaries remain unchanged. No native request, receipt, queue, grant, or administrative operation is created by these checks.
