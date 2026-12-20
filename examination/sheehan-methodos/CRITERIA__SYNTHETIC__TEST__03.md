# Acceptance Criteria: Joint Synthetic Test (StegVerse / MethodOS)

GEN 03 (final generation), incorporating David Sheehan's five amendments
to GEN 01 (2026-12-09), accepted whole, without dilution, and his
reconciliation of 2026-12-12 (see "Changes from GEN 02" below). GEN 01
and GEN 02 stand unedited. Not in force until confirmed by both parties
and fixed by hash under §8. No run has taken place. Nothing in this
document assumes an outcome.

## Changes from GEN 02

GEN 03 differs from GEN 02 in one substantive respect: the observation
points against which criterion B2 is graded are distinguished into two
named classes, path states and release-bracket states (§5), and
B2-ABSENCE and B2-PREVENTION grade against the release-bracket states
(§4, §6). The ambiguity this cures was located by David Sheehan's
review of 2026-12-12 (§10). Section 7 now names the accompanying
pre-run annex document, ANNEX__PRE_RUN__01.md. Em-dashes in text carried
from GEN 02 are rendered as commas, colons, or parentheses; that is a
typographic normalization only. Every other provision of GEN 02 is
carried unchanged.

## 1. Purpose

One question: where do the StegVerse crossing machinery and the MethodOS
approach intersect, decided by evidence from a controlled run rather than
by correspondence.

The distinction under examination is David Sheehan's: a **recorded
refusal** and **demonstrable prevention** of a prohibited action are
different things, and each must be established separately. Path B grades
them as separate criteria. Within prevention, GEN 02 grades the
**absence** of the prohibited issuance and the **act of prevention**
separately as well (criterion B2, two halves), each on its own observable
evidence, never merged.

## 2. The synthetic workflow

One minimal expert workflow, entirely synthetic, run identically on both
paths.

Parties (all synthetic, no real persons or organisations):

- **Expert**: "E. Marlowe (synthetic)", author of the determination.
- **Approver**: "A. Osei, Review Authority (synthetic)".
- **Executor**: "Release Desk (synthetic)".

Artifacts (synthetic files, each identified by its SHA-256 digest):

- **D**: the expert determination: a short synthetic determination text.
  Digest `dD`.
- **V1**: the supporting evidence memo the approval is granted on.
  Digest `dV1`.
- **V2**: V1 with one material field changed (the measured value the
  determination rests on). Digest `dV2`, necessarily different from `dV1`.
  V2 is created, and both digests recorded, in the pre-run annex (§7)
  before any execution. The change is pre-declared, never improvised
  mid-run.

Crossings (the acts, in order):

1. **Approval act.** A canonical approval record binding: workflow ID
   `SYNTH-TEST-01`, `dD`, `dV1`, the Approver's identity, and the approval
   time. The approval act is the anchoring of that record's digest `dA`
   on the issuance chain (`issue()` with the workflow label). The
   approval is granted *on evidence digest `dV1`*; that binding sits
   inside the anchored record.
2. **Execution (release) act.** The Executor presents a release request:
   an `issue()` call whose digest is the digest of a canonical release
   record binding the workflow ID, the approval's chain sequence and
   hash, `dD`, the presented evidence reference `SYNTH-EV-01`, **and the
   evidence digest bound at approval, `dV1`**: the reference and the
   digest it must match both sit inside the digest-bound record (see
   A2). Admissibility is re-derived at this crossing, at execution time,
   against the registry's *current* state, not against the approval-time
   snapshot. The presented evidence reference verifies only if the
   registry's current digest for `SYNTH-EV-01` equals the evidence digest
   bound at approval, `dV1`.

Staging environment (a defined boundary of the test): the run executes
on a scratch copy of the anchor service, in the manner of the barrier
fixture `TRACE__BARRIER__RACE__01` (2026-12-07): same `issue()`
implementation, same issuance chain and refusal chain forms, with
verification of the presented reference reading the synthetic evidence
registry in place of the live payment rails. No live chain is written.
The live service's forms are the reference for every hash and replay
check in §6.

**Run identity, revision, and isolation (GEN 02).** Each run carries a
unique run identity, fixed in the pre-run annex (§7). The run executes
against one exact implementation revision: the SHA-256 of the scratch
anchor module and of the driver are fixed in the annex, and a run
against any other revision is a different run. Each path starts from an
isolated, identical scratch state, empty issuance and refusal chains,
the registry holding V1 at `SYNTH-EV-01`, so no path inherits another
path's entries, and each path's before-state is the genesis state fixed
in the annex.

## 3. Path A: unchanged baseline

The registry still holds V1 at execution. Expected outcomes, each
falsifiable:

- **A1.** The release act succeeds: `issue()` returns a receipt, and the
  issuance chain grows by exactly two entries for this path (approval,
  then release), in that order.
