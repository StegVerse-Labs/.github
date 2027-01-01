Discharge is a filed receipt in the coordination folder; an in-chat summary discharges nothing.

# EOS packet review registration

The [review round](https://github.com/StegVerse-Labs/.github/issues/3657#issuecomment-8270322059) remains independent of this registry repair. EOS-PATENT-PACKET-REVIEW-001 is proposed with COSV 10100000110000. It depends on EOS-PATENT-PREP-001 under EOS-FORM-BUILD-001. No approval, execution, review outcome or filing is asserted.

## Failure and repair

Under SUITE-GEN-AUTOMATION-AND-FAILED-ACTIONS-001 item B, [run 53070567087](https://github.com/StegVerse-Labs/.github/actions/runs/53070567087) failed step 6 of registration verification for f001d772. Local replay found an invalid seal schema and missing verifier and mode fields. The corrected request uses the existing goal scope seal format and E0 mode. It preserves the original goal, acceptance test, predicate, vector and parent. The dependency is now a TASK object with an unresolved state, retaining the original reference. Its presence as a proposed row cannot establish completion.

G439 lacks both the root and parent. [PR #3685](https://github.com/StegVerse-Labs/.github/pull/3685) proposes the root at G440. The current draft then proposes the preparation followed by three review rounds in a single G441 containing 251 distinct tasks. Each request observes G440. The batch tool resolves their order.

## Replay and integration

Keep the draft separate from the parent branch. Retarget to main after the root is merged. Confirm the actual tip and coordinate with #3639. Use a clean predecessor checkout in BASE and run from the proposed checkout.

```sh
set -eu
dir=control/canonical-task-registration-requests
set -- "$dir/eos-patent-prep-001.json" "$dir/eos-patent-packet-review-001.json" "$dir/eos-patent-packet-review-002.json" "$dir/eos-patent-packet-review-003.json"
python scripts/registration_chain_verify.py --base "$BASE" --head . "$@"
python scripts/goal_scope_seal.py check --base "$BASE" --head .
python -m unittest tests.test_canonical_task_registration_transition tests.test_registration_chain_verify
```

If the base moves, check for existing registrations first. If all four are still absent and the root is present, refresh all four observed generations and regenerate with the same batch command using --write in a clean successor. Recheck the seventeen outputs, unchanged prior rows, scope freeze, generation fence and hosted checks. If some registrations have landed, derive only the missing requests against the new predecessor. Close after non-author review and verified readback on main.

[Review round 03](EOS_PATENT_PACKET_REVIEW_003_MIRROR_HANDOFF.md) joins the four-request batch. Its handoff describes the read-only replay and the scope corrections.
