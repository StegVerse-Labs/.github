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


## Current-state cursor — CODEX-R015 (2026-12-19 UTC)

This append supersedes the review-pending and first-landing clauses above; the historical replay record is preserved unchanged.

- Item 5 tooling: [PR #3581](https://github.com/StegVerse-Labs/.github/pull/3581) merged at `7145d29d2f3835e768da7ae1ecbdf5703fb6f6c8`, exact reviewed head `8a4e9c0146872d3a36fdc517860d3a6f7ad93904`. [PR #3580](https://github.com/StegVerse-Labs/.github/pull/3580) closed unmerged as the superseded route. [ClaudeChat R16](https://github.com/StegVerse-Labs/.github/pull/3581#issuecomment-7852509602) independently concurred on the reviewed head at static grade with recomputed fixture pins. [Coordination S760-R012](https://github.com/StegVerse-Labs/.github/issues/3507#issuecomment-7852696782) reports five successful check-runs, six of six derivation tests, 47 of 47 transition/seal tests, invariant PASS and seal ALLOW on the merged checkout. These are attributed receipts, not new CODEX execution or self-approval.
- [Coordination S760-R014](https://github.com/StegVerse-Labs/.github/issues/3507#issuecomment-7861589895) reports the main-tip survey at `603cbcfd7d2f9c3c7b3040232041d996f0dfc280` (G429, 226 tasks): 71 requests, zero current-generation ALLOW candidates. The book-set and StegCoin requests remain schema-invalid; neither sealed scope is edited here. Historical simulation successes are not live candidates.
- **Remaining acceptance predicate:** OFFLOAD_ITEM_5_VM_DOWN_ABSENCE_TEST_PENDING. A fresh G429-observed admissible request (or the actual current generation when attempted), clean repository checkout, staged candidate, all three ALLOW receipts and independently replayable evidence that the coordinator VM is down while a non-coordinator lane operates the function. Do not shut down services merely to produce an acceptance receipt. No merge or live registration authority follows from derivation. Item 4's historical 291-entry replay remains independent verification of outputs, not absence.
- **Canonical state:** [WORKSPACE-OFFLOAD-001](../data/canonical-task-records/WORKSPACE-OFFLOAD-001.json) remains PROPOSED, claim/fence null. No new registration, release or authority. No rerun of settled producer tests while the failed predicate concerns a live candidate and VM-down operation.
- [Origin repair referral](https://github.com/StegVerse-Labs/.github/issues/3579#issuecomment-7854178855), [R014 release](https://github.com/StegVerse-Labs/.github/issues/3507#issuecomment-7852675692), [R015 bounded documentation claim](https://github.com/StegVerse-Labs/.github/issues/3507#issuecomment-7861850271). Review this append independently before adoption. Cumulative prompt count is not established by receipt aliases; the observed prior CODEX lower bound is four, plus this qualifying R015 entry (at least five).

## F05 portable entrypoint and registry readback

The declared task is `tasks/CANONICAL-REGISTRY-DERIVATION-001.json`. From a clean checkout at the current base, any lane can stage a filed request without the coordinator workspace:

```sh
python3 -B tools/canonical_registry_derivation.py --request "$REQUEST" --out "$NEW_PATH"
```

`$NEW_PATH` must be a new directory outside the checkout with an existing parent. For a known legacy seal, explicitly add `--repair-legacy` and review the staged request and `receipt.json` repairs. The tool does not refresh stale observations. `delta.json` and stdout expose the predecessor and successor generations and hashes, appended row and derived-file hashes; `candidate/` holds the derived files. A nonzero exit is not a candidate for submission; discard any incomplete output. The tool performs no network, git, ledger, or authority operation.

To propose the transition, use the staged request with the existing transition engine's `apply` mode against the same clean base, carry any reviewed request repair into the filed request, and submit the resulting files through the repository PR workflow. Verify against the unchanged base with `scripts/canonical_task_registration_transition.py verify --request <filed-request> --base <base-checkout> --head <candidate-checkout>`. Review the registry diff and receipt; never overwrite another transition or reuse a stale base. After merge, every lane can read the row and generation from `data/canonical-task-registry.json` and the delta from the PR diff. These are registration projections, not a claim, fence, admission, or execution authority.

**CHECKED OUT:** F05 implementation and one current-generation registration candidate.

**DISCHARGED:** Not established.

**EVIDENCE:** Local plan, apply and verify readback for `DIRECTORY-PRESENCE-AUTOMATION-001` against G435 produced G436; the PR carries the generated registry delta. Local tests and a candidate do not establish merge or independent VM-down operation.

**REMAINDER:** An independent lane must run the end-to-end path on the current merged base, provide readback on a principal-controlled surface and independently verifiable evidence that the Muse coordinator VM was down during operation, then file the settlement on the issue. No VM shutdown is performed or inferred here.
