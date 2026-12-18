# Workspace offload · registry derivation

Discharge is a filed receipt in the coordination folder;
an in-chat summary discharges nothing.

Goal Task ID: WORKSPACE-OFFLOAD-001  
Registry state: PROPOSED (G428), COSV 10100000110000  
[Record](../data/canonical-task-records/WORKSPACE-OFFLOAD-001.json) · [Build claim](https://github.com/StegVerse-Labs/.github/issues/3507#issuecomment-7842940198)

CODEX-R011 owns the item 5 tooling proposal only. Coordination retains live derivation and merge. One qualifying prompt observed here. Prior cumulative count unverified. No checkout fence, admission or release.

Item 4 remains with Copilot for repair at [PR 8](https://github.com/StegVerse-Labs/kv-workspace-app/pull/8). After a corrected head, independently claim on #3507 and run the suite and served 291-entry witness replay. [PR 3575](https://github.com/StegVerse-Labs/.github/pull/3575) merged at 7893e301 with the A04 term.

Absence requires another lane operating the function with replayable evidence of coordinator VM downtime. Historical replay alone cannot discharge it.

## Run from a clean, trusted checkout

Use a request observed at the current registry generation. Choose a new path outside the checkout with an existing parent.

```sh
python3 -B scripts/derive_registry_candidate.py --request "$REQUEST" --out "$NEW_PATH"
python3 -B scripts/canonical_task_registration_transition.py verify --request "$NEW_PATH/request.json" --head "$NEW_PATH/candidate"
```

For a known legacy seal, add `--repair-legacy` to the first command only. Review the staged request diff and repairs in the receipt. This uses #3577 conformance, never changes the observed generation, and grants no authority. A stale request needs a fresh observation. Resolve any collision or other refusal through the existing registrar process. No ruling override is supplied.

Only exit 0 with receipt.json and all three ALLOW receipts counts. The candidate contains derived files only. Discard any incomplete directory. Verify against the same clean checkout. Keep the original request, checkout SHA, staged request and receipt with the replay. No automatic git writes, merge or live registration.

## Historical replay

From this branch with full git history, copy current tooling into an isolated predecessor fixture. Use Python 3.11 or later.

```sh
set -eu
tmp=$(mktemp -d)
git archive ebd52e9baaa7f476cfc08f80ef4cea203bc0df51 data control | tar -x -C "$tmp"
git archive HEAD scripts schemas tests/test_derive_registry_candidate.py | tar -x -C "$tmp"
python3 -B "$tmp/tests/test_derive_registry_candidate.py" -v
```

R011 ran five tests using a focused reconstruction from GitHub blobs of the necessary G427 inputs and current scripts. The full archive command above is the operator reproduction path. Original request SHA-256 a6cdccc34edcda06c7c2ef2fd5f9669a293c77db4923254c5e76e2c5d8114505. Staged request SHA-256 23f3eb5d317a972535ab5954f00632115259fb284754da4431d21799714925dc. All five generated Git blob IDs matched the merged G428 files. Aggregate SHA-256 234ed70831d6545495a21811a18ed138ae81f9ae09183363c5399ba814abb795. On other generations the historical test skips and refusal tests still run.
