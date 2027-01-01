Discharge is a filed receipt in the coordination folder. An in-chat summary discharges nothing.

# EOS review round 02 registration

EOS-PATENT-PACKET-REVIEW-002 is PROPOSED, COSV 10100000110000. This registration grants no execution, acceptance or filing authority. [Round terms](https://github.com/StegVerse-Labs/.github/issues/3657#issuecomment-8273750297) govern the independent review.

## What failed

[Preparation](https://github.com/StegVerse-Labs/.github/actions/runs/53092977724), [first review](https://github.com/StegVerse-Labs/.github/actions/runs/53092987703) and [second review](https://github.com/StegVerse-Labs/.github/actions/runs/53093157935) each failed registration verification on main. The seal schema and two finish fields were invalid. The preparation digest also no longer matched its edited scope. Both reviews require structured task dependencies.

Round 02 is a new identity. The earlier digest remains a source reference. Its submitted record repeated round 01 evidence requirements and diverged from its own sealed round 02 scope. The candidate uses the round 02 evidence list consistently, including E5 and the GCAT digests. The author response now has an explicit predicate in both lists per [the accepted wording](https://github.com/StegVerse-Labs/.github/pull/3687#issuecomment-8275165054). Validation of this request does not discharge the review.

## Order and replay

Keep #3687 in draft. Never merge it into #3685's branch. The candidate uses #3685 at 0b76767c as its proposed predecessor, G440 with 247 rows. G439 lacks EOS-FORM-BUILD-001. Once the parent lands, coordinate with #3639, check for existing identities, retarget to main and regenerate only missing registrations on the actual predecessor. Preserve the current title and digest references. Keep both suite folder IDs out of the changes.

Set BASE to the pinned predecessor checkout. Run these checks from the candidate checkout.

```sh
set -eu
dir=control/canonical-task-registration-requests
set -- "$dir/eos-patent-prep-001.json" "$dir/eos-patent-packet-review-001.json" "$dir/eos-patent-packet-review-002.json" "$dir/eos-patent-packet-review-003.json"
python scripts/registration_chain_verify.py --base "$BASE" --head . "$@"
python scripts/goal_scope_seal.py check --base "$BASE" --head .
python -m unittest tests.test_canonical_task_registration_transition tests.test_registration_chain_verify
```

When rebuilding all four, set each observed generation to the actual predecessor and add --write to the batch command once. Verify again without it. Check all prior rows, the four proposed records and their sixteen identity files plus the aggregate. Require independent review and hosted checks against the integration base, then read back main. The separate ratchet failures remain outside this change.

[Review round 03](EOS_PATENT_PACKET_REVIEW_003_MIRROR_HANDOFF.md) joins the four-request batch. Its handoff describes the read-only replay and the scope corrections.
