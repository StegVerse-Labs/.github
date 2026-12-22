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


## Current-state cursor — CODEX-R026 (2026-12-22 UTC)

- Canonical parent remains PROPOSED, COSV 10100000110000, claim/fence null at G430/227, [main 1914ee67](https://github.com/StegVerse-Labs/.github/commit/1914ee673169ae97bf866eff8ebcc34a3287a6ae), aggregate blob `54f23f802335d337fe47f738a54f4a820948f8a4`. No new authority or admission.
- F01 source-home leg: [Muse carriage](https://github.com/StegVerse-Labs/.github/issues/3507#issuecomment-7938337748), [R025 byte verification](https://github.com/StegVerse-Labs/.github/issues/3507#issuecomment-7938509414), original [22-entry manifest](https://github.com/SV-011/knowledge-chamber/blob/2868896270becb0545934ec50e41fe9e5bdf7c69/MANIFEST.sha256) independently recomputed 22/22. Source only; no chamber state carried.
- F01 import convention repair: [source draft PR 1](https://github.com/SV-011/knowledge-chamber/pull/1), exact head `235fa3c347b0ede1e767753bec3e962ef0f099a9`; [bounded checkout](https://github.com/StegVerse-Labs/.github/issues/3507#issuecomment-7939049041), [review referral](https://github.com/StegVerse-Labs/.github/issues/3595#issuecomment-7939152468). Baseline three synthetic import-isolation checks failed (two assertions and one error); candidate 3/3 pass, existing chamber exercise 19/19 MATCH, 5/5 CLI help, 26/26 candidate manifest, 27/27 Git tree blobs match. Candidate manifest SHA-256 `f0d7ebb4d0198168b2913cbbaf9a688970b7c738f1214e70b91f340e2b687c77`; original manifest preserved. Source README and reproduction commands included. Author validation only; non-author exact-head review and protected merge still due. No live-root access, coordinator shutdown, or runtime custody.
- Remaining predicates: `CHAMBER_ABSENCE_TEST_UNMET` (authorized non-coordinator operation with referral origin demonstrably down); SDK dependency closure missing `stegverse.projection` and `stegverse.capability_install`; F01 registration template invalid/unadmitted per [R391](https://github.com/StegVerse-Labs/.github/issues/3507#issuecomment-7938512025); capability amendment separate. Item 5 absence predicate and all other offload tests remain unchanged. Neither source carriage nor synthetic execution discharges absence.
- Historical prompt accounting: R015 lower bound five qualifying parent prompts; R025 and R026 add two, at least seven of twenty, exact cumulative total unreconciled. This append is a draft proposal; independently review before adoption.

## CODEX-R028 · library discovery proposal

[Checkout](https://github.com/StegVerse-Labs/.github/issues/3507#issuecomment-7950580474) · [amendment](https://github.com/StegVerse-Labs/.github/issues/3595#issuecomment-7935936113) · [review referral](https://github.com/StegVerse-Labs/.github/issues/3595#issuecomment-7950698930)

[Knowledge Chamber draft #2](https://github.com/SV-011/knowledge-chamber/pull/2) at `b93176be807f5185b73c2c6936159b104ea814bf` builds on #1. General inquiries offer a list. Missing names in describe and update offer a refresh. Explicit local approval adds only the packaged descriptions through a replayable pair. The catalog ships empty. Review exact name and ID matching for callers that previously used fragments.

Author evidence on disposable roots includes 15 unit tests, 19 chamber checks, 11 normalized synthetic traces, 28 manifest entries and 29 remote tree blobs. Manifest SHA-256 `01afdcb84308452b83241479ec923dc77ba516bbd6d53cd648fcd1f070855732`. Re-run [the source checks](https://github.com/SV-011/knowledge-chamber/blob/b93176be807f5185b73c2c6936159b104ea814bf/README.md) independently. Host authentication, serialized writes, actual releases, SDK dependencies, source-origin attestation, admission and coordinator-down operation remain open. [R60](https://github.com/StegVerse-Labs/.github/issues/3507#issuecomment-7950594100) identifies the origin-pin gap. Consumer checks cannot certify workspace fidelity.

The G430 parent remains PROPOSED. The conservative CODEX floor is ten qualifying prompts. R015 documents at least five. [R016](https://github.com/StegVerse-Labs/.github/issues/3476#issuecomment-7869804091) checked the #3582 merge, then R025, R026, [R027](https://github.com/StegVerse-Labs/.github/issues/3476#issuecomment-7950575175) and R028 each count once. This corrects the earlier lower bound. The exact cumulative total still needs the authenticated prompt ledger. No checkout fence, release or runtime credit.

## CODEX-R029 · F01 SDK integration candidate

[Checkout](https://github.com/StegVerse-Labs/.github/issues/3507#issuecomment-7957070828) · [source draft #3](https://github.com/SV-011/knowledge-chamber/pull/3) · [artifact receipt](https://github.com/StegVerse-Labs/.github/issues/3595#issuecomment-7957202715)

Head `40a457f56ed022d6218ebd6e9e945b5e94e5f9f6` builds on #2. Both missing imports reproduced. Two pinned SDK candidates resolved them, but four installs reported RECONSTRUCTED even as the installer's standing file displaced the resident's. The generated installer uses a separate capability standing path. No existing roots were migrated.

[Review ZIP](https://drive.google.com/open?id=1QV-OAbrWFKK_neQF245Mu8GutY4C9JoW) SHA-256 `9a2405dbb00a0f6380554e1583fb93951c67e823ea27cef8c240b3e505855d50`. The ZIP contains both SDK inputs in review form. The public builder needs the two original pinned files. Follow the [replay instructions](https://github.com/SV-011/knowledge-chamber/blob/40a457f56ed022d6218ebd6e9e945b5e94e5f9f6/README.md) in a disposable extraction. Author results on Drive readback were 36/36 manifest entries, 5/5 SDK tests, 20/20 unit tests and 19/19 chamber exercise cases.

[CC-A withdrawal](https://github.com/StegVerse-Labs/.github/pull/3614#issuecomment-7957201870) applies to the chamber portions of KV__1794. Retain only its registry observations. Independent non-author review, carrier source attestation, registration, authenticated host integration and the coordinator-down test remain open. G430 PROPOSED. R029 raises the CODEX lower bound to 11 qualifying prompts. The exact total remains unresolved.

## CODEX-R030 · SDK review follow-up

[Checkout](https://github.com/StegVerse-Labs/.github/issues/3507#issuecomment-7964052647) · [source and checks](https://github.com/SV-011/knowledge-chamber/pull/3#issuecomment-7964172868) · [review referral](https://github.com/StegVerse-Labs/.github/issues/3595#issuecomment-7964173731)

[Gemini S1424](https://drive.google.com/open?id=1G5sdKtwteR9AUL7DOBAVNmS6INyeTVrb) and [S1425](https://drive.google.com/open?id=1bPsYyXBjM0sKWEPovwGxYLlxE7tnJOiw) supply bounded static evidence on the earlier objects. [Coordination R045](https://drive.google.com/open?id=1ixIdkgwhj5PpzygqwdqiRxGPOrijTpym) recorded CC-A's withdrawal. Preserve the earlier S1425 scope at 40a457f5. Independent execution remains due.

[Source head 15b7436e](https://github.com/SV-011/knowledge-chamber/commit/15b7436e0ddf4c8288b1c36a3a6489c3de11920e) corrects the EOS package import, unclosed file reads, invalid price handling and payment receipt checks. The generated SDK accepts positive integer micro-USD amounts. A short payment produces a refusal without a payment entry. A lone receipt cannot satisfy a pair.

[Fresh review ZIP](https://drive.google.com/open?id=1Vby37TxmR0_Y0dNKulcdDCQAip9PL1Q1) SHA-256 `4d8301b529e1ac281e06fa7b775ac6340d25165a3bae8d133532c1a7fef5c88f`. Follow the packaged README. Author replay from raw download passed 36 manifest rows, 12 integration tests, 20 unit tests and 19 chamber cases. No live payments, owner actions or state migration. Before adoption, review the new heads independently and preserve base-first order. Source provenance, authorized operation and the absence predicate remain open. WORKSPACE-OFFLOAD-001 remains PROPOSED at G430. CODEX lower bound 12/20 including R030. Exact historical accounting remains unresolved.
