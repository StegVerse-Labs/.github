"""Verify saved GitHub PR workflow and job readbacks against an owner review manifest."""

import argparse
import json
from pathlib import Path

from replay_tested_site_merge import full_sha, positive_id, require


def verify(review, evidence):
    repository = review["repository_id"]
    number = review["pull_number"]
    base, head = review["base_sha"], review["head_sha"]
    required = review["required_checks"]
    require(positive_id(repository) and positive_id(number), "invalid repository or PR ID")
    require(full_sha(base) and full_sha(head) and base != head, "invalid PR parents")
    require(isinstance(required, dict) and required, "required job names are missing")

    runs = evidence["workflow_runs"]
    checks = evidence["check_runs"]
    require(evidence["workflow_total_count"] == len(runs), "workflow readback is incomplete")
    require(evidence["check_total_count"] == len(checks), "check readback is incomplete")

    def is_review_pr(pr):
        return (
            pr["number"] == number
            and pr["base"]["repo"]["id"] == repository
            and pr["base"]["ref"] == "main"
            and pr["base"]["sha"] == base
            and pr["head"]["sha"] == head
        )

    for name, pin in required.items():
        workflow_id, app_id = pin["workflow_id"], pin["app_id"]
        require(bool(name.strip()) and positive_id(workflow_id) and positive_id(app_id),
                "invalid required job or issuer pin")
        observed = [check for check in checks if check["name"] == name]
        require(len(observed) == 1, f"{name}: required job is missing or ambiguous")
        check = observed[0]
        require(check["head_sha"] == head and check["app"]["id"] == app_id
                and check["status"] == "completed" and check["conclusion"] == "success",
                f"{name}: job SHA, issuer or conclusion differs from review")

        # Match the job to the GitHub Actions run's check suite. A PR can have
        # several runs for the same workflow and head after a base change.
        suite = check["check_suite"]["id"]
        require(positive_id(suite), f"{name}: invalid check suite")
        matching = [run for run in runs if run["check_suite_id"] == suite]
        require(len(matching) == 1, f"{name}: workflow run is missing or ambiguous")
        run = matching[0]
        require(run["workflow_id"] == workflow_id and run["repository"]["id"] == repository
                and run["event"] == "pull_request" and run["head_sha"] == head
                and run["status"] == "completed" and run["conclusion"] == "success"
                and any(is_review_pr(pr) for pr in run["pull_requests"]),
                f"{name}: workflow does not prove success for the reviewed PR and base")
        require(positive_id(run["run_number"]), f"{name}: invalid workflow run number")
        require(not any(
            other["workflow_id"] == workflow_id
            and other["run_number"] > run["run_number"]
            and other["repository"]["id"] == repository
            and other["event"] == "pull_request"
            and other["head_sha"] == head
            and any(is_review_pr(pr) for pr in other["pull_requests"])
            for other in runs
        ), f"{name}: a newer workflow run exists for the reviewed PR and base")
    return "REVIEWED_PR_CHECKS_MATCH"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    args = parser.parse_args()
    try:
        result = verify(json.loads(args.review.read_bytes()), json.loads(args.evidence.read_bytes()))
    except (AttributeError, KeyError, OSError, TypeError, ValueError) as exc:
        parser.exit(1, f"READBACK_REFUSED: {exc}\n")
    print(result)


if __name__ == "__main__":
    main()
