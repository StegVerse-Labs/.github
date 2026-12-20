# DFIR evidence and replay pilot — canonical source handoff

Discharge is a filed receipt in the coordination folder; an in-chat summary discharges nothing.

Goal Task ID: `DFIR-EVIDENCE-REPLAY-PILOT-001`.
Owner issue: https://github.com/StegVerse-Labs/.github/issues/3550
Source owner: CODEX Work, direct principal task, 2026-12-09.
Coordination claim: pairing #3477 comment 7542489756, expires 2026-12-09 03:00 America/Chicago or earlier filed release. This is source coordination, not a native claim.
Registry: G423, `PROPOSED`, COSV `10100000110000`, registered by PR #3551 at merge `469f4989825b4249cc470e9c32127ded2aa6f8aa`. Committed aggregate row equals the exact canonical shard (Git blob `48285d39e080963a51b438357e643bfcffba7e99`); all 217 predecessor rows were preserved. All 12 exact registration-head checks passed at `1d1a7d5cc09a492587caea630ecc6c78e84f3879`.
Native WorkerCoordinator claim/fence: null; projection_only true; authority NONE.
Session prompt count: 2. Goal prompt count: 2/20, including the preceding forensic-source research prompt; session changes do not reset this count.

## Bounded finish point

Implement a standard-library offline reference pilot for three small fixtures: network capture, host/log, disk/file. Bind source/rights references, original published checksums where available, retrieved SHA-256 and byte length, declared derivations and unknown acquisition provenance. Findings carry exact evidence locators; expected observations are separate from parser input; deterministic replay and bounded scoring are measured. No detector production integration, memory collection, training-account automation, protected-answer ingestion, hosting, new resident runtime or legal-admissibility claim.

The sealed acceptance test is in `control/goal-scope-seals/DFIR-EVIDENCE-REPLAY-PILOT-001.json`. Planned entrypoints: `scripts/dfir_fixture_pilot.py`, `tests/test_dfir_fixture_pilot.py`, `data/dfir-pilot/README.md`, `data/dfir-pilot/manifest.json`, `data/dfir-pilot/expected.json`.

## Ownership and collision reconciliation

- Full G422 aggregate plus record shards and registration requests were inspected; the canonical registration transition's collision check returns ALLOW for this new scope. This is source registration, not native runtime admission.
- Existing network-forensics intake `.github#3201` owns future PsExec/SMB, C2, SYN and user-agent detection/correlation; none is implemented or claimed here. Its owner-repository resolution remains its own work.
- `admissibility-wiki#119/#120` owns the completed volatile-memory acquisition evidence contract. This pilot references integrity and lineage principles without reopening that lane or inventing original collector/authorization data for imported datasets.
- Existing SDK, InTr, WorkerCoordinator, TVC and Publisher semantics are unchanged. `.github` holds the reference/conformance harness; downstream product adapters require their own admitted scope.

## Registration evidence

Request: `control/canonical-task-registration-requests/dfir-evidence-replay-pilot-001.json`.
Receipt: `receipts/dfir-evidence-replay-pilot-registration.json`.
The existing `scripts/canonical_task_registration_transition.py` derives the row/shard, generation, vector/index and scope seal from the request. No hand-assigned COSV or state promotion.
Every prior aggregate row must remain an exact prefix; source validation must verify against the live base and stale generations must fail.

## Actual state and remainder

Registration is merged and read back. Implemented `scripts/dfir_fixture_pilot.py` (offline intake, three bounded parsers, candidate/locator validation, replay and scoring), `scripts/prepare_dfir_fixtures.py` (allowlisted source retrieval or offline derivation verification), three public-source fixtures, separate expected observations and README. The full Nitroba source SHA-256 matches the provider; the two archive digests are locally measured retrieval pins, not independently published source attestations. All three source derivations reproduce byte-for-byte. The pilot matches 24/24 author-reference observations across 6 packet, 17 host-log and 1 file finding, with fresh replay equality and 38 tests passing under normal and optimized Python. Tests also compare fresh normal/optimized subprocess results. Exactly 2,414 fixture bytes are analyzed; no external API call is made by the runner. No StegAgent, external LLM, held-out accuracy or production integration result is claimed. See `data/dfir-pilot/README.md` and `receipts/dfir-pilot-reference-run.json`.

A wrong author-entered PCAP UTC expectation produced an initial mismatch. Independent epoch conversion confirmed 2008-07-22T01:51:07Z; the golden reference was corrected and wrong-time mismatch remains tested. This is documented reference-data correction, not a performance claim.

Remaining: exact implementation-head CI and protected integration, then independent non-author reproduction and any separately admitted downstream capability integration. These are explicit follow-on predicates; the author test result does not promote canonical state. Implementation PR/merge and filed close anchors are recorded in owner issue #3550 and pairing #3477 as they land.

Canonical state stays PROPOSED until a separate authorized transition. Author tests and GitHub CI are source evidence; they do not prove sovereign runtime, admission, claim/fence, certification, release, deployment or propagation.

## Filing surfaces and continuity

Registry-resolved CODEX home #3471 is capped at 2500 comments; the outstanding maintainer rollover remains open. Pairing #3477 is usable for coordination, and the standalone close goes to Ecosystem KV coordination folder `1BACg5Z-uy1PgqPqAGoqwGrycPTtmsotQ`. Do not overwrite another session's shared projection singleton. Record read surfaces, current heads, changed files, tests, remaining predicates and exact retry entrypoint in the close. Required user action: none for this source pilot.
