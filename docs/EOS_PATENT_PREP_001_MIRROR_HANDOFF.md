Discharge is a filed receipt in the coordination folder; an in-chat summary discharges nothing.

# EOS patent preparation registration

This proposal repairs the manifest from [run 53067034796](https://github.com/StegVerse-Labs/.github/actions/runs/53067034796). The failure belongs to SUITE-GEN-AUTOMATION-AND-FAILED-ACTIONS-001 item B. The requested identity is EOS-PATENT-PREP-001, PROPOSED, COSV 10100000110000. Registration grants no claim, fence or execution authority. The filing decision remains outside this change.

## Predecessor and scope

The original request on main at 44824343 fails schema validation. The corrected seal retains the exact goal, predicate and acceptance test. The finish point adds a non-author readback procedure and E0 mode. G439 lacks EOS-FORM-BUILD-001. Keep that root correlation intact. [PR #3685](https://github.com/StegVerse-Labs/.github/pull/3685) supplies it in the proposed G440 with 247 rows. The reviewed [suite notice](https://github.com/StegVerse-Labs/.github/issues/3657#issuecomment-8269720969) identifies the manifest. Registration does not certify its contents.

## Integration

Land the parent first. Retarget the proposal to main and check the live predecessor. If #3639 or any other batch has landed, refresh the observed generation and derive all outputs again against that base. Do not replace unrelated rows. The following checks use a clean base checkout identified by BASE and the proposed checkout as the working directory.

```sh
set -eu
request=control/canonical-task-registration-requests/eos-patent-prep-001.json
engine=scripts/canonical_task_registration_transition.py
python "$engine" plan --base "$BASE" --request "$request"
python "$engine" verify --base "$BASE" --head . --request "$request"
python scripts/goal_scope_seal.py check --base "$BASE" --head .
```

For a changed base, use the engine's apply mode on a clean successor before verify. Require independent review, hosted checks and merged registry readback before closing the failure. Verify the existing rows are unchanged, the new row equals its record and all four new identity files match the derivation. Coordination and review stay on [#3657](https://github.com/StegVerse-Labs/.github/issues/3657).
