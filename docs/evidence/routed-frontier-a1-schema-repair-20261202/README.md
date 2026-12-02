# Routed Frontier A-1 — exact schema repair candidates

Original source: ROUTED_FRONTIER_01, Ecosystem KV Drive `16ONYIBtMAmJPXLfdUQGs5nemteQk8zPn`, unit A-1, refreshed by ClaudeCode KV1031 (`1oaZWHzUwcgJUmd5qvS3IUhW0m5kVqrZX`). Source failure run 46453107822 / job141968669390. Reader #3477/7359418097; one source-repair claim #3477/7359426007. Native task identities/COSVs remain unadmitted; no execution authority is acquired from this package.

Base: main `14faacf5793e541d9b07c6d3650848ac88a26be8`, G354/150. This package changes evidence and handoff projections only. It does not change the live registration requests or derived Registry state. Each schema-only candidate changes exactly `sealed_scope.schema` to `stegverse.goal-scope-seal/v1`. The record, sealed scope and scope digest remain exactly equal to the original. Current-generation candidates also set the observed generation to the actually read G354.

| Original request | Schema-only result | Current-predecessor result |
| --- | --- | --- |
| kv-workspace-app-android-001 | Original schema error cleared; stale G353 observation refused | Plan ALLOW, collision check-in ALLOW, proposed successor G355 only |
| prerelease-provisional-packages-001 | Original schema error cleared; stale G353 observation refused | Plan ALLOW, collision check-in ALLOW, proposed successor G355 only |
| kv-workspace-app-testflight-001-gen02 | Unsupported REFINEMENT remains a schema error | Both supported-mode diagnostic hypotheses refuse; no mode selected |

Both ALLOW results independently use the same actual G354. They cannot be applied as two simultaneous G355 successors. Existing Registry owner must select/refresh/derive/apply/verify one registration at a time against the actual adopted predecessor. The package neither allocates the displayed planned COSV nor reserves a generation.

## TestFlight is an identity/scope operation decision

The current schema supports only `NEW_IDENTITY` and `EXISTING_IDENTITY`; it has no `REFINEMENT` registration operation. The TestFlight identity has neither an aggregate row nor a canonical shard/seal on the read predecessor. The unchanged GEN02 source names a prior scope via `supersedes_scope_digest`.

- Diagnostic NEW_IDENTITY (schema and G354 corrected, scope unchanged): `GOAL_SCOPE_SUPERSEDE_ON_NEW_IDENTITY` / failed predicate `GOAL_SCOPE_SEALED`.
- Diagnostic EXISTING_IDENTITY: `EXISTING_IDENTITY_NOT_ADMISSIBLE`; the required canonical shard is absent.

These files are diagnostics, not alternative approved requests. Do not select an enum just to make schema validation pass, clear the predecessor digest silently, change the scope, or synthesize the missing shard. Existing source/Registry owner must reconcile the initial registration versus a scope-successor operation through the existing contracts and authorize the appropriate initial seal or canonical predecessor/supersede instrument.

The source's old owner-redeposit prerequisite is historical: Muse settlement #3477/7314222107 withdrew the TestFlight owner act, and successful build/upload receipts are retained on the existing WorkSpace source. Do not request another credential deposit or repeat an already successful upload on the strength of this old scope text. An owner-directed scope correction must consume those actual receipts before resealing.

## Reproduction and validation

Run `python docs/evidence/routed-frontier-a1-schema-repair-20261202/reproduce.py` from the repository. It uses the pinned predecessor's native planner in PLAN mode only; no apply/verify consequence, dispatch, ledger, platform, vault or runtime operation. It checks record/scope/digest conservation and fingerprints all canonical aggregate/shard/vector/index/seal inputs before and after. `plan-dispositions.json` retains exact native receipts; `MANIFEST.json` pins all seven candidate files. Both supported TestFlight hypotheses conform to the request schema before their semantic refusal.

All 130 existing tests in the registration workflow's seven modules pass locally. No new tests, source/runtime patch, dependency or authority are introduced. Exact published-head CI remains separate. A green documentation PR is not the A-1 discharge: the original manifest workflow verifies all five derived outputs against the live predecessor. Existing owner adoption and the actual registration-workflow result remain required.

Remaining six-field owner return:

- failure_code: A1_SCHEMA_CANDIDATES_READY_TESTFLIGHT_IDENTITY_SCOPE_OPERATION_UNRESOLVED
- failed_predicate: a supported TestFlight registration/scope operation follows an authentic predecessor and all three registrations are owner-derived, adopted and verified against actual sequential generations
- required_evidence_or_repair: consume these exact repaired candidates; owner resolves TestFlight initial seal versus canonical predecessor/supersede operation, consumes withdrawn owner-act evidence, and applies each eligible request sequentially through the native transition; retain the actual workflow run
- retry_entrypoint: existing #3195 and ROUTED_FRONTIER_01 A-1; `scripts/canonical_task_registration_transition.py plan/apply/verify`; TestFlight existing source handoff
- owning_existing_goal: STEGVERSE-CANONICAL-WORK-COORDINATION-001 registration contract; proposed product task identities are not borrowed execution claims
- next_attempt: actual source/Registry owner decision and current-generation adoption, not another schema audit or replay of run46453107822 against its old source

Parent and Socials 20/20 caps, all four actionable watches and existing ownership boundaries are preserved. Manual Work: None.
