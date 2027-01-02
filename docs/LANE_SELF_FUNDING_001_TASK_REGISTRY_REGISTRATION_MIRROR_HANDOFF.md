# MIRROR HANDOFF -- LANE-SELF-FUNDING-001

Canonical registration request: control/canonical-task-registration-requests/lane-self-funding-001.json
Task: LANE-SELF-FUNDING-001 -- the Build Lanes pay for their own operation from the
resources that already exist, through the machine economy's own revenue.
Observed registry generation: G326. Registration mode: NEW_IDENTITY.
Authority: NONE_REGISTRATION_ONLY -- this request proposes the state row only;
the owner-side transition derives the registry row, generation, and COSV.
Operative text: Ecosystem KV QUEUE__WORK__LANE_SELF_FUNDING__01.md
(Drive 15Ee0wx2PIEEprDX-XEpKzKuScUGya5K9, MD5 125363aa0db62c11b0d264bb13f6261d) -- task, eligibility, and discharge form stand in its
first lines. Scope digest: sha256:5588f9089ee1985ac66887caaa550a9f6cc0b50fc3bc49f0797a39135c6c1048.
Pairing: StegVerse-Labs/.github#3477.

## SF-5 read-only integration

The source under review consumes the existing worker estimator and organization_batch_custody.export_batch. It does not grant authority or publish a production balance. Use scripts/sf5_read.py read_state with the native module, ledger root, exact batch ID, retained observations, canonical lanes and an independently provided origin verifier. Never substitute the self-check fixture for that verifier. The existing owner must validate origin and scope, worker identity and fence at execution, reviewer independence, invoiced usage, settlement finality and nonprincipal evidence. Input consists of canonical-json required evidence of types sf5.bindings, sf5.invoice_controls, sf5.verified_usage, sf5.acceptances and sf5.settlements. One binding references an earlier receipt in the same batch. Cross-batch joins remain outside this reader. Inputs must use consistent currency units, exclude fees already netted from settlements and carry the accounting period. Unknown coverage keeps the month open.

Run python3 scripts/sf5_selfcheck.py at repository root. Synthetic tests carry no economic value. The rail replay takes exact NDJSON bytes, manifest, DCAC records, pinned DCAC head and timezone-aware bounds. Its raw structural observations require comparison with the cure-aware published verifier. Never book paid DCAC links twice or subtract refund requests as proven return transfers. No secrets, private usage exports or provider records belong in this repository. The source review does not establish admission, activation, independent acceptance, or discharge. Usage is matched per invoice, so each `sf5.verified_usage` row carries the `invoice_ref` it is billed on; an account may have several invoices in a period. A writer of these rows calls `check_lanes`, `check_binding` and `check_acceptance` first, because a retained row cannot be corrected.

## State report

[scripts/sf5_report.py](../scripts/sf5_report.py) states what the record supports and names every predicate that still keeps SF-5 from production. Its `production` field is always false, because it cannot authenticate what a caller passes in; activation is a separate owner act. A refunded settlement is owed once however many records name it. An accepted failure is not an accepted task, and a reviewer from the worker's own lane is refused, so each acceptance row carries `reviewer_lane_id`. The optional `sf5.refunds` source holds one row per refunded settlement, OWED or RETURNED, and a returned row needs its own transfer reference. `read_state` always returns `external_net` as unknown, so the payer predicate stays false until an owner supplies that evidence path. Tests: `tests/test_sf5_readers.py`.

## SF-5 receipt delivery

The resident owner passes a complete invoice group with one binding or a list of bindings to [deliver_work](../scripts/sf5_read.py) with the original worker observation, transition context including the carrier-supplied `hb_epoch` verified by the owner for this write, native custody module, exact submission authorization and original evidence verifier. Every usage row carries its invoice_ref. For a shared invoice, supply all events and one total in a single submission. The owner verifies scope for every event and its earlier organization receipt in the same batch. The origin callback accepts (organization_receipt, transition, item). Before submission the first argument is None and the second is the proposed context. The adapter builds canonical JSON evidence and calls the existing organization submission only after both checks pass. It returns the native disposition unchanged. A boundary is not delivery. Do not split a shared invoice, infer event identity from a service name, or replay a submission without retained-receipt reconciliation. Use the existing organization batch reader for readback. No default verifier or runtime trigger is installed.

The reader remains read-only. Production activation requires a separate authenticated decision. Run `python3 -m unittest discover -s tests -p test_sf5_readers.py`. No payment, ledger write, grant or reporting activation is asserted by the source change.
