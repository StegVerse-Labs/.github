#!/usr/bin/env python3
"""Refuse a Registry row that was not derived from a committed registration request.

The workflow verifies the registration requests a change adds or edits. A change that adds a row
to data/canonical-task-registry.json without touching a request gives that step nothing to check,
so the row's content is never compared with anything.

This check starts from the rows instead. For every task_id in the head Registry that the base does
not have, exactly one committed request must name it and observe a generation at or after the base
tip. Those requests are then verified together by registration_chain_verify.py, which re-derives
every file byte for byte. A change that adds no row is ALLOW.

It does not judge edits to existing rows: other transitions own those. Read-only, no network, no
clock, and no authority is minted (NONE_REGISTRATION_ONLY).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import registration_chain_verify as chain  # noqa: E402

SCHEMA = "stegverse.registry-added-rows-verify/v1"
REQUESTS_REL = "control/canonical-task-registration-requests"


def _refusal(code: str, detail: Any, repair: str) -> dict[str, Any]:
    return {
        "schema": SCHEMA,
        "disposition": "FAIL_CLOSED",
        "failure_code": code,
        "failed_predicate": code,
        "detail": detail,
        "required_evidence_or_repair": repair,
        "retry_entrypoint": "python scripts/registry_added_rows_verify.py --base <live base> --head .",
        "owning_existing_goal": chain.OWNING_GOAL,
        "next_attempt": "on the next push to the change that adds the rows",
        "authority_effect": "NONE_REGISTRATION_ONLY",
    }


def _task_ids(root: Path) -> list[Any]:
    registry = json.loads((root / chain.REGISTRY_REL).read_bytes())
    if not isinstance(registry, dict) or not isinstance(registry.get("tasks"), list):
        raise ValueError("the Registry is not an object with a tasks list")
    return [row.get("task_id") if isinstance(row, dict) else None for row in registry["tasks"]]


def _requests_by_task(head: Path) -> dict[Any, list[tuple[int, Path]]]:
    found: dict[Any, list[tuple[int, Path]]] = {}
    for path in sorted((head / REQUESTS_REL).glob("*.json")):
        try:
            request = json.loads(path.read_bytes())
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue  # not a usable request; a row that needs it is refused below
        if not isinstance(request, dict):
            continue
        generation = request.get("observed_registry_generation")
        if isinstance(generation, int) and not isinstance(generation, bool) and isinstance(request.get("task_id"), str):
            found.setdefault(request["task_id"], []).append((generation, path))
    return found


def verify_added_rows(base: Path, head: Path) -> dict[str, Any]:
    before = _task_ids(base)  # the live base: a fault here is not the change's to repair
    try:
        after = _task_ids(head)
    except (OSError, ValueError) as error:
        return _refusal("REGISTRY_UNREADABLE", str(error), "restore a Registry that is valid JSON with a tasks list")
    known = {task_id for task_id in before if isinstance(task_id, str)}
    # Strings only: a list or object is unhashable, and the unnamed count below refuses it.
    added = [task_id for task_id in after if isinstance(task_id, str) and task_id not in known]
    unnamed = sum(1 for task_id in after if not isinstance(task_id, str)) - sum(
        1 for task_id in before if not isinstance(task_id, str))
    if unnamed > 0:
        return _refusal("REGISTRY_ROW_WITHOUT_TASK_ID", {"added": unnamed}, "give every new row a task_id")
    if len(after) - len(before) > len(added) or len(set(added)) != len(added):
        return _refusal("REGISTRY_ROW_DUPLICATED", {"rows_before": len(before), "rows_after": len(after)},
                        "keep one row per task_id")
    result: dict[str, Any] = {"schema": SCHEMA, "disposition": "ALLOW", "added_task_ids": added,
                              "authority_effect": "NONE_REGISTRATION_ONLY"}
    if not added:
        return result

    tip = json.loads((base / chain.REGISTRY_REL).read_bytes())["generation"]
    requests = _requests_by_task(head)
    chosen: list[Path] = []
    problems: dict[str, Any] = {}
    for task_id in added:
        current = [path for generation, path in requests.get(task_id, []) if generation >= tip]
        if len(current) == 1:
            chosen.append(current[0])
        else:
            problems[task_id] = {"requests_naming_it": [p.name for _, p in requests.get(task_id, [])],
                                 "observing_the_base_tip_or_later": [p.name for p in current]}
    if problems:
        return _refusal("REGISTRY_ROW_WITHOUT_CURRENT_REQUEST", problems,
                        "carry in the same change exactly one request per new row, with "
                        "observed_registry_generation set to the live base generation")
    result["derivation"] = chain.verify_chain(base, head, chosen)
    result["disposition"] = result["derivation"]["disposition"]
    if result["disposition"] != "ALLOW":
        failed = result["derivation"]
        if "steps" in failed and failed.get("mode") == "single-delegated":
            failed = failed["steps"][0]
        return _refusal(failed.get("failure_code") or "REGISTRATION_BYTES_DIVERGE", failed.get("detail"),
                        failed.get("required_evidence_or_repair")
                        or "replace hand edits with the derived output on the live base")
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--head", type=Path, required=True)
    parser.add_argument("--receipt-out", type=Path)
    args = parser.parse_args(argv)
    body = verify_added_rows(args.base.resolve(), args.head.resolve())
    text = json.dumps(body, indent=2, sort_keys=True) + "\n"
    if args.receipt_out:
        args.receipt_out.write_text(text, encoding="utf-8")
    (sys.stdout if body["disposition"] == "ALLOW" else sys.stderr).write(text)
    return 0 if body["disposition"] == "ALLOW" else 1


if __name__ == "__main__":
    raise SystemExit(main())
