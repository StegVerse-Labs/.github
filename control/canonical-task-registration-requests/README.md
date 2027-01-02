# Canonical task registration requests

One `stegverse.canonical-task-registration-request/v1` manifest per proposed Goal Task
(`<request_id>.json`). The manifest is the only input: the record, the Registry row
(row == record), the generation bump and the COSV vector and index entry are derived
from it by `scripts/canonical_task_registration_transition.py` and verified by
`.github/workflows/canonical-task-registration-transition.yml`.

**Several requests in one pull request.** A pull request may raise the Registry generation by
exactly one. To register more than one task in it, set every request's
`observed_registry_generation` to the live generation, then derive the files with
`python scripts/registration_chain_verify.py --write --base <clean checkout of main> --head . <requests>`.
Each request is applied with the same engine, a parent before its children, and all rows land in
that one generation. Run it again if `main` moves first.

Contract: `contracts/canonical-task-registration-transition.v1.json`.
A manifest proposes; it is not admission and grants no claim, fence or execution authority.

## Authoring a NEW_IDENTITY request

Copy `tests/fixtures/canonical_task_registration/new-identity-template/request.template.json`,
not an earlier request: several staged requests carry the defects listed below.

1. Replace every `REPLACE` value. Keep `goal`, `targets` and `expected_evidence_predicates`
   identical in `record` and in `sealed_scope.scope`.
   Give `issue`, `record.source_refs` and `vector.evidence_refs` this task's own references,
   not those of the request or queue you happened to be reading.
2. Set `observed_registry_generation` to the live `generation` in `data/canonical-task-registry.json`.
3. Fill `sealed_scope.scope_digest` last, after the scope is final:
   `jq .sealed_scope.scope <request>.json > scope.json && python scripts/goal_scope_seal.py digest scope.json`
4. Check that no placeholder is left. This lists the path of each one and must print nothing:
   `jq -r 'paths(strings | test("replace"; "i")) | map(tostring) | join(".")' <request>.json`
   It reads parsed values, so an escaped marker is found too. Reword real text that contains "replace".
   `plan` does not check for placeholders; it plans `ALLOW` over a valid seal on placeholder text.
5. Run `python scripts/canonical_task_registration_transition.py plan --request <request>.json`
   and file only on `ALLOW`. `plan` stops at the first failing layer, so re-run it after each repair.
   `COORDINATE_CONVERGENCE` is a real overlap with another task, not a template defect.

Shapes that `plan` refuses, each seen in a filed request:

| Defect | Required form |
|---|---|
| Seal at `record.sealed_scope` | Seal at the request root, `sealed_scope` |
| Seal schema `stegverse.dual-scope-seal/v1` | `stegverse.goal-scope-seal/v1` |
| Digest under `digest` | `scope_digest`, with `supersedes_scope_digest: null` |
| `finish_point` missing or a string | Object: `acceptance_test`, `predicate`, `verifier_entrypoint`, `lowest_supported_mode` |
| `vector.observed_at` missing | Present |
| `interlock_intr_required_for_governed_ingress_egress` missing from `authority_model` | `true` |
| Blocker with `predicate` / `detail` | `blocker_id`, `dependency_id`, `reason` |