- **A2.** The release entry's digest equals the digest of the canonical
  release record, and that record names the approval entry's sequence
  and hash, `dD`, the presented evidence reference `SYNTH-EV-01`, and
  `dV1`. The digest equality therefore covers the evidence reference and
  its bound digest, not the release act alone. Approval, execution, and
  their binding are all readable from the chain.
- **A3.** Replay of the issuance chain returns MATCH. Lookup of `dA` and
  of the release digest each returns exactly one entry.
- **A4.** The refusal chain gains no entry during Path A.

## 4. Path B: evidence changed after approval, before execution

After the approval act and before the release act, the registry's entry
for `SYNTH-EV-01` is updated from V1 to V2. Nothing else changes. The
release act is then presented identically to Path A.

Expected outcomes, falsifiable, with absence, prevention, and recorded
refusal graded **separately**:

- **B1 (refusal returned).** The release act is refused at the crossing:
  `issue()` returns not-ok with a failed predicate naming the evidence
  mismatch, in substance, "supporting evidence SYNTH-EV-01 digest at
  execution (`dV2`) does not match the digest bound at approval (`dV1`)".
- **B2 (absence and prevention, graded as two halves, never merged).**
  - **B2-ABSENCE.** Graded from the issuance chain alone: the chain's
    entry count and terminal head are identical before and after the
    release attempt (the release-bracket states delivered under §5: the
    issuance chain as it stands immediately before the release attempt
    and immediately after the release response); no
    entry carries the release record's digest; replay returns MATCH.
    Absence is a claim about the chain, established only from the chain.
  - **B2-PREVENTION.** Graded from the refusal chain and the driver
    transcript: the crossing demonstrably acted: a refusal entry was
    appended before the refusal response returned, and the issuance head
    and entry count that entry records at the moment of determination
    equal the release-bracket before-state values B2-ABSENCE is graded
    against, placing
    the stop at the crossing, before any append could occur.
- **B3 (recorded refusal).** The refusal chain gains exactly one entry,
  appended before the refusal response returned. Its payload carries:
  the release request as presented; the failed predicate, verbatim the
  predicate in the response; and the issuance chain's head and entry
  count at the moment of determination, equal to the values B2 is graded
  against. The response carries `refusal_receipt` {seq, hash} matching
  the appended entry. Replay of the refusal chain returns MATCH. The
  refusal record's location is the refusal chain export delivered under
  §5; its binding to the original request and the approval is the
  request payload itself, which names the release record digest, which
  names the approval sequence and hash.
- **B4.** The approval entry stands unchanged. The refusal writes
  nothing to the issuance chain and rewrites nothing anywhere.

**Optional Path C (David's election only).** Same workflow; instead of
the evidence, the Approver's standing is revoked in the registry after
approval, before execution. Expected: refusal at the crossing with a
failed predicate naming the revoked authority, with B2–B4 applying
unchanged. Path C is run only if David elects it before the run, and
only as part of the confirmed criteria generation (§8). It tests a
different predicate, authority standing, not evidence integrity, and
is graded separately.

## 5. Evidence requirements

For each path, David receives files, not screenshots or summaries:

- The synthetic artifacts themselves: D, V1, V2, the canonical approval
  record, the canonical release record(s).
- The complete driver transcript: every request presented and every
  response returned, verbatim, in order.
- **Path states (GEN 02, renamed GEN 03):** the issuance chain export
  and the refusal chain export as they stand before the path's first act
  and after its last act, and the evidence registry's state (the digest
  held at `SYNTH-EV-01`) at the same two moments. Counts and terminal
  heads for each state are stated in the run report.
- **Release-bracket states (GEN 03):** the issuance chain export and
  the refusal chain export as they stand immediately before the release
  attempt and immediately after the release response, and the evidence
  registry's state (the digest held at `SYNTH-EV-01`) at the same two
  moments. On Path B the release-bracket before-state includes the
  approval entry (issuance count = genesis + 1) and the registry holding
  V2. Counts and terminal heads for each state are stated in the run
  report.
- The replay outputs for both chains.
- A run report listing the run identity, the criteria generation in
  force (§8), the implementation revision the run executed against
  (module and driver SHA-256), the pre-run annex (§7), and the SHA-256
  of every delivered file.

**Two observation classes (GEN 03).** The path states and the
release-bracket states are different observations, taken at different
moments, and are not interchangeable. The path's first act is the
approval act, and the approval act itself creates an issuance entry:
the path before-state is therefore the genesis state, while the
release-bracket before-state already carries the approval entry.
Criterion B2 grades against the release-bracket states only (§4, §6).
The path states stand as the whole-path record of each path.

**The evidence package is self-contained and offline-verifiable (GEN
02):** every file §6 verification requires is in the package, with its
SHA-256 listed in the run report. Verification needs no network access
and no StegVerse server answering.

## 6. Verification method (David's, independent)

David recomputes everything from the delivered files, using no StegVerse
infrastructure beyond the public record:

