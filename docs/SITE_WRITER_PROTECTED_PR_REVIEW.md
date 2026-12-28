# Site writer migration to protected pull requests

Review for [Labs #3638](https://github.com/StegVerse-Labs/.github/issues/3638). The current enforcement goal covers administrative controls. Each producer owner needs to ratify its workflow and output paths before any Site source change. This proposal records the sequence and replays the transport boundaries offline.

## Pinned source and impact

The inventory uses Site `6bb11d51dac0aaaa2bbd4765d3fbbbb908cc2a54`. Its successor `5aa1f640c7f554b3e7d7c64abbed45ae00514530` only modified `data/conectrr-live-status.json`. The preceding direct VA evidence update and the Conectrr status commit both carried CI-skip markers. Public effective branch rules and repository ruleset listings were empty at readback. The [source comparison](https://github.com/StegVerse-Labs/Site/compare/6bb11d51dac0aaaa2bbd4765d3fbbbb908cc2a54...5aa1f640c7f554b3e7d7c64abbed45ae00514530) isolates the actual Conectrr status write.

| Producer | Paths currently staged | What the owner must preserve or change |
| --- | --- | --- |
| `conectrr-live-verification.yml` | `data/conectrr-live-status.json`, `data/conectrr-session-goal-inventory.json` | Bind the receiving publication observation to the selected Pages run. The current anti-loop decision looks at a commit-message prefix. Bind suppression to the verified merged producer PR and exact outputs so ordinary CI can run and publishing its result does not recursively generate another update. Keep receipt/artifact reporting on refusal. |
| `va-document-evidence.yml` | `data/va-claim-assistant/document-evidence-validation-receipt.json` | Preserve the public synthetic evidence boundary and existing validator and artifact. Propose an update only for a substantive change in the validated result. Keep VA document data out of the transport. |
| `development-without-domination-publication.yml` | `papers/development-without-domination/` | Pin the exact generated files and their hashes per payload. Its push path includes its output directory. Split source inputs from generated writes before registering the write route, and replay both trigger cases. Preserve the publication owner’s separate review. |
| `autonomy-telemetry.yml` | `data/autonomy/` | Preserve the FAIL result and retry-state evidence even when a failed runtime requires review. Backend policy, taxonomy and inputs share this directory with outputs, so use the exact independently reviewed output list. Do not reclassify a runtime failure as a green required check. |
| `tidc-task-coordinator.yml` | `data/tidc/coordinator/latest.json`, `data/tidc/source-work/active.json` | Generated `active.json` is covered by the producer’s push selector. Exclude that generated transition at the source, retaining source-work and receipt input validation. |
| `reconcile-tidc-source-expansion.yml` | `data/tidc/source-expansion/seed-source-expansion-plan.json`, `data/tidc/work-queue.json`, `brain_reports/tidc_source_expansion_reconciliation.json`, `data/tasks/` | Bind exact permitted `data/tasks/` records, not the directory. Its generated plan and queue can trigger itself and the internal advance workflow. Reconcile sequence and before-state hashes with the advancement owner. |
| `advance-tidc-internal-work.yml` | `data/tidc/`, `brain_reports/tidc_internal_advancement_receipt.json` | Include this writer even without a CI-skip marker. Serialize overlapping TIDC writes by the same governed output scope, and require recomputation on a changed base. Preserve non-halting work evidence, receipts and authority fields. |

A static scan identified 26 active workflow files containing a shell Git-push command. Seven are in the table. Four explicitly stage a review or support branch: Executive Rhetoric Ledger sync, the two HIL review writers, and TASK-0011 source transport. The other 15 require separate owner inspection before repository-wide no-bypass activation. CFP is a confirmed additional direct-main writer at `cb555ca2`. Other candidates include heartbeat response, HIL proof/import/readiness, session orchestration and project intake, repository tasks, StegGate progress, and VA PII realignment. The scan covers literal shell pushes. The owner must also inventory API-mediated or externally held write routes from authenticated repository and App records.

## Reuse Site’s existing review route

Site’s [Executive Rhetoric Ledger sync](https://github.com/StegVerse-Labs/Site/blob/6bb11d51dac0aaaa2bbd4765d3fbbbb908cc2a54/.github/workflows/sync-executive-rhetoric-ledger.yml) already opens or updates a PR targeting main. The [HIL direct-ingress workflow](https://github.com/StegVerse-Labs/Site/blob/6bb11d51dac0aaaa2bbd4765d3fbbbb908cc2a54/.github/workflows/hil-direct-ingress-worker.yml) shows the isolated non-forcing branch and review pattern. Reuse those primitives. Executive Rhetoric Ledger’s current force-with-lease on a review branch and broad repository workflow token are outside this design.

1. Select a producer event and exact current main SHA. Persist the producer’s existing artifact and validation outcome. Bind the source event ID, input and output hashes, authorized path set, branch, live claim/lease/fence, and batch identity before staging. Dedupe identical results using the existing receipt route. Empty output changes open no branch or PR.
2. Compare staged regular-file paths and before/after blob IDs with verified producer output and the authenticated claim’s exact permitted delta. Refuse unexpected directories, deletions without explicit authority, symlinks, duplicate batches, stale bases, or a competing branch owner. Preserve original evidence; rebuild on the new base rather than replaying old output by rebase.
3. Use the existing admitted, non-forcing branch transport to create or reuse only the exact review branch for that batch. Reuse the existing PR for retries. Give the transport no administrator or bypass role. The current HIL and Ledger workflow token is evidence of a review route, not evidence that mandatory CI runs unattended. GitHub documents an approval step for workflow-token-created PR events. Use an existing verified App installation authorized for the bounded transport if available. Otherwise use the existing repository workflow-approval path on an authorized review seat. No new token or runtime is part of this review. [GitHub workflow token event behavior](https://docs.github.com/en/actions/concepts/security/github_token)
4. Before rollout, prove both event directions in an isolated replay. A source input still invokes its producer, and merging a generated output does not invoke an unbounded cycle. Require independently reviewed serialization for overlapping TIDC outputs and separate producer-vs-validator permissions.
5. Before no-bypass activation, require effective owner-protected workflow definitions, distinct always-present trusted check identities, genuine successes for the exact event checkout, and authenticated branch rules with no bypass. Check the latest head plus its tested merge-tree parents. Exercise missing, stale, red, skipped, neutral and wrong-issuer controls without landing invalid source. Then verify one eligible exact-head merge and the corresponding main Bootstrap run. The existing Bootstrap automation owns #1760/#1761. [GitHub ruleset controls](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets)

## Offline replay

Run `python3 docs/evidence/site-merge-gate/replay_writer_review.py /path/to/pinned/Site`. Nine source assertions cover the seven writers and two existing review routes. Eight disposable-Git cases cover a clean proposal, no-op, stale base, direct-main destination, missing exact grant path, operational trigger overlap, unexpected workflow path and non-regular content. The repository main ref stayed unchanged in the fixture. The existing exact-SHA workflow patch applied at the pinned Site source and the checksum-verified package’s 12 ruleset builder/readback unit tests passed offline. Fixture results describe the proposed boundaries. Hosted producer transport, administrator enforcement and protected Site merge require the actual scoped review and live evidence.

### Replay generated-output events before migrating the writers

The trigger replay reads the actual workflow definitions from Site `07bf672efa7720f83051574a0ceabd42b5d927c3`. All 54 workflow Git blob IDs matched the pinned tree. The next observed main `c6b22336de6dede82b883ea319011fc1277391e7` only changed five SKAP-related records.

| Producer | Result from the pinned selectors | Candidate for owner review |
| --- | --- | --- |
| Conectrr | The exact selector selects a successful main Pages run carrying an ordinary reviewed-merge subject. It suppresses the old status commit by prefix. | Resolve the Pages run to the exact merged producer PR and permitted output delta. Suppress the repeat verification only with that verified linkage. Preserve manual dispatch, failure and non-main behavior. |
| VA evidence | The evidence receipt alone misses the push filter. The published synthetic fixture still matches, including a mixed input/output change. | Preserve the existing exact input list and evidence artifact. |
| Publication | A status or mirror receipt change selects the workflow on push and PR. The PR event currently excludes the write step. | Place exact exclusions for the two generated receipts last in the push filter after publication-owner review. Preserve PR validation. A PDF part or a mixed input/output change still selects push. |
| Public Autonomy | A retry-state update alone misses the push filter. The freshness policy still matches in a mixed batch. | Keep the input list and public failure artifacts. Check every proposed generated path before staging. |
| TIDC coordinator | Its own active-state update selects the workflow again. | Verify that the active-state projection is producer-owned before excluding that file. Keep source receipts and other input under source-work selected. |
| TIDC reconciler and internal advance | Their generated seed plan and queue select both workflows. The shared queue also carries input state across the two producers. | Keep the shared selectors until both owners ratify dependency ordering and exact producer provenance. Use the same governed serialization scope and recompute from current main. An unconditional exclusion can drop legitimate input. |

Run `python3 docs/evidence/site-merge-gate/replay_writer_trigger_paths.py /path/to/pinned/Site` with PyYAML. The replay passed 21 path and review-event cases and six runs of the existing Conectrr selector shell block in a disposable directory. The publication and coordinator exclusions are in-memory candidates. The replay covers the exact paths and trailing `/**` in these selectors. Hosted CI delivery, upstream load, and operational convergence remain acceptance checks for the approved Site change. [GitHub path filter semantics](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#onpushpull_requestpull_request_targetpathspaths-ignore)

### VA document evidence writer candidate

Pinned Site main `663ff41e4c5492577f3b6b3fd1fd4f63ac76a4f5`. The [next observed main](https://github.com/StegVerse-Labs/Site/compare/663ff41e4c5492577f3b6b3fd1fd4f63ac76a4f5...1e90e256591242eb586920ebc38d3b6d44e951cc) preserves all replay inputs. The VA writer commits `22bba313`, `93beb4e4` and `84096e7e` carry the same validation result, assessment digest and authority flags. Their observed timestamps and derived receipt digests changed.

The [Site source patch](evidence/site-merge-gate/va-document-evidence-protected-review.patch) keeps the public synthetic fixture validator and its original run receipt artifact. It removes the direct commit and push, uses read-only checkout pinned to the event SHA, and emits a patch only for a changed result. The review artifact carries the exact single receipt path, before and after SHA-256 values, patch digest, workflow run and attempt, and tested base. The transport must independently verify these values against the original run and current main, then stage the receipt under a valid branch claim. Route adoption through the [VA document owner](https://github.com/StegVerse-Labs/Site/issues/116) and the [existing protected-PR transport](https://github.com/StegVerse-Labs/Site/blob/663ff41e4c5492577f3b6b3fd1fd4f63ac76a4f5/.github/workflows/hil-direct-ingress-worker.yml#L104-L116). Keep VA private-document fanout outside this change.

Run `python3 docs/evidence/site-merge-gate/replay_va_document_evidence_review.py /path/to/pinned/Site` with PyYAML. The replay applies the source patch, validates the workflow and shell, proves timestamp-only runs produce no patch, and tests a changed passing synthetic result, a mismatched checkout, a corrupt digest, a symlink and a single-path patch round trip with an unchanged ref. The previous candidate was reconciled with the [new VA review return](https://github.com/StegVerse-Labs/.github/issues/3638#issuecomment-8115249235), whose source patch and replay bytes matched their published SHA-256 values. Fresh Site pin `fce0d9361f17d0e8af44899b3a1771ec138916fb`: all nine inputs match the current tree; only the receipt blob advanced (same result and authority flags). This update retains the prior exact event checkout, symlink refusal and before/after digests, explicitly propagates the validator pipeline exit, retains the verified raw receipt if patch preparation fails, rejects non-PASS and non-false authority flags even with a valid digest, and requires the patch preparation and raw artifact upload to succeed before patch upload. The expanded disposable replay runs the failing validator in bash without implicit pipefail, checks raw artifact conditions, rejects each flag and FAIL with a recomputed digest, and exercises a non-main branch push plus stale-base precondition on a temporary bare Git remote. This is source and local replay evidence, not a hosted Site run, verified writer admission or independent P4 decision.

Reconciled patch SHA-256 `a6ccb94cc10f68ee74e1d945d0b0dbe513622c1cf64b51667541c7970095521a`; replay SHA-256 `9b1b8d5d560e1501ae2fc429f1b9a7e769ba86566f778ec066a3507ac8c971e5`. This candidate remains on the existing source review draft, not a second route.

### Pin the executable Actions used by the required checks

The [joint Site candidate](https://github.com/StegVerse-Labs/.github/issues/3638#issuecomment-8119636745) binds checkout to the event SHA. Handoff and Heartbeat still use seven external action references through moving major-version tags. The **same** three Actions were resolved from the official repositories and their commits were read back, so the pin does not change the version selected at review time. Bootstrap has no external Action invocation.

| Action | Observed tag | Review pin |
| --- | --- | --- |
| [Checkout](https://github.com/actions/checkout/commit/11d5960a326750d5838078e36cf38b85af677262) | `v4` | `11d5960a326750d5838078e36cf38b85af677262` |
| [Setup Python](https://github.com/actions/setup-python/commit/a26af69be951a213d495a4c3e4e4022e16d87065) | `v5` | `a26af69be951a213d495a4c3e4e4022e16d87065` |
| [Upload Artifact](https://github.com/actions/upload-artifact/commit/ea165f8d65b6e75b540449e92b4886f43607fa02) | `v4` | `ea165f8d65b6e75b540449e92b4886f43607fa02` |

With the published joint patch applied in a disposable Site tree, generate and check the source supplement with the [offline replay](evidence/site-merge-gate/replay_required_check_action_pins.py).

```bash
python3 docs/evidence/site-merge-gate/replay_required_check_action_pins.py /path/to/joint/current > /tmp/site-action-pins.patch
git -C /path/to/joint/current apply --check /tmp/site-action-pins.patch
sha256sum /tmp/site-action-pins.patch
```

The 3-path supplement changes the two workflows and their G17 source hashes. Patch SHA-256 is `91b22c434dc4c14007964eb98449fc82bee5f9954fb0f8bdfc5d3888bee4d16e`. The parsed workflows are identical after normalizing the seven expected references. Five changed-input controls refuse workflow or registry drift. The full joint source replay passed again, including all ten G17 rows, current/stale checkout cases, concurrency isolation and all seven writer cases. Both existing ruleset suites passed all 24 cases. Six source Git blobs were verified on Site `4eae22acd20efc61c66c06c44fe6fa13d5521275`. The three live workflow blobs still match the original joint patch base.

The [GitHub rule-source readback](https://github.com/StegVerse-Labs/.github/issues/3638#issuecomment-8120770009) and these Action pins cover different inputs. Before relying on the combined candidate as a required gate, the existing owner must independently bind repository-local validators and their imported executable dependencies to reviewed source, verify the exact event checkout and both tested parents, and exercise refusal of missing, red, stale, skipped and neutral checks under the effective rules. Public readback on the observed Site tip showed no active main rule and no exact-tip push run. This source review has no Site installation, gate activation, or production authority. [GitHub Action pinning guidance](https://docs.github.com/en/actions/reference/security/secure-use#using-third-party-actions)

### Verify the reviewed test tree and the landed tree

The [readback replay](evidence/site-merge-gate/replay_tested_site_merge.py) binds the whole Git tree, including repository-local validators, imported files and configuration, to the reviewed checkout. Review the validator source and dependencies before approving that tree. GitHub runs a `pull_request` workflow against a test merge by default. The workflow run's PR head field and the event checkout SHA can identify different objects. Use the checkout SHA observed by the trusted, event-pinned workflow and confirm that GitHub's current test merge has the approved base as its first parent and the approved PR head as its second parent. [GitHub pull-request event semantics](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request)

Run this replay from the trusted review copy. From the existing reviewer decision and the trusted checkout results, record `repository_id`, `pull_number`, `bootstrap_workflow_id`, `base_sha`, `head_sha`, `tested_sha` and `tree_sha` in `approved.json`. Review exact tree and workflow bindings through the existing independent review. Fetch the pull request, test merge Git commit and `refs/heads/main` from the original GitHub API. Keep the existing issuer, effective rules, exact hosted check conclusions and authority verifications as separate prerequisites.

```bash
python3 docs/evidence/site-merge-gate/replay_tested_site_merge.py \
  --approval approved.json --pull pull.json --tested test-merge.json --main-ref main-ref.json
```

After the ordinary two-parent protected merge, refresh the pull request and main ref and add `--landed landed.json --bootstrap bootstrap-run.json`. Use the native Git commit response for the landed commit and the native Actions workflow-run response for Bootstrap. The replay requires the same tree and ordered parents, confirms the merged commit is current main, and requires the approved Bootstrap workflow to be successful on that exact main push. If main has advanced, capture and verify the new current-main state separately. Before publishing any checkout, grant or settlement, independently verify the original issuer and scope of that evidence.

The 12 offline cases cover exact-tree agreement, stale base, moved test merge, wrong PR/repository/head, changed tree or parents and red, skipped, neutral or mismatched Bootstrap results. A read-only replay against [Site #1760](https://github.com/StegVerse-Labs/Site/pull/1760) refused its recorded test merge `19de77675fafa2e40ad456df694b6b7d0e7a1f33`. That Git object has first parent `ac0e7db459179c73ed942f0b93e5d7e938705244`, while the captured main ref was `3cda27dbd6f70872dc25e7f675948609e30fa277`. That observation records a stale-base negative control. Bootstrap repair and any later merge remain on the existing owner's path.

### HIL public page proof writer candidate

This covers a remaining direct default-branch writer from the [joint Site review](https://github.com/StegVerse-Labs/.github/issues/3638#issuecomment-8127931771). The source boundary is the existing [HIL public proof handoff](https://github.com/StegVerse-Labs/Site/blob/70b5a0355d9423e55511c8ea32febdff39b109c4/docs/HIL_RESUME_PUBLIC_PROOF_MIRROR_HANDOFF.md). The five-path [source patch](evidence/site-merge-gate/hil-public-page-proof-protected-review.patch) retains the successful default-branch Pages completion and manual trigger. It pins the observer checkout, verifies the deployment commit is in its history, and removes the direct write. A changed passing run produces a proof-record-only patch. A changed fail-closed proof remains a diagnostic on a failed run. An unchanged proof creates neither artifact.

The authorized reviewer verifies the original workflow and run attempt, the upstream Pages run when present, current main, the three digests and live authority for `data/hil-public-page-proof-latest.json`. The existing scoped Site PR transport can then stage the exact receipt. A stale base requires a fresh eligible observation. Run the replay on a clean checkout of the original Site source with PyYAML available.

```bash
python3 docs/evidence/site-merge-gate/replay_hil_public_page_proof_review.py /path/to/pinned/Site
```

All 5,137 Site source blob IDs and modes matched [Site main `70b5a035`](https://github.com/StegVerse-Labs/Site/commit/70b5a0355d9423e55511c8ea32febdff39b109c4). The checkout, no-op, diagnostic, source digest, changed authority flags, symlink, exact artifact and stale-patch cases passed in disposable Git. The incumbent proof suite, workflow inventory check, single-row inventory and registry checks, and composition apply-check with the filed joint candidate passed. Patch SHA-256 `67ce299b5cd0f3057b56429c82cc1caaaac408704f4cf7e84079aecb7d7bc698`. The existing exact-SHA control patch also applies. Site source adoption and effective rules remain with the existing scoped owners.

## Verify the PR checks for the reviewed base and head

Use the [job readback replay](evidence/site-merge-gate/replay_site_pr_checks.py) with the [tested-tree replay](#verify-the-reviewed-test-tree-and-the-landed-tree). Record `repository_id`, `pull_number`, `base_sha` and `head_sha` in `review.json`. Add a `required_checks` object keyed by the independently reviewed job names. Each value has the numeric `workflow_id` and `app_id`.

Start with fresh authenticated GitHub readbacks. Collect every page of check runs for the reviewed head using `filter=latest`, and every page of repository workflow runs filtered by that head and `event=pull_request`. In `evidence.json` save the combined lists as `check_runs` and `workflow_runs`, and carry the provider totals as `check_total_count` and `workflow_total_count`. A shifting page or repeated ID needs a fresh read. Run:

```sh
python3 docs/evidence/site-merge-gate/replay_site_pr_checks.py --review review.json --evidence evidence.json
```

A required name must occur exactly once. The job must have the reviewed issuer, head and success conclusion. Its GitHub check suite must identify a successful run of the reviewed workflow for the same repository, PR, head and base. A later run for the same reviewed input invalidates an older success. Use the separate checkout log and tested-tree replay to verify the synthetic merge SHA and ordered parents. Effective branch rules and independent review establish merge eligibility.

Nine offline cases passed. The read-only replay matched [Labs #3649’s allocator transition](https://github.com/StegVerse-Labs/.github/actions/runs/52251564762) and refused the ambiguous `validate` name on [Site #1760](https://github.com/StegVerse-Labs/Site/actions/runs/51706355096). These examples exercise the readback logic. The future Site gate uses the independently approved distinct job names.
