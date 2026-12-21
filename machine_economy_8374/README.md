# 8374 receipt record

This checkout carries the initial 8374 home at `machine_economy_8374/`. It
provides a deterministic, standard-library-only receipt ledger: Git records
the append-only `receipts.jsonl` file, and readers derive current counts by
folding that record when queried. There is no server, polling loop, scheduled
workflow, or heartbeat-triggered action here.

Append one submitted crossing receipt using only a request digest:

```python
from machine_economy_8374 import append_crossing

append_crossing(
    "data/machine-economy-8374/receipts.jsonl",
    {"request_sha256": "<public request digest>"},
    "NON_ALLOW",
    "NOT_YET_AUTHORIZED",
)
```

Read current state from the record:

```python
from machine_economy_8374 import fold_receipts

state = fold_receipts("data/machine-economy-8374/receipts.jsonl")
```

Every call to this ledger is retained as an `ALLOW` or `NON_ALLOW` receipt.
The stored disposition is the submitter's assertion, not authorization,
settlement, or proof that a holder signed. The request input is limited to one
SHA-256 digest; raw request contents, identity fields, and free-form reason
text are not retained. The ledger verifies only JSON shape, sequence, hash
linkage, and tamper evidence. It does not carry or use the legacy endpoint
source, payment credentials, warrant keys, SKAP sealed material, participant
personal information, or an external runtime.

This is a source-carriage and record/fold primitive, not the operational
endpoint or an absence-test result. No coordinator-VM-down operation has been
demonstrated. A future integration must preserve holder-controlled receipted
acts, public readback, and the two-workflow rule for any app repository; it
must not add a standing server or wall-clock poller.