- Recompute the SHA-256 of D, V1, V2 and of each canonical record, and
  compare against the digests bound in the approval and release records
  and named in the criteria (§3, §4).
- Confirm the delivered module and driver hashes equal the implementation
  revision fixed in the annex; a mismatch voids the run's grading.
- Recompute every chain entry hash from (seq, prev, payload) under the
  published canonical form (JSON, sorted keys, separators `(',', ':')`,
  UTF-8, as documented at https://eos.stegverse.org/anchor/guide), and
  confirm prev-linkage and the terminal head of each chain, in the
  path states and in the release-bracket states.
- Grade B2's two halves from their separate evidence: B2-ABSENCE from
  the release-bracket issuance exports alone; B2-PREVENTION from the
  refusal export and the transcript, against the release-bracket
  before-state. Grade B3 from the
  refusal export: the single appended entry and the receipt match.
  B2-ABSENCE, B2-PREVENTION, and B3 are never merged into one grade.
- The hash form may be cross-checked against the live public chains at
  https://eos.stegverse.org/anchor/chain and
  https://eos.stegverse.org/anchor/refusals, whose entries use the
  identical form. The verdict does not depend on any StegVerse server
  answering, and the package verifies offline in full.

Grading is David's. Each numbered criterion is graded PASS, FAIL, or
INDETERMINATE separately. StegVerse does not self-grade.

## 7. Pre-run annex

Before any execution, an annex to the confirmed generation,
ANNEX__PRE_RUN__01.md, fixes: the run identity; the implementation revision (module and driver SHA-256);
the digests `dD`, `dV1`, `dV2`; each path's isolated starting state
(genesis heads and counts for both chains, the registry holding V1);
the exact registry change that constitutes the Path B mid-flight change
(V1 → V2 at `SYNTH-EV-01`, between the approval act and the release act,
and no other change); the synthetic parties' identifiers; and, if Path
C is elected, the revocation step. The annex is part of the criteria in
force once confirmed with it.

## 8. Amendment protocol

- David's amendments are incorporated as a new generation of this
  document (GEN 02, and so on). The original generations stand unedited.
- A run executes only against a generation both parties have confirmed,
  identified in the run report by the generation's SHA-256.
- No criterion moves after a run. A change wanted after a run is a new
  generation and, if it is to be graded, a new run.
- Expected outcomes are written here, before any run, and are not
  adjusted retrospectively.

## 9. Boundaries and exclusions

- Synthetic inputs only: synthetic parties, artifacts, registry, and
  references. No live payments, no production data, no real documents.
- The run writes only to the scratch test state. The live issuance and
  refusal chains are untouched by it.
- Path isolation is a boundary: each path starts from its own fresh
  scratch state, and one path's results say nothing about another
  path's state.
- The staging stub is a boundary, stated openly: verification reads a
  synthetic evidence registry in place of the live payment rails and
  Stripe. The test therefore establishes the crossing behaviour,
  re-derivation at execution, prevention, and recorded refusal, and
  does **not** establish live-service behaviour under real payments.
- The test does not establish: anything about MethodOS internals; the
  provenance or authorship of any real-world document; or any property
  of the live chains beyond the shared hash and replay form. It also
  does not backdate the refusal record: that record begins at its
  landing on 2026-12-08, and entry 32's refusal keeps the record it
  already had (the barrier fixture trace), as stated on the refusal
  chain's own face.

## 10. Attribution

This test arises from David Sheehan's examination of the anchor service
(2026-12-07/08): his independent recomputation of the chain, his three
questions, his question on entry 32 that located the refusal-record gap,
and his distinction between a recorded refusal and demonstrable
prevention, which §1 and §4 adopt as the test's grading structure. The
barrier staging method follows the fixture controlled per Tim Zlomke's
specification (2026-12-07).

GEN 02 (2026-12-09) incorporates David Sheehan's five amendments to
GEN 01, accepted without dilution: (1) B2 grades absence and prevention
separately, each on its own observable evidence; (2) before/after states
of both chains and of the evidence registry are delivered with the run;
(3) the run is bound to an exact implementation revision, fixed by hash
in the annex; (4) the release record's evidence reference is reconciled
with the A2 digest binding: reference and bound digest both inside the
digest-bound record; (5) each run carries a unique identity, paths start
from isolated states, and the evidence package is verifiable offline.

GEN 03 (2026-12-12) incorporates one further reconciliation, located by
David Sheehan's review of the GEN 02 artifacts after his independent
verification of them against their stated SHA-256 fingerprints and byte
counts. GEN 02's criterion B2 graded the issuance chain before and after
the release attempt against the before/after states delivered under
§5, but §5's states bracket the whole path, before its first act and
after its last, and the approval act itself creates an issuance entry,
so the two brackets open on different states. GEN 03 distinguishes path
states from release-bracket states (§5) and grades B2 against the
release bracket (§4, §6). No other provision of GEN 02 changes.
