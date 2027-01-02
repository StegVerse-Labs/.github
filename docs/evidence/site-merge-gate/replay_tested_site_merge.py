"""Verify GitHub merge-tree readbacks against independently reviewed Site inputs.

This tool reads JSON from the caller. Retrieve originals on the trusted side of
the review and keep the approval input outside the proposed Site tree.
"""
import argparse
import json
import re
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def full_sha(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}", value) is not None


def positive_id(value):
    return type(value) is int and value > 0


def verify(approval, pull, tested, main, landed=None, bootstrap=None):
    repository = approval["repository_id"]
    number = approval["pull_number"]
    bootstrap_workflow = approval["bootstrap_workflow_id"]
    base, head, tested_sha, tree = (
        approval[field] for field in ("base_sha", "head_sha", "tested_sha", "tree_sha")
    )
    require(all(positive_id(value) for value in (repository, number, bootstrap_workflow)),
            "approval must name the repository, pull request and Bootstrap workflow")
    require(all(full_sha(value) for value in (base, head, tested_sha, tree)) and base != head,
            "approval must bind the full tested Git object IDs and distinct parents")

    require(pull["number"] == number and pull["base"]["repo"]["id"] == repository
            and pull["base"]["ref"] == "main" and pull["head"]["sha"] == head,
            "pull request identity, target or head changed")
    require(main["ref"] == "refs/heads/main" and main["object"]["type"] == "commit",
            "main readback is not the canonical branch ref")
    parents = [base, head]
    require(tested["sha"] == tested_sha and tested["tree"]["sha"] == tree
            and [parent["sha"] for parent in tested["parents"]] == parents,
            "tested checkout differs from the reviewed commit, tree or ordered parents")

    if landed is None:
        require(bootstrap is None, "Bootstrap readback requires the landed commit")
        require(pull["state"] == "open" and pull["draft"] is False and pull["merged"] is False,
                "pull request is not open for ordinary review")
        require(main["object"]["sha"] == base and pull["base"]["sha"] == base
                and pull["merge_commit_sha"] == tested_sha,
                "current base or GitHub test-merge ref moved")
        return "TESTED_TREE_MATCH"

    landed_sha = landed["sha"]
    require(full_sha(landed_sha) and pull["state"] == "closed" and pull["merged"] is True
            and pull["merge_commit_sha"] == landed_sha and main["object"]["sha"] == landed_sha,
            "pull request merge and current main do not identify the same commit")
    require(landed["tree"]["sha"] == tree
            and [parent["sha"] for parent in landed["parents"]] == parents,
            "landed tree or ordered parents differ from the verified test merge")
    require(bootstrap is not None and bootstrap["repository"]["id"] == repository
            and bootstrap["workflow_id"] == bootstrap_workflow
            and bootstrap["event"] == "push" and bootstrap["head_branch"] == "main"
            and bootstrap["head_sha"] == landed_sha and bootstrap["status"] == "completed"
            and bootstrap["conclusion"] == "success",
            "Bootstrap did not succeed on the current landed main commit")
    return "LANDED_TREE_AND_BOOTSTRAP_MATCH"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("approval", "pull", "tested", "main-ref"):
        parser.add_argument(f"--{field}", required=True, type=Path)
    parser.add_argument("--landed", type=Path)
    parser.add_argument("--bootstrap", type=Path)
    args = parser.parse_args()
    try:
        inputs = (args.approval, args.pull, args.tested, args.main_ref, args.landed, args.bootstrap)
        result = verify(*(json.loads(path.read_bytes()) if path else None for path in inputs))
    except (KeyError, TypeError, ValueError, OSError) as exc:
        parser.exit(1, f"READBACK_REFUSED: {exc}\n")
    print(result)


if __name__ == "__main__":
    main()
