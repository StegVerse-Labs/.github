#!/usr/bin/env python3
"""Apply every rowless canonical registration request as one append-only batch."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
from pathlib import PurePosixPath
import re
import shutil
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
TRANSITION_PATH = ROOT / "scripts" / "canonical_task_registration_transition.py"
SPEC = importlib.util.spec_from_file_location("canonical_task_registration_transition", TRANSITION_PATH)
assert SPEC and SPEC.loader
TRANSITION = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(TRANSITION)


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def refuse_symlink_path(root: Path, relative: str) -> bool:
    current = root
    for component in PurePosixPath(relative).parts:
        current = current / component
        if current.is_symlink():
            return True
    return False


def trees_overlap(root: Path, target: Path) -> bool:
    return root != target and (root in target.parents or target in root.parents)


def noncompletion(task_id: str, request_path: str, code: str, detail: str,
                  repair: str) -> dict[str, str]:
    return {
        "task_id": task_id,
        "request_path": request_path,
        "failure_code": code,
        "failed_predicate": code,
        "required_evidence_or_repair": repair,
        "retry_entrypoint": "tools/tasks/registry_transition/registry_transition.py",
        "owning_existing_goal": TRANSITION.OWNING_GOAL,
        "next_attempt": TRANSITION.NEXT_ATTEMPT,
        "detail": detail,
    }


def pending_requests(root: Path, registry: dict[str, Any]) -> tuple[list[tuple[str, Path]], list[dict[str, str]]]:
    rows = registry.get("tasks")
    if not isinstance(rows, list):
        raise ValueError("registry tasks must be an array")
    registered = {row["task_id"] for row in rows
                  if isinstance(row, dict) and isinstance(row.get("task_id"), str)}
    groups: dict[str, list[Path]] = {}
    failures: list[dict[str, str]] = []
    request_dir = root / TRANSITION.REQUESTS
    if refuse_symlink_path(root, TRANSITION.REQUESTS):
        raise ValueError("registration request directory contains a symbolic link")
    for path in sorted(request_dir.glob("*.json")):
        rel = path.relative_to(root).as_posix()
        if path.is_symlink():
            failures.append(noncompletion(path.stem, rel, "REGISTRATION_REQUEST_SCHEMA_INVALID",
                                          "request manifest is a symbolic link",
                                          "commit the request contents as a regular JSON file"))
            continue
        try:
            request = read_json(path)
        except (OSError, json.JSONDecodeError) as exc:
            failures.append(noncompletion(path.stem, rel, "REGISTRATION_REQUEST_SCHEMA_INVALID", str(exc),
                                          "file a valid canonical task registration request"))
            continue
        task_id = request.get("task_id") if isinstance(request, dict) else None
        if not isinstance(task_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", task_id):
            failures.append(noncompletion(path.stem, rel, "REGISTRATION_REQUEST_SCHEMA_INVALID",
                                          "request has no safe canonical task_id",
                                          "use a task_id containing only ASCII letters, digits, dot, underscore, and hyphen"))
        elif task_id not in registered:
            groups.setdefault(task_id, []).append(path)

    pending: list[tuple[str, Path]] = []
    for task_id, paths in sorted(groups.items()):
        if len(paths) == 1:
            pending.append((task_id, paths[0]))
        else:
            for path in paths:
                failures.append(noncompletion(
                    task_id, path.relative_to(root).as_posix(), "TASK_IDENTITY_NOT_UNIQUE",
                    f"{len(paths)} rowless requests name the same task_id",
                    "resolve duplicate requests without changing or deleting their provenance",
                ))
    return pending, failures


def verify_append(before: dict[str, Any], after: dict[str, Any],
                  appended: list[dict[str, Any]]) -> None:
    old_rows, new_rows = before["tasks"], after["tasks"]
    if new_rows[:len(old_rows)] != old_rows or new_rows[len(old_rows):] != appended:
        raise ValueError("registry transition was not append-only")
    if after.get("generation") != before.get("generation") + len(appended):
        raise ValueError("registry generation does not equal prior generation plus appended rows")


def report_path(root: Path, transitions: list[dict[str, Any]],
                failures: list[dict[str, str]]) -> str | None:
    request_paths = {
        row.get("request_path") for row in failures if row.get("request_path")
    }
    request_paths.update(
        row.get("request_path")
        for row in transitions if row.get("request_path")
    )
    if not request_paths:
        return None
    material = []
    for relative in sorted(request_paths):
        path = root / relative
        content = b"SYMLINK" if path.is_symlink() else path.read_bytes()
        material.append(relative.encode() + b"\0" + content)
    digest = hashlib.sha256(b"\0".join(material)).hexdigest()
    return f"control/canonical-task-registration-transition-reports/{digest}.json"


def run_batch(root: Path, head: Path | None = None) -> dict[str, Any]:
    root = root.resolve()
    target = (head or root).resolve()
    if trees_overlap(root, target):
        raise ValueError("source and transition trees must not contain one another")
    if refuse_symlink_path(root, TRANSITION.REGISTRY) or refuse_symlink_path(target, TRANSITION.REGISTRY):
        raise ValueError("canonical registry path contains a symbolic link")
    before = read_json(root / TRANSITION.REGISTRY)
    target_before = read_json(target / TRANSITION.REGISTRY)
    if target_before != before:
        raise ValueError("transition head registry differs from its base registry")
    pending, failures = pending_requests(root, before)
    initial_count = len(before["tasks"])
    appended: list[dict[str, Any]] = []
    transitions: list[dict[str, Any]] = []

    for task_id, path in pending:
        output_paths = [TRANSITION.REGISTRY]
        if read_json(path).get("registration_mode", "NEW_IDENTITY") != "EXISTING_IDENTITY":
            output_paths.extend((
                f"{TRANSITION.RECORDS}/{task_id}.json",
                f"{TRANSITION.VECTORS}/{task_id}.json",
                f"{TRANSITION.INDEX_SHARDS}/{task_id}.json",
                f"{TRANSITION.SEALS}/{task_id}.json",
            ))
        unsafe = [relative for relative in output_paths if refuse_symlink_path(target, relative)]
        if unsafe:
            failures.append(noncompletion(task_id, path.relative_to(root).as_posix(),
                                          "REGISTRATION_REQUEST_SCHEMA_INVALID",
                                          f"derived target path contains a symbolic link: {unsafe}",
                                          "remove the symbolic-link target and rerun the transition"))
            continue
        result = TRANSITION.run("apply", path, target, target)
        result["task_id"] = task_id
        result["request_path"] = path.relative_to(root).as_posix()
        transitions.append(result)
        if result["disposition"] != "ALLOW":
            failures.append({key: result[key] for key in (
                "task_id", "request_path", "failure_code", "failed_predicate",
                "required_evidence_or_repair", "retry_entrypoint", "owning_existing_goal", "next_attempt"
            ) if key in result})
            if "task_id" not in failures[-1]:
                failures[-1]["task_id"] = task_id
            failures[-1]["request_path"] = path.relative_to(root).as_posix()
            continue

        row = read_json(target / TRANSITION.REGISTRY)["tasks"][-1]
        request = read_json(path)
        expected_vector = TRANSITION._cosv().encode_task(request["vector"]["exact_metrics"])
        if row.get("cosv_task_vector") != expected_vector:
            raise ValueError(f"{task_id}: appended COSV vector does not recompute")
        if row.get("source_state_vector_ref") != f"{TRANSITION.VECTORS}/{task_id}.json":
            raise ValueError(f"{task_id}: appended source_state_vector_ref is incorrect")
        if any(row.get(key) != value for key, value in request["record"].items()):
            raise ValueError(f"{task_id}: appended row differs from request record on shared keys")
        record_path = target / TRANSITION.RECORDS / f"{task_id}.json"
        if read_json(record_path) != row:
            raise ValueError(f"{task_id}: registry row differs from its canonical record")
        if request.get("registration_mode", "NEW_IDENTITY") != "EXISTING_IDENTITY":
            vector_record = read_json(target / TRANSITION.VECTORS / f"{task_id}.json")
            index_entry = read_json(target / TRANSITION.INDEX_SHARDS / f"{task_id}.json")
            if vector_record.get("vector") != expected_vector or index_entry.get("vector") != expected_vector:
                raise ValueError(f"{task_id}: vector or index entry does not match the recomputed vector")
            if index_entry.get("vector_state") != "EMITTED":
                raise ValueError(f"{task_id}: index entry is not marked EMITTED")
            if not (target / TRANSITION.SEALS / f"{task_id}.json").is_file():
                raise ValueError(f"{task_id}: derived scope seal is missing")
        appended.append(row)

    after = read_json(target / TRANSITION.REGISTRY)
    verify_append(before, after, appended)
    if len(after["tasks"]) != initial_count + len(appended):
        raise ValueError("registry task count does not equal prior count plus appended count")

    batch_report = {
        "schema": "stegverse.registry-transition-non-completion-report/v1",
        "predecessor_registry_generation": before["generation"],
        "successor_registry_generation": after["generation"],
        "appended_task_ids": [row["task_id"] for row in appended],
        "non_completions": [
            {key: row[key] for key in (
                "task_id", "failure_code", "failed_predicate", "required_evidence_or_repair",
                "retry_entrypoint", "owning_existing_goal", "next_attempt",
            ) if key in row}
            for row in failures
        ],
    }
    report_rel = report_path(root, transitions, failures)
    if report_rel:
        if refuse_symlink_path(target, report_rel):
            raise ValueError("registry-transition report path contains a symbolic link")
        report_bytes = (json.dumps(batch_report, indent=2, sort_keys=True) + "\n").encode()
        report_file = target / report_rel
        report_file.parent.mkdir(parents=True, exist_ok=True)
        report_file.write_bytes(report_bytes)

    changed_paths = sorted({
        path
        for result in transitions if result["disposition"] == "ALLOW"
        for path in result["derived_files"]
    })
    if report_rel:
        changed_paths.append(report_rel)
        changed_paths.sort()
    return {
        "schema": "stegverse.registry-transition-batch-receipt/v1",
        "disposition": "ALLOW" if not failures else "ALLOW_WITH_NON_COMPLETIONS",
        "authority_effect": "NONE_REGISTRATION_ONLY",
        "predecessor_registry_generation": before["generation"],
        "successor_registry_generation": after["generation"],
        "prior_task_count": initial_count,
        "appended_task_count": len(appended),
        "task_count": len(after["tasks"]),
        "appended_task_ids": [row["task_id"] for row in appended],
        "derived_paths": changed_paths,
        "non_completion_report": report_rel,
        "transitions": transitions,
        "non_completions": failures,
    }


def apply_batch(root: Path, head: Path | None = None) -> dict[str, Any]:
    root = root.resolve()
    target = (head or root).resolve()
    if trees_overlap(root, target):
        raise ValueError("source and transition trees must not contain one another")
    if root != target:
        shutil.copytree(root, target, dirs_exist_ok=True, symlinks=True,
                        ignore=shutil.ignore_patterns(".git"))
    return run_batch(root, target)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("apply",))
    parser.add_argument("--root", type=Path, default=ROOT, help="source tree containing requests and registry")
    parser.add_argument("--head", type=Path, help="working tree to receive the append-only batch")
    parser.add_argument("--receipt-out", type=Path)
    args = parser.parse_args(argv)
    try:
        receipt = apply_batch(args.root, args.head)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    text = json.dumps(receipt, indent=2, sort_keys=True) + "\n"
    if args.receipt_out:
        args.receipt_out.write_text(text, encoding="utf-8")
    print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
