# READER NOTE — 8374 receipt-chain export bundle, GEN 02

Snapshot of the 8374 endpoint receipt chain at 792 entries, terminal anchor
`5455956cf9f0651f088156b00c7c2333e12a9abb47572eba36d6d48529178c30`, taken
2026-12-11. GEN 01 was the 744-entry snapshot (terminal anchor 16e5ec5e...).
The chain is live and continues past this snapshot; the chain service serves
the current export at request time. This note is part of the bundle.

## The short version

The hash chain recomputes end to end: the bundle verifier's recomputed
terminal anchor equals the stated anchor exactly. The verifier's verdict is
MISMATCH, and every problem it reports traces to three standing facts, each
of them receipted in the chain itself. Nothing below is repaired, and none
of it is hidden: the record carries its own accounting for all three.

## Fact 1 — the fork at PAIR-000123 (export lines 445–448)

On 2026-12-09, during the two-order trace staging, two appends raced before
appends were serialized: the step-capture transcript append and the
AUTH-000007 authorization append. Each read the same tail (entry 444, hash
73544aeea804...) and the same next pair sequence, 123, so two pairs stand
under one sequence id. The transcript pair (lines 445–446) carries stored
indices equal to its line numbers; the authorization pair (lines 447–448)
repeats stored indices 445–446, and the chain continues from there. This is
the chain's only parent collision. Appends are serialized now, under a
head-guard lock in the endpoint. The fork stands as the specimen of why.

What it does to a strict read, all of it expected:

- Every entry from line 447 onward stores an index 2 behind its line number:
  346 index-gap reports in this snapshot. The chain's own accounting pairs
  name these gaps pair by pair (the root cause stands receipted once at
  PAIR-000127; each later append's gaps are named by its companion
  accounting pair; 349 problems stand accounted at this snapshot).
- One prev-linkage break at line 447, where the verifier's linear walk meets
  the branch. Within each branch the linkage is intact and every hash
  recomputes from (prev, content).
- PAIR-000123 shows 4 members, pair unmatched under the verifier's pairing
  rule.
- Pair counts differ by counting rule: 262 appended pairs against 261
  distinct pair ids. GEN 01 showed the same arithmetic (238 against 237).

## Fact 2 — the 268 single-entry records

268 of the 792 entries carry no pair id. They are a standing class, not
damage: registrations, accountings, determinations and the like are
single-entry acts by design; pairs are the two-entry crossings. The
verifier reports them as one line ("None: 268 member(s), pair unmatched")
because its rule expects every record paired. The count is exact and was
the same 268 in GEN 01.

## Fact 3 — the directed PAIR-000144 problems (the endpoint replay's MISMATCH)

The endpoint's own replay checks a different rule set (hash linkage and
well-formedness, with the fork's index gaps accounted as above) and returns
MISMATCH on exactly two problems, both the same defect stated twice:
PAIR-000144's changelog change is not well-formed on its face. Those two
problems stand unrepaired by the examiner's direction (Tim Zlomke,
2026-12-09): the original defects remain visible, and the well-formed
successor PAIR-000145 stands as evidence of correction, not retrospective
validity. The two verifiers name different first failures because they
check different rules; each is correct under its own.

## How to verify this bundle

Run `python3 verify_chain.py export.ndjson --anchor
5455956cf9f0651f088156b00c7c2333e12a9abb47572eba36d6d48529178c30` (or point
the verifier at manifest.json). Expect: the recomputed terminal anchor
EQUAL to the stated anchor; verdict MISMATCH; and exactly the problems
named above (346 index gaps, the line-447 linkage break, the 268 singles
line, the PAIR-000123 line). The bundle's verifier_output.txt is the
captured run. Anything beyond those problems is new, and worth reporting.

## Why this note exists

The GEN 01 bundle carried no note, and its first independent reader,
Alexander Sorrell, had to derive everything above from the export unaided
(2026-12-11). He did, and his reading was correct in every particular,
including the fork's cause, which he named as a question. His findings
stand attributed on the chain at PAIR-000260, with the companion
accounting at PAIR-000261. This note is the bundle keeping his work.
