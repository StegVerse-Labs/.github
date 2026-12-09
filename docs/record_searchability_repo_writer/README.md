# Repository writer searchability integration

Discharge is a filed receipt in the coordination folder; an in-chat summary discharges nothing.

This bounded source prerequisite serves `RECORD-SEARCHABILITY-CURES-001`.
The existing repository ledger writer will accept explicit searchability metadata
through an opt-in API/CLI argument, validate it with the original pinned CC-B
GEN03 source, bind it into the receipt digest and exact-retry identity, and refuse
malformed metadata before opening the store. Legacy callers remain unchanged.

Shared-source placement belongs to CODEX P6 claim `7562275975`. This contribution
does not copy or modify that source, change its fixture grade, write a live ledger,
perform a population census, or authorize a native writer invocation. Adoption by
actual callers and independent production readback remain the existing goal's work.

See [the component handoff](../REPO_LEDGER_SEARCHABILITY_WRITER_MIRROR_HANDOFF.md)
and the parent registration handoff for actual results and remaining conditions.

## Opt-in interface

An in-process caller supplies `searchability={...}` to
`.stegverse/transition-ledger/emit.py::append`; a CLI caller supplies the same
object through `--searchability-json`. The object carries an explicit
`entry_class` list including `governed`, plus `governing_rule`, and the required
`back_reference` / `reopening_condition` for any explicitly declared settlement /
indeterminate classes. The adapter does not infer class from a transition name
or certify that a referenced artifact exists. A rule gap can be explicitly named
with `{"status":"ABSENT","gap":"..."}` under the shared contract.

Omit the argument for legacy behavior. Explicit null/false, unsupported keys or
classes, malformed supplied fields, and absent/tampered shared source refuse
before store initialization. No source dependency is loaded in legacy mode.
The original module's exact bytes are checked before those bytes execute.

Metadata is snapshotted, included in the receipt digest, and compared during an
exact retry. A changed or omitted metadata object cannot relabel an existing
receipt or pass as its exact retry. Existing records are never edited. The
epoch, committed-request, full-chain verification and CAS rules still apply.

This is opt-in source integration. Migrating existing callers, authentic live
invocation, dated-rule/back-reference truth, every-chain census, additive cures
and independent production verification remain separate original predicates.
