# Site heartbeat receipt refresh

SITE-HEARTBEAT-RECEIPT-REFRESH-001 • PROPOSED • Goal prompt 13/20 • 2026-12-25

[Run 2284](https://github.com/StegVerse-Labs/Site/actions/runs/51850965188/job/160303455914) failed after ten network unit tests passed. The collector reported five recoveries. The validator found ten on disk. Simulating five failed public fetches reproduced that discrepancy. [Artifact 17874080871](https://github.com/StegVerse-Labs/Site/actions/runs/51850965188/artifacts/17874080871) confirms HTTP 503 Backend.max_conn reached for AdmittedCode, Data-Continuation, formalism-tests, StegVerse-002 and StegVerse-org. The [original-code rerun](https://github.com/StegVerse-Labs/Site/actions/runs/51850965188/job/160307120871) verified ten recoveries and 30 receipts without a state change. It did not exercise the patch.

Keep the existing [Site network handoff](https://github.com/StegVerse-Labs/Site/blob/main/docs/HEARTBEAT_RESPONSE_MIRROR_HANDOFF.md). Preserve the 14-organization denominator and never infer fresh contact or authorize work from historical evidence. Revalidate the outbox and all three linked receipts, retain explicit retries and reject tampering. Do not change workflow triggers, the independent validator or committed evidence.

## Current candidate for review

[Version 3](evidence/site-heartbeat-refresh-2284/Site_Heartbeat_2284_v3.patch) addresses KV__1841. SHA-256 `f6da9ad3dd4fcbfff1b610bae9c512b3eaf86dc00a83b0cd6008d83e32e942ae`. Apply only this complete patch to a clean Site checkout. V1 and v2 remain historical evidence. The [owner intake](https://github.com/StegVerse-Labs/.github/pull/3647#issuecomment-8078429445) predates v3. Reconcile the original materialization and verify native authority covering this exact revision, the same four paths and a current worker claim and fence before Site edits. No authorization may be inferred from publication.

For an exchange with no local evidence and no prior verification, a public 404 at either fetch stage marks just that node RETRY. Other nodes continue. The next scheduled run retries the pending exchange. A missing previously verified receipt, partial local chain on 404, HTTP 403 or 410, malformed evidence or invalid links stop the import. A new exchange can be pending while a prior rechecked chain still contributes to historical coverage.

At Site `28e9fefc17b25bbe36e96e7739226793da78d44c` all 41 local replay inputs matched. V2 failed both first-contact fetch stages and the new-exchange scenario. In a clean replay v3 passed 30 tests including seven new regressions, the unchanged validator and all 256 HTTP 503 combinations. First contact yielded nine current recoveries and one retry, then ten on publication. An established node awaiting a new exchange had nine current recoveries and ten historical recoveries. The 503 matrix left all 30 receipts unchanged. Expected collector blob `c4533175f823dbaddc95f2c22eeeb54d47983083`. Site CI, protected merge, hosted patched main and discharge are outstanding.

## Historical v2 review

[Version 2](evidence/site-heartbeat-refresh-2284/Site_Heartbeat_2284_v2.patch) has SHA-256 `79c7a657932ff9950c81e93d247441bf2f5c5dd9f6d664091c30fb66858b0928`. It replaces v1 for consideration. Apply it to clean Site source. Do not stack the patches. The [owner request](https://github.com/StegVerse-Labs/.github/pull/3647#issuecomment-8078429445) predates v2. Verify that the native admission and current worker claim and fence cover v2 before Site work. Any authorization limited to the original digest requires reconciliation.

CC-A review KV__1839 identified two gaps. Version 2 stops on HTTP 403, 404 and 410 and rejects malformed JSON, certificate errors and a partial response that contradicts stored evidence. It revalidates the complete local chain on transient failures including a connection reset, remote disconnect or incomplete read. A refresh failure remains visible in the report. A persistence run may commit a changed import report on outage and recovery.

All 41 replay inputs matched Site `90b0c1697030ef29dc38fb984e7e92774e2148ee` byte for byte. In an isolated checkout, v2 applied cleanly and passed 23 tests, the independent checker and 256 simulated HTTP 503 scenarios. All 30 receipt files stayed unchanged. Expected collector Git blob after applying v2 at that revision is `02c9661b048db467132accb7bced619dc8fbe081`. [Scheduled run 2285](https://github.com/StegVerse-Labs/Site/actions/runs/51857921297/job/160325861788) tested the original code. Patched Site CI, merge, main verification and canonical discharge remain open.

## Replay and admission

[Registration #3645](https://github.com/StegVerse-Labs/.github/pull/3645) merged at bb55c2d1d63d73721ac14ed0f0c96b6cabdb44d6. G435 has COSV 10100000110000 and null claim and fence. [Historical v1](evidence/site-heartbeat-refresh-2284/Site_Heartbeat_2284.patch) SHA-256 `60b22702880b3fe7375aefd0d4a287aa95f83b72638344c4633a17aa6531578c`. This directory stores review evidence only. No Site edit or promotion is authorized here.

The 41 relevant Site files matched the local snapshot at Site `eaf4d2935e871b0af26b1acabafc9b5e3106c91f` after ignoring trailing whitespace. With the archived outage pattern, the original code reproduced the five-versus-ten drift and the candidate verified ten with five pending refreshes. All 19 tests passed. The [matrix](evidence/site-heartbeat-refresh-2284/matrix.py.txt) exercised 128 outage subsets at each of two fetch stages, including reconnects. All 256 passed the unchanged validator and preserved 30 receipt files byte for byte.

Replay v3 in a disposable Site checkout at `28e9fefc17b25bbe36e96e7739226793da78d44c`. Set EVIDENCE to the absolute path of this repository's `docs/evidence/site-heartbeat-refresh-2284` directory. The matrix writes generated state in the checkout.

```sh
set -eu
git apply --check "$EVIDENCE/Site_Heartbeat_2284_v3.patch"
git apply "$EVIDENCE/Site_Heartbeat_2284_v3.patch"
python -m unittest tests.test_collect_heartbeat_response_receipts tests.test_heartbeat_response_network
python scripts/check_heartbeat_response_network.py
python - < "$EVIDENCE/matrix.py.txt"
```

The repository builder generated [TASK_INGRESS](evidence/site-heartbeat-refresh-2284/request.json) and its [payload](evidence/site-heartbeat-refresh-2284/payload.json) for `SITE-HEARTBEAT-RECEIPT-REFRESH-001`. Packet `CW-f9e600373ce24d82622d5a71` has no transport or execution authority. The request's queue label describes intent only. No authenticated queue insertion is evidenced.

The custody owner must verify current task and packet freshness, bind TV/TVC relay authorization and the origin's recorded emission, and return an Interlock/InTr admission plus WorkerCoordinator claim and fence bound to this task. The CLI alone injects neither verifier. Check for an existing disposition before retry. Scope the Site pre-work claim to the collector, collector tests, README and heartbeat network handoff. Recheck Site main before integrating. Require exact-head Site CI, merged main collector evidence and canonical reconciliation before closure.
