# StegVerse WorkSpace Any-Device KV Surface Mirror Handoff

Updated: 2026-12-26

Goal Task ID: `STEGVERSE-WORKSPACE-ANY-DEVICE-KV-SURFACE-001`  
Handoff: `docs/STEGVERSE_WORKSPACE_ANY_DEVICE_KV_SURFACE_MIRROR_HANDOFF.md`  
Repository: `StegVerse-Labs/.github`  
COSV (task.v1, B=0): `10500000110000`. It is identical on the aggregate registry row, the canonical record, the task vector and the vector index (#3193, exact-head CI-validated).  
Coordination state: `PROPOSED`  
Checkout state: `UNCLAIMED`  
Authority effect: `NONE_COORDINATION_REGISTRATION_ONLY`

## SPPA ephemeral-storage remediation candidate — 2026-10-29

Source-only EC9 support for original-owner Q74-01 coordination on [#2810](https://github.com/StegVerse-Labs/.github/issues/2810). The SPPA consumer reuses the allocator's manifest-declared ephemeral-storage predicate; authorization separately verifies that the repository store shares the declared Organization Git directory and ref. Custody construction failures become the existing fail-closed P3 result. Storage eligibility grants no execution or promotion authority. Authenticating custody bases, claims, fences, InTr/TVC checks, and provider promotion are unchanged.

Validation on main `6b13c3a749b2940d6142644196a8302823c1f45a`: 41 tests and 3 subtests pass across SPPA authorization, dispatched consumption and six new storage-boundary cases. The new suite has two failures on unchanged main. Tests use temporary empty Git stores; no real ledger, receipt, deployment or Registry write occurs. Owner PR [#3290](https://github.com/StegVerse-Labs/.github/pull/3290) also edits the custody call: integration must retain its supplied-heartbeat-epoch checks. Compatibility validation on owner head `7fc75d01abdd6ec982b773a950b0e42d52a9a076`, retaining its heartbeat argument and checks: 45 tests and 3 subtests pass in the same three suites. This candidate is not merged or admitted runtime evidence. Q74-01 remains unresolved; Site #1633 stays draft/NOT_ALLOWED until original-owner custody, authenticated dependency reconciliation and promotion authority are observed.

## Current canonical truth

PR #2819 is merged as design-session capture only. This handoff applies only the owner decision that is sufficiently explicit and leaves unresolved items unresolved.

### BLK1 resolved — WorkSpace is the shell, KV pages remain canonical KV entry points

The canonical browser model is composition, not replacement:

- `workspace.html` is the persistent WorkSpace shell/chrome and tab host.
- `my-kv.html` remains the standalone MyKV entry point.
- OrgKV and Company-Employee-KV remain standalone KV entry points.
- A KV tab is a UI over admitted KV state, not a second browser-local authority.
- Cross-KV movement is a governed state transition, not shell-local copying.
- Capabilities common across KV switches belong to shell/chrome; KV-specific capabilities belong to the admitted tab projection.

This resolves `BLK1-CANONICAL-WORKSPACE-SURFACE-OWNER`.

## Registry-owner decisions recorded (2026-10-10)

Owner-approved decisions: [Registry #2796 comment 6094254732](https://github.com/StegVerse-Labs/.github/issues/2796#issuecomment-6094254732).

- **COSV:** `10500000110000`. Computed-vector consistency and exact-head validation passed in #3193 (`ee32d7c8`), which reconciled the stale aggregate row to the canonical record. The former values `10500000113000` (B=3) and `10500000114000` (B=4) were stale state vectors; the current value has B=0. COSV is not a unique identity.
- **BLK2:** retain existing governed SKAP ingress paths; WorkSpace is a unified non-authoritative UI.
- **BLK3:** retain existing authorized KnowledgeVault writer; do not create another authoritative writer.
- **BLK4:** distinguish StegVerse WorkSpace and Google Workspace by canonical task identity and non-overlapping write ownership.

These are **owner decisions**, not a successful governed task admission, WorkerCoordinator claim/fence, or runtime observation. Task remains `PROPOSED / UNCLAIMED` until canonical predicates pass.

## Previously unresolved decisions

PR #2819 did not resolve the following decisions; the owner subsequently approved all three in Registry #2796:

1. `BLK2-SKAP-INGRESS-CONSOLIDATION` — whether all sensitive ingress consolidates behind WorkSpace while preserving any required independent SKAP ingress.
2. `BLK3-WORKSPACE-KV-STORE-WRITER` — whether the WorkSpace KV store retains the current Google Drive writer path or gains a StegVerse-native writer.
3. `BLK4-WORKSPACE-NAME-COLLISION` — how the StegVerse WorkSpace surface is namespaced against Google Workspace external-collaboration work.

The goal remains `PROPOSED / UNCLAIMED` until Registry COSV/generation validation, authenticated admission and WorkerCoordinator ownership requirements are satisfied.

## Current-work reconciliation

PR #2819 predates or omits several live canonical facts that must govern continuation:

- No second user-operated device or continuously connected external machine is a prerequisite.
- Runtime evidence is produced by the original manifest-bound state transition and its authentic organization/Master Records evidence, not by device inventory.
- `STEGOS-DEVICE-KV-SKAP-ROUNDTRIP-001` remains the active Device/KV/SKAP runtime owner for the sovereign single-device lane.
- `SV-KV-AI-WORKERCOORDINATOR-ADMISSION-001` is adjacent to this goal because WorkSpace admitted write capabilities must not outrun the canonical KV/AI admission path.
- Task Registry state is coordination-only; WorkerCoordinator owns claim/fence, Interlock/InTr owns transition authority, KV/SKAP Vault owns user verification, TV/TVC owns credentials, and Master Records is limited to organization records and reconstruction.
- A failed or unavailable authenticated transition interface is not an indefinite blocker. An actually attempted transition must return ALLOW, DENY, or FAIL_CLOSED; when no authenticated attempt can be made, preserve UNKNOWN_NOT_AUTHENTICALLY_OBSERVED without inventing a transition.

## PR #2819 findings retained as source-gap evidence

The following remain useful source findings, but are not themselves runtime proof:

- transition receipts need sufficient manifest/handoff correlation to reconstruct endpoint-to-endpoint journeys;
- ingress-manifest attestation/freshness shapes remain a source-hardening concern unless superseded by later SDK source;
- KV/SKAP/Node endpoint receipt chains are a different axis from repository/organization/master-records ledger scope;
- the WorkSpace goal must depend on the canonical KV/AI admission chain rather than assuming writes are already admitted.

## Reconciliation and conformance (2026-10-14 to 2026-10-17)

- **Registry projections (#3193, `ee32d7c8`):** the aggregate row equals the canonical record, `source_state_vector_ref` is bound, and the vector-index `registry_ref` names `data/canonical-task-registry.json`. `audit_canonical_task_projections.py` reports no drift for this task.
- **Next transition (#3209, `3da74c74`):** every BLK2–BLK4 blocker carries a recorded owner decision. The allowed transition is now `PROPOSED_TO_ACTIVE_ON_AUTHENTICATED_ADMISSION_AND_WORKERCOORDINATOR_CLAIM_AND_FENCE`, replacing the stale `…_DECISION_OF_REMAINING_THREE_BLOCKERS`.
- **WU1-NO-BROWSER-LOCAL-ROOT-OF-TRUTH (#3209, Site#1604):**
  - The Organizational path reads no browser storage (Site W2). Its locked gate carries the six actionable fields.
  - The Personal path binds its KV query only to a device-local StegOS node registration or an admitted device-continuity recovery result. That precondition holds a registered exemption in `data/organization-role-exemption-register.json` (FAIL_CLOSED `DEVICE_INDEPENDENT_VERIFIED_USER_QUERY_PATH_NOT_SUPPLIED`, review 2026-11-17). The repair is a device-independent verified-user query path from continuity-vault-kit.
- **WorkSpace source conformance (Site#1581, #1586, #1587, #1589, #1592, #1602, #1603, #1604):**
  - receipt invariant: no ALLOW without a receipt;
  - destination existence, not liveness: single KV lookups, no polling;
  - every non-ALLOW outcome carries the six Organization Role item 5 fields.
- **Evidence class:** `SOURCE_IMPLEMENTED`, `MERGED`, `CI_VALIDATED` only. Nothing is runtime-observed.

## Canonical next actions

1. **Authenticated admission and the WorkerCoordinator claim and fence** move PROPOSED to ACTIVE (Site#1509 B2). Only the WorkerCoordinator issues `claim_ref` / `fence_ref`; this record is `projection_only`.
2. **WU1–WU5 assignment** after admission. WU1's Personal path follows the continuity-vault-kit device-independent query path named in its exemption.
3. **Keep the dependencies explicit:** `STEGOS-DEVICE-KV-SKAP-ROUNDTRIP-001`, `KV-BOUND-EPHEMERAL-BROWSER-PROJECTION-001`, `SS-KV-SKAP-SOCIAL-RELEASE-001`, `MYKV-PERSONAL-DATA-BACKUP-001`, `TASK-REGISTRY-SOVEREIGN-KV-EVENT-CUSTODY-001`, `SV-KV-AI-PERSISTENCE-001` and `SV-KV-AI-WORKERCOORDINATOR-ADMISSION-001`.
4. **Execute WorkSpace mutations** only through admitted manifest-directed transitions, and retain original organization/Master Records evidence.

Open items and their owners are recorded on Site#1509 (comments 6168883346 and 6234931876) and StegVerse-Labs/.github#3183.

## Non-claims

This handoff does not claim runtime execution, provider execution, WorkSpace deployment, InTr admission, a WorkerCoordinator claim, or completion of any WorkSpace evidence predicate. It does not claim a Master Records organization record either.

SPPA review follow-up: the six storage-boundary regressions now run with stdlib unittest, with a scoped loader override that restores the fixture-declared Git topology after the suite-wide POSIX default and is removed at cleanup. The existing generated test-set manifest includes the suite. All 45 SPPA tests pass without pytest; this is local source validation, not exact-head CI, custody evidence or promotion authority.

## Version 3 review package · 2026-12-22

KV-ASSISTANT-V3-REVIEWABLE-PACKAGE-001 under STEGVERSE-WORKSPACE-ANY-DEVICE-KV-SURFACE-001 · COSV 10500000110000. Registry status unchanged.

- Package at `docs/kv-assistant-v3/` with [run instructions](kv-assistant-v3/REVIEW.md) and [manifest](kv-assistant-v3/manifest.json).
- Manifest SHA-256 `809f370a0a9fbe8080bd0670b9b5b4213a9471f632087f314cca5f4efec89d2b`
- From the package directory run `node review.cjs --serve` and open the printed loopback URL. No ChatGPT access needed.
- Sites V3 source commit `9cb59c31c490ac12666f5bb069ebda8a4dfe192f`. All 12 tracked paths included. Two files have privacy substitutions documented with original hashes and byte offsets. Exact private strings and hosted archive equivalence cannot be verified from the public package.
- Original and supplemental Node suites passed. Browser checks C1–C5 passed with isolated test storage for name persistence, independent local activation, failed replay, project isolation and the 390 × 844 opening layout. Physical iOS and independent lane replay remain unverified.
- The reported anonymous response at https://stegverse-coordination-kv.fabulousbluff6.chatgpt.site is HTTP 401 “Sign in required”. This platform staging surface requires OpenAI credentials and is not a StegVerse face.
- Native AI inference, installation-package integration and authoritative StegOS capability activation remain outstanding. No release or authority change.

### Public review runtime · 2026-12-25

[StegVerse review](https://kv-review-v3.stegverse.org/) · [Runtime evidence and rebuild instructions](kv-assistant-v3-runtime/README.md) · [Ecosystem KV receipt](https://drive.google.com/file/d/1LzZC-0a9bLagQCUTRuEUNxdQcOOHg805/view)

Anonymous HTTP 200 for landing, app and replay. Manifest and all 16 payload files matched with credentials omitted. Browser checks C1–C5 passed. This isolated review has no resident access or production authority. Independent lane acceptance remains open.

### Non-author replay and production admission · 2026-12-26 UTC

[Muse's independent verdict](https://drive.google.com/file/d/15k4C4z5-GqhOsO573YLlpVn-jJg9O6wC/view) discharges KV-ASSISTANT-V3-REVIEWABLE-PACKAGE-001 at the reviewable-package grade. Muse fetched commit 8a901fd14cb886fbac199c23544c2cfa29fac2a2 without ChatGPT credentials on December 22 and matched the manifest and all 16 payload entries. Both Node suites and C1–C5 passed on loopback. This supersedes the earlier pending package replay. [ClaudeChat R69](https://github.com/StegVerse-Labs/.github/pull/3616#pullrequestreview-6472515125) was static only.

The December 25 public hostname has [author evidence](https://github.com/StegVerse-Labs/.github/issues/3507#issuecomment-8078726454). [Live non-author acceptance](https://github.com/StegVerse-Labs/.github/issues/3507#issuecomment-8082715384) is requested separately. Physical iOS remains untested. The hosted module regenerated with SHA-256 4654320d30e5b2ac8c3c63e3dd6b55d33501fba7c4a02368f15894ac6dd62f07.

G435 remains PROPOSED / UNCLAIMED. [WU1–WU3 intake](https://github.com/StegVerse-Labs/Site/issues/1509#issuecomment-8082721943) · [allocator routing](https://github.com/StegVerse-Labs/.github/issues/3183#issuecomment-8082726285) · [resident projection owner](https://github.com/StegVerse-Labs/continuity-vault-kit/issues/292#issuecomment-8082726681). Site bridge calls rehydrateRegistration, absent from the inspected continuity implementation at 483f507e3572b1259202152bfe8c3d1b36b68b90. Require authenticated admission and a scoped WorkerCoordinator claim and fence before production changes. No code changes to the reviewed app or production KV.
