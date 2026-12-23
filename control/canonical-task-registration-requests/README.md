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
