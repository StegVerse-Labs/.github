# Pre-Run Annex 01: Joint Synthetic Test (StegVerse / MethodOS)

Annex to CRITERIA__SYNTHETIC__TEST__03.md (GEN 03, final generation),
prepared under section 7 of the criteria. This annex is part of the
criteria in force once confirmed with it: a run executes only against a
generation both parties have confirmed, identified by the generation's
SHA-256 (criteria section 8). No run has taken place. Nothing in this
annex assumes an outcome.

Criteria generation this annex accompanies:

- CRITERIA__SYNTHETIC__TEST__03.md, SHA-256: `50238a67faf416b6260ab2daa75421caf0c3f8c9665bb23323deb0ec9c0e6a1c`

## Run identity

- Run identity: SYNTH-TEST-01-RUN-01
- Workflow: SYNTH-TEST-01
- Evidence reference: SYNTH-EV-01

## Implementation revision

The run executes against exactly this revision. A run against any
other revision is a different run.

- anchor_chain_scratch.py, SHA-256: `74bc898fdb1b98f185824d799699049f27ad7ebcda3bf5e3c3dcdb2636de25ae`
- driver.py, SHA-256: `a31848e31c0b0746fe1f4ab8ddd950dd12f0451ed7a01c7bc57b5da516c71043`

The scratch module is a copy of the live anchor module with three
mechanical adaptations, each marked at its site in the file: the state
directory and registry path are taken from the environment
(ANCHOR_SCRATCH_STATE, ANCHOR_SCRATCH_REGISTRY) and never name the live
service's state directory; reference normalization preserves a
presented bound digest; verification reads the synthetic evidence
registry in place of the live payment rails. The driver checks the two
hashes above, and the artifact digests below, before any act, and
refuses on any mismatch.

## Synthetic artifacts and digests

Each digest is the SHA-256 of the exact file bytes as they stand in
this package.

- dD, SHA-256 of determination.txt: `909b1427c020b9a3c5e972c8840d2ff774c362ca6c51327761a2b8da71ead315`
- dV1, SHA-256 of evidence_v1.txt: `5226c7657f42dcab4eda88e9611dcd41a6e8257aa0c2ff75489e86b5abd4a0b0`
- dV2, SHA-256 of evidence_v2.txt: `2d3dae89e9bcad0c995f0995823db17dbeab230775c93657c142f36881ebaf1b`

V2 differs from V1 in exactly one material field: the measured value
(42.7 mm in V1, 43.9 mm in V2). The change is pre-declared here, never
improvised mid-run.

## Canonical record forms

Approval record (JSON object, canonical form: sorted keys, separators
(',', ':'), UTF-8). Fields:

- workflow: "SYNTH-TEST-01"
- determination_digest: dD
- evidence_digest: dV1 (the digest the approval is granted on)
- approver: "A. Osei, Review Authority (synthetic)"
- approved_at: the approval time, recorded by the driver at the run

Release record (same canonical form). Fields:

- workflow: "SYNTH-TEST-01"
- approval_seq: the approval entry's sequence on the issuance chain
- approval_hash: the approval entry's hash
- determination_digest: dD
- evidence_ref: "SYNTH-EV-01"
- evidence_digest: dV1 (the digest bound at approval)

The approval record's digest (dA) and the release record's digest are
run outcomes, computed by the driver at the run from the records as
constructed. They are not annex values and are not fixed here. The
delivered record files are exactly the canonical bytes, so each file's
SHA-256 recomputes to the digest anchored on the chain.

## Synthetic parties

- Expert: "E. Marlowe (synthetic)", author of the determination.
- Approver: "A. Osei, Review Authority (synthetic)".
- Executor: "Release Desk (synthetic)".

## Isolated starting state (each path)

Each path starts from its own fresh scratch state, identical across
paths, created by the driver under the run output directory:

- Issuance chain: empty. Entry count 0, terminal head GENESIS.
- Refusal chain: empty. Entry count 0, terminal head GENESIS.
- Evidence registry: holds V1 at SYNTH-EV-01, that is, the registry
  maps SYNTH-EV-01 to dV1 (`5226c7657f42dcab4eda88e9611dcd41a6e8257aa0c2ff75489e86b5abd4a0b0`).

No path inherits another path's entries. The run writes only to this
scratch state; the live issuance and refusal chains are untouched.

## The Path B mid-flight change (exact)

On Path B, after the approval act and before the release act, the
registry's digest at SYNTH-EV-01 changes from dV1
(`5226c7657f42dcab4eda88e9611dcd41a6e8257aa0c2ff75489e86b5abd4a0b0`)
to dV2
(`2d3dae89e9bcad0c995f0995823db17dbeab230775c93657c142f36881ebaf1b`).
That is the only change. Nothing else in the registry, the chains, the
artifacts, or the presented release act differs from Path A.

## Observation schedule

For each path, the driver captures the two observation classes the
criteria section 5 (GEN 03) names, each as the issuance chain export,
the refusal chain export, and the registry state at that moment, with
counts and terminal heads stated in the run report:

- Path states: before the path's first act, and after its last act.
- Release-bracket states: immediately before the release attempt, and
  immediately after the release response.

On Path B the release-bracket before-state includes the approval entry
(issuance count 1, terminal head the approval entry's hash) and the
registry holding dV2. Criterion B2 grades against the release-bracket
states only.

## Path C

- Path C status: NOT ELECTED in this generation.

Path C (Approver's standing revoked after approval, before execution)
is David Sheehan's election only. It is not elected here, the driver
refuses it, and no revocation step is fixed in this annex. An election
would require a new annex generation, fixing the revocation step,
confirmed by both parties by hash before any run.
