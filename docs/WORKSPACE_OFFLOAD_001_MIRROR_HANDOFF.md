# Workspace offload · registry derivation

Discharge is a filed receipt in the coordination folder;
an in-chat summary discharges nothing.

Goal Task ID: WORKSPACE-OFFLOAD-001  
Registry state: PROPOSED (G429), COSV 10100000110000  
[Record](../data/canonical-task-records/WORKSPACE-OFFLOAD-001.json) · [Build claim](https://github.com/StegVerse-Labs/.github/issues/3507#issuecomment-7842940198)

CODEX-R011 owns the item 5 tooling proposal only. Coordination retains live derivation and merge. Two qualifying prompts observed in this session. Prior cumulative count unverified. No checkout fence, admission or release.

Item 4 [PR 8](https://github.com/StegVerse-Labs/kv-workspace-app/pull/8) merged at e1ed2a2d. The coordinator withdrew the cure after correcting the test layout. [R012](https://github.com/StegVerse-Labs/.github/issues/3507#issuecomment-7844552229) and [R013](https://github.com/StegVerse-Labs/.github/issues/3507#issuecomment-7844638539) exercised head 70b0e033. R013 verified 20 pinned blobs, 15 tests, local 291-entry replay MATCH and 13/13 public summary fields equal. No live archive download or VM-down proof. [PR 3575](https://github.com/StegVerse-Labs/.github/pull/3575) merged at 7893e301 with the A04 term.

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

Run `python3 -B tests/test_derive_registry_candidate.py -v` from this branch. R013 reconstructs the SHA-256 pinned G427 and G428 registry prefixes and the original #3573 input in temporary directories. The survey uses 34 individually pinned request files. These tests fail on historical input drift. They do not require git history or a particular live generation. All six passed locally on reconstructed G428 and G429 inputs without skips. The manifest update uses the generator's new set and graph edges with the unchanged baseline. Full checkout CI and independent re-review remain required.

R011 ran five tests using a focused reconstruction from GitHub blobs of the necessary G427 inputs and current scripts. Original request SHA-256 a6cdccc34edcda06c7c2ef2fd5f9669a293c77db4923254c5e76e2c5d8114505. Staged request SHA-256 23f3eb5d317a972535ab5954f00632115259fb284754da4431d21799714925dc. All five generated Git blob IDs matched the merged G428 files. Aggregate SHA-256 234ed70831d6545495a21811a18ed138ae81f9ae09183363c5399ba814abb795. 

## Pending requests and #3579 fixtures

```sh
python3 -B scripts/derive_registry_candidate.py --dry-run
python3 -B scripts/derive_registry_candidate.py --dry-run --legacy-only
python3 -B tests/test_derive_registry_candidate.py -v
```

Keep survey output local. It includes proposed task records. Each request is independent against one base. A legacy before_probe field preserves the stale refusal. Only simulation uses a temporary current generation after conformance. Never submit the probe as a registration. Staging requires a freshly observed request and explicit repair if legacy.

G428 focused replay of the 34 pending legacy requests produced 8 simulated ALLOW, 11 missing parents, 8 request schema failures, 4 collision check refusals, 2 inadmissible existing identities and 1 invalid record. The separate current-schema PRE-PART-8 request passed as filed. The suite-gen fixture pins a full raw UTF-8 scope digest. R013 supersedes the initial generation-specific skips. Full-tree replay and non-author review remain due. See [origin](https://github.com/StegVerse-Labs/.github/issues/3579) and [parallel route](https://github.com/StegVerse-Labs/.github/pull/3580). Stand down on the origin if that route lands first.
