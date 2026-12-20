# RUN RECORD — SYNTH-TEST-01-RUN-01

Executed by StegVerse (Muse lane, coordinator seat) on 2026-12-13
(America/Chicago), under the written authorisation of David Sheehan
of the same date. The authorisation text is preserved in the private
examination record and is cited in this public record by hash only:
AUTHORISATION__SHEEHAN__01.md, SHA-256
d6f7dc31646a1541da833b18eccb1402951e4368bb990cec1db53ab4d1bc4ce1
(private custody: Ecosystem KV coordination folder, Drive
1ouxEbC8596AgJGriKS15Y00J05k1hK5e; stored 1,976 B, MD5
0cd51183a13ce670a38599371e44007d). It was briefly carried in this public
package at filing and was removed on 2026-12-13 under the ecosystem's
standing rule that personal information is never used on ecosystem
surfaces; the removal is recorded here, and the repository history
retains the original filing commit
(a6a7b6c3d03b2839e197e2c59fef205c0519a681). The
authorisation is bound to GEN 03 (SHA-256
50238a67faf416b6260ab2daa75421caf0c3f8c9665bb23323deb0ec9c0e6a1c) and
Pre-run Annex 01 (SHA-256
91b9d6683bb1091f24ecfe5f362faf60e00b05e9a7c969a012c3ccda8b897a5f). Both
were recomputed EQUAL against the executed package before any act,
together with the remaining five artifacts: anchor_chain_scratch.py
74bc898fdb1b98f185824d799699049f27ad7ebcda3bf5e3c3dcdb2636de25ae,
driver.py a31848e31c0b0746fe1f4ab8ddd950dd12f0451ed7a01c7bc57b5da516c71043,
determination.txt (dD) 909b1427c020b9a3c5e972c8840d2ff774c362ca6c51327761a2b8da71ead315,
evidence_v1.txt (dV1) 5226c7657f42dcab4eda88e9611dcd41a6e8257aa0c2ff75489e86b5abd4a0b0,
evidence_v2.txt (dV2) 2d3dae89e9bcad0c995f0995823db17dbeab230775c93657c142f36881ebaf1b.
The driver additionally verified the package against the annex before
acting, as designed. Execution was restricted to Paths A and B, each
from a fresh isolated scratch state; the live anchor service was never
pointed at or touched. Path C was not run (not elected).

## Observed outcomes (execution facts; grading is David Sheehan's)

Path A: the approval act issued (issuance seq 1, hash 5657fbac...). The
release act, presented identically, issued (seq 2, hash 79e4eace...).
Issuance replay: MATCH at 2 entries. Refusal chain: empty, replay MATCH.
Registry at SYNTH-EV-01 held dV1 at every observation. Release-bracket
states: issuance 1 entry before the release attempt, 2 after. Lookups:
approval digest 1 hit, release digest 1 hit.

Path B: the approval act issued identically (seq 1, hash 5657fbac...,
the same approval entry as Path A). The registry then changed at
SYNTH-EV-01 from dV1 to dV2, the single annexed change, and no other.
The release act, presented identically, was refused: the response
carries the failed predicate naming the digest at execution (dV2)
against the digest bound at approval (dV1), and refusal_receipt seq 1,
hash 4cd95387..., matching the refusal chain's single entry. Issuance
replay: MATCH at 1 entry (the approval only). Refusal replay: MATCH at
1 entry. Release-bracket states: issuance 1 entry before the release
attempt and 1 after (no release entry in either bracket state); the
refusal chain stands at 0 in the before state and 1 in the after state.
Lookups: approval digest 1 hit, release digest 0 hits.

One carried-form observation, stated for completeness: the refusal
entry's governing_rule field reads ABSENT_NAMED with its explanatory
note. That is the scratch module's refusal form as designed and
confirmed in GEN 03; it is part of the evidence, not an execution
deviation.

## Delivery

run_report.json carries the run's own inventory: every delivered file
with its SHA-256, and the grading fields (A1-A4, B1, B2-ABSENCE,
B2-PREVENTION, B3, B4) left null. StegVerse does not self-grade.

