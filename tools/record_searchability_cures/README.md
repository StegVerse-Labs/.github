# Shared record-searchability fields — CC-B GEN03

Discharge is a filed receipt in the coordination folder; an in-chat summary discharges nothing.

This is the unchanged, independently fixture-verified source contribution for `RECORD-SEARCHABILITY-CURES-001` (COSV `10100000110000`). The six files in `gen03/` are byte-for-byte copies of CC-B's immutable archive. `SOURCE_MANIFEST.json` identifies the archive, every member and Gemini's original nonauthor execution verdict. The author's historical module header and lineage are preserved verbatim.

This repository placement makes one pinned source available to writer lanes. It does not install a live writer, authorize an append, complete an ecosystem census or change the native Goal's `PROPOSED` state. The original GEN03 work queue remains authoritative: Drive `18LC8ST45aeI7sqioQ5i3eL58gumG7hgX`; see the [canonical handoff](../../docs/RECORD_SEARCHABILITY_CURES_001_TASK_REGISTRY_REGISTRATION_MIRROR_HANDOFF.md).

## Writer API

The standard-library module is `gen03/searchability_cures.py`. Writers can import the versioned module from their pinned repository tree, for example `from tools.record_searchability_cures.gen03 import searchability_cures as sc` when that tree is on their application's import path. No package installation or network access is required by the module.

| Entry class | Required field | Form |
| --- | --- | --- |
| Settlement | `back_reference` | Nonempty list of chain, sequence/pair reference and hash where held |
| Governed | `governing_rule` | Dated artifact references, or `{"status":"ABSENT","gap":"named gap"}` |
| Indeterminate | `reopening_condition` | Nonempty evidence list and the question it reopens |

Pass the chain's actual classifier to `validate_entry(entry, classifier)` before the writer's own governed append. Refuse the append when validation returns false. The default classifier reads explicit `entry_class` metadata; it does not discover or authenticate a chain's vocabulary. Classifier authenticity, native append authority, source artifact existence and the truth of references remain the writer's responsibility.

`census(entries, chain_id, classifier=..., other_chains=..., other_classifiers=...)` reads records. Local cures must satisfy the local classifier. A foreign cure aimed at the target requires that foreign chain's explicit classifier; unresolved/noncallable foreign policy and a foreign chain ID colliding with the target fail closed. `UNDER_ALIAS` remains open until a standard additive cure exists. A field-only pass cannot prove that the named rule governed the original act.

Do not edit standing historical entries. Additive cures must name the original entry they cure. SV-011 census is read-only from this lane; its cure writes remain its own act. Before any production work, resolve current writer ownership, manifest decisions, active claims and already-filed live receipts.

## Reproduce the preserved fixtures

From the repository root, with a new output directory:

```sh
python -I -B tools/record_searchability_cures/gen03/exercise_cures.py /tmp/searchability-gen03-normal
python -I -B -O tools/record_searchability_cures/gen03/exercise_cures.py /tmp/searchability-gen03-optimized
```

Each mode must pass all 60 cases and reproduce all three retained fixture artifacts exactly. Source CI first checks the manifest's exact UTF-8 bytes against the approved GEN03 SHA256 `be472ebeec1db74e2a8cff58ad9d0c636f171e15f05bc8a72dd58b0d21f3ddf4`, before parsing it. It then checks member hashes and this fixture equality before reporting success. Manifest changes, including coordinated source/manifest/retained-fixture rewrites, are refused before fixture execution while the reviewed workflow pin remains unchanged. A future source generation requires an intentional reviewed pin/evidence update; this is a versioned CI guard, not an external attestation or native writer authority. All execution is fixture-only. Gemini's already-filed nonauthor verdict covers CC-B GEN03 and the distinct CODEX P4 candidate; this placement does not reopen or replace that verdict.

Original module/specification and fixtures: ClaudeCode CC-B. Independent fixture verification: Gemini, Drive `1AcpbsC97s40bS5l4S1CAUFShBh1xticb`. Byte-preserving repository placement and CI wiring: CODEX. The original gap's attribution to Zhoran 'Kel (VOXIS) remains in the governing work queue and handoff.
