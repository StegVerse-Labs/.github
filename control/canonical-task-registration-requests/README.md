# Canonical task registration requests

One `stegverse.canonical-task-registration-request/v1` manifest per proposed Goal Task
(`<request_id>.json`). The manifest is the only input: the record, the Registry row
(row == record), the generation bump and the COSV vector and index entry are derived
from it by `scripts/canonical_task_registration_transition.py` and verified by
`.github/workflows/canonical-task-registration-transition.yml`.
Contract: `contracts/canonical-task-registration-transition.v1.json`.
A manifest proposes; it is not admission and grants no claim, fence or execution authority.

For the read-only batch report, run `python scripts/derive_canonical_task_registry.py --dry-run`.
It reports the derived row or exact refusal for each unregistered legacy-seal request without
changing the request or Registry. A live derivation is deliberately one request at a time:
`python scripts/derive_canonical_task_registry.py --apply --request <request_id>.json`.
That command stages the canonical transition, requires its verifier to return `ALLOW`, and
only then writes the derived files. The registry maintainer remains responsible for ensuring
the request observes the current Registry generation before applying it.