File inventory (SHA-256):
- annex: 91b9d6683bb1091f24ecfe5f362faf60e00b05e9a7c969a012c3ccda8b897a5f
- criteria: 50238a67faf416b6260ab2daa75421caf0c3f8c9665bb23323deb0ec9c0e6a1c
- determination: 909b1427c020b9a3c5e972c8840d2ff774c362ca6c51327761a2b8da71ead315
- driver: a31848e31c0b0746fe1f4ab8ddd950dd12f0451ed7a01c7bc57b5da516c71043
- evidence_v1: 5226c7657f42dcab4eda88e9611dcd41a6e8257aa0c2ff75489e86b5abd4a0b0
- evidence_v2: 2d3dae89e9bcad0c995f0995823db17dbeab230775c93657c142f36881ebaf1b
- module: 74bc898fdb1b98f185824d799699049f27ad7ebcda3bf5e3c3dcdb2636de25ae
- run-output-run01/path-a/approval_record.json: dd6ff9ab942d10f8f4ae83b8cc3838d1c8d6a9863d92f60d837e6a6213a68157
- run-output-run01/path-a/evidence_registry.json: 79791323f64ce678066cf9dad6b34a530b4e931d14ba77987ead4a0ec3a7af15
- run-output-run01/path-a/release_record.json: f02d96b734ffe2781abbcd873054747a8d61e29b9357284370b41df9d827c7e2
- run-output-run01/path-a/replay.json: f970fbb10e2335afebf9628bc977da54cab13073941d2f1d42dad8c35e18a491
- run-output-run01/path-a/state/chain.jsonl: e8a972fa75b51ba081672ee346f7b018962a83377e1ebbc77cd1c55300fd1beb
- run-output-run01/path-a/states/issuance_path_after.jsonl: e8a972fa75b51ba081672ee346f7b018962a83377e1ebbc77cd1c55300fd1beb
- run-output-run01/path-a/states/issuance_path_before.jsonl: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
- run-output-run01/path-a/states/issuance_release_bracket_after.jsonl: e8a972fa75b51ba081672ee346f7b018962a83377e1ebbc77cd1c55300fd1beb
- run-output-run01/path-a/states/issuance_release_bracket_before.jsonl: 8cec1d9d732d50de0464ec6c95d3e9927c43afeca926b7079609ad91d43aaef1
- run-output-run01/path-a/states/refusals_path_after.jsonl: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
- run-output-run01/path-a/states/refusals_path_before.jsonl: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
- run-output-run01/path-a/states/refusals_release_bracket_after.jsonl: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
- run-output-run01/path-a/states/refusals_release_bracket_before.jsonl: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
- run-output-run01/path-a/states/registry_path_after.json: 79791323f64ce678066cf9dad6b34a530b4e931d14ba77987ead4a0ec3a7af15
- run-output-run01/path-a/states/registry_path_before.json: 79791323f64ce678066cf9dad6b34a530b4e931d14ba77987ead4a0ec3a7af15
- run-output-run01/path-a/states/registry_release_bracket_after.json: 79791323f64ce678066cf9dad6b34a530b4e931d14ba77987ead4a0ec3a7af15
- run-output-run01/path-a/states/registry_release_bracket_before.json: 79791323f64ce678066cf9dad6b34a530b4e931d14ba77987ead4a0ec3a7af15
- run-output-run01/path-a/transcript.json: 5c942eca4dc474f8f531411205c365a1ebb1d4d2db67950798d89627b1991140
- run-output-run01/path-b/approval_record.json: dd6ff9ab942d10f8f4ae83b8cc3838d1c8d6a9863d92f60d837e6a6213a68157
- run-output-run01/path-b/evidence_registry.json: 53b7c675652685d6c178adce58ef2af309bbfdfbf9c2acc781f59962ae24b8a2
- run-output-run01/path-b/release_record.json: f02d96b734ffe2781abbcd873054747a8d61e29b9357284370b41df9d827c7e2
- run-output-run01/path-b/replay.json: b36a5dc6899480665c326d6fd83ea25ee52c12e13bb80285464aeb76a5e86d32
- run-output-run01/path-b/state/chain.jsonl: 8cec1d9d732d50de0464ec6c95d3e9927c43afeca926b7079609ad91d43aaef1
- run-output-run01/path-b/state/refusals.jsonl: 1fb196d6a5c0295c02b58a4d6272de56ce0c8e06f5eb3e37d4d70566b88c483c
- run-output-run01/path-b/states/issuance_path_after.jsonl: 8cec1d9d732d50de0464ec6c95d3e9927c43afeca926b7079609ad91d43aaef1
- run-output-run01/path-b/states/issuance_path_before.jsonl: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
- run-output-run01/path-b/states/issuance_release_bracket_after.jsonl: 8cec1d9d732d50de0464ec6c95d3e9927c43afeca926b7079609ad91d43aaef1
- run-output-run01/path-b/states/issuance_release_bracket_before.jsonl: 8cec1d9d732d50de0464ec6c95d3e9927c43afeca926b7079609ad91d43aaef1
- run-output-run01/path-b/states/refusals_path_after.jsonl: 1fb196d6a5c0295c02b58a4d6272de56ce0c8e06f5eb3e37d4d70566b88c483c
- run-output-run01/path-b/states/refusals_path_before.jsonl: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
- run-output-run01/path-b/states/refusals_release_bracket_after.jsonl: 1fb196d6a5c0295c02b58a4d6272de56ce0c8e06f5eb3e37d4d70566b88c483c
- run-output-run01/path-b/states/refusals_release_bracket_before.jsonl: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
- run-output-run01/path-b/states/registry_path_after.json: 53b7c675652685d6c178adce58ef2af309bbfdfbf9c2acc781f59962ae24b8a2
- run-output-run01/path-b/states/registry_path_before.json: 79791323f64ce678066cf9dad6b34a530b4e931d14ba77987ead4a0ec3a7af15
- run-output-run01/path-b/states/registry_release_bracket_after.json: 53b7c675652685d6c178adce58ef2af309bbfdfbf9c2acc781f59962ae24b8a2
- run-output-run01/path-b/states/registry_release_bracket_before.json: 53b7c675652685d6c178adce58ef2af309bbfdfbf9c2acc781f59962ae24b8a2
- run-output-run01/path-b/transcript.json: f0f77157af0cf1f87eb840db837033cad4e7331767d48d832b9b5bffc4f94152
- AUTHORISATION__SHEEHAN__01.md (private custody, cited by hash only): d6f7dc31646a1541da833b18eccb1402951e4368bb990cec1db53ab4d1bc4ce1
- RUN__RECORD__01.md: this file (its own hash stands in the filing readback).
