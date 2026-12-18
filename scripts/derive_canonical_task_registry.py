#!/usr/bin/env python3
"""Dry-run pending canonical task registrations or apply one verified transition.

The dry run covers unregistered requests with a legacy sealed-scope schema. It
repairs only the bounded, mechanical request-shape differences recognized by
scope_seal_request_conformance.py, probes stale requests at the current tip
without changing their filed generation, and reports a derived row only when
the canonical transition planner returns ALLOW. Canonical and unsealed
requests, and identities already registered, are outside that repair survey.

Applying is deliberately single-request: the filed request must already be
valid at the live registry tip. The canonical transition applies into a
temporary tree, its verify mode must return ALLOW, and only then are its
derived files copied into the working tree. This script grants no registration
authority; registration remains NONE_REGISTRATION_ONLY.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
from pathlib import Path
import tempfile
from collections import Counter
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REQUESTS = Path("control/canonical-task-registration-requests")
REGISTRY = Path("data/canonical-task-registry.json")
REQUEST_SCHEMA = Path("schemas/canonical-task-registration-request.schema.json")
SPECIMEN = REQUESTS / "suite-gen-automation-and-failed-actions-001.json"
SPECIMEN_DIGEST = "sha256:0ce8d80a8145f6a8bc902ee378ebe0ea2f5beb43190706a8c5da18de0b686d95"


def _module(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_conformance = _module("scope_seal_request_conformance", ROOT / "scripts/scope_seal_request_conformance.py")
_transition = _module("canonical_task_registration_transition", ROOT / "scripts/canonical_task_registration_transition.py")
_scope_seal = _module("goal_scope_seal", ROOT / "scripts/goal_scope_seal.py")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def schema_constant(root: Path = ROOT) -> str:
    schema = load_json(root / REQUEST_SCHEMA)
    value = schema["properties"]["schema"]["const"]
    if not isinstance(value, str):
        raise ValueError(f"{REQUEST_SCHEMA} schema const must be a string")
    return value


def same_codepoints(value: Any, expected: str) -> bool:
    return isinstance(value, str) and tuple(map(ord, value)) == tuple(map(ord, expected))


def digest_fixture(root: Path = ROOT) -> dict[str, Any]:
    request = load_json(root / SPECIMEN)
    sealed = request["sealed_scope"]
    recomputed = _scope_seal.digest(sealed["scope"])
    return {
        "request": SPECIMEN.as_posix(),
        "expected_digest": SPECIMEN_DIGEST,
        "filed_digest": sealed.get("scope_digest"),
        "recomputed_digest": recomputed,
        "passed": same_codepoints(sealed.get("scope_digest"), SPECIMEN_DIGEST)
        and same_codepoints(recomputed, SPECIMEN_DIGEST),
    }


def _plan(request: dict[str, Any], root: Path) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="canonical-registry-plan-") as tmp:
        request_path = Path(tmp) / "request.json"
        request_path.write_text(json.dumps(request, ensure_ascii=False) + "\n", encoding="utf-8")
        return _transition.run("plan", request_path, root)


def dry_run(root: Path = ROOT) -> dict[str, Any]:
    """Report each unregistered legacy-seal request without changing any file."""
    digest_check = digest_fixture(root)
    if not digest_check["passed"]:
        raise RuntimeError(f"sealed-scope digest self-check failed: {digest_check}")

    registry_path = root / REGISTRY
    registry = load_json(registry_path)
    tip = registry["generation"]
    request_dir = root / REQUESTS
    requests_count = len(list(request_dir.glob("*.json")))
    rows = _conformance.survey(
        requests_dir=request_dir,
        registry=registry_path,
        plan_fn=lambda request: _plan(request, root),
    )
    outcomes: list[dict[str, Any]] = []
    expected_schema = schema_constant(root)

    for row in rows:
        request_path = request_dir / row["request"]
        request = load_json(request_path)
        if not same_codepoints(request.get("schema"), expected_schema):
            outcomes.append({
                "request": row["request"],
                "task_id": row.get("task_id"),
                "disposition": "FAIL_CLOSED",
                "failure_code": "REGISTRATION_REQUEST_SCHEMA_INVALID",
                "failed_predicate": "REGISTRATION_REQUEST_SCHEMA_INVALID",
                "detail": "request.schema differs by codepoint from the schema-file const",
            })
            continue

        plan = row.get("plan_at_tip_probe") or row.get("plan_after_repair") or {}
        if not row.get("scope_digest_recomputes", False):
            outcomes.append({
                "request": row["request"],
                "task_id": row.get("task_id"),
                "disposition": "FAIL_CLOSED",
                "failure_code": "GOAL_SCOPE_DIGEST_MISMATCH",
                "failed_predicate": "GOAL_SCOPE_SEALED",
                "detail": "sealed_scope.scope does not reproduce its filed digest",
            })
            continue

        if plan.get("disposition") != "ALLOW":
            predicate = plan.get("failure_code") or "REGISTRATION_REQUEST_SCHEMA_INVALID"
            outcomes.append({
                "request": row["request"],
                "task_id": row.get("task_id"),
                "disposition": "FAIL_CLOSED",
                "failure_code": predicate,
                "failed_predicate": predicate,
                "detail": plan.get("detail"),
            })
            continue

        candidate, repairs = _conformance.repair(request)
        candidate["observed_registry_generation"] = tip
        derived, evidence = _transition.derive(root, candidate)
        successor_registry = json.loads(derived[REGISTRY.as_posix()])
        outcomes.append({
            "request": row["request"],
            "task_id": candidate["task_id"],
            "disposition": "ALLOW",
            "generation_probe": {
                "filed_generation": request.get("observed_registry_generation"),
                "probed_generation": tip,
                "filed_request_changed": False,
            },
            "mechanical_request_repairs": repairs,
            "evidence": evidence,
            "derived_row": successor_registry["tasks"][-1],
        })

    counts = Counter(
        "ALLOW" if item["disposition"] == "ALLOW" else item["failed_predicate"]
        for item in outcomes
    )
    return {
        "schema": "stegverse.canonical-task-registry-derivation-dry-run/v1",
        "disposition": "ALLOW" if digest_check["passed"] else "FAIL_CLOSED",
        "authority_effect": "NONE_REGISTRATION_ONLY",
        "registry_generation": tip,
        "request_files": requests_count,
        "pending_legacy_seal_requests": len(rows),
        "not_in_legacy_repair_survey": requests_count - len(rows),
        "summary": dict(sorted(counts.items())),
        "fixtures": {"suite_gen_scope_digest": digest_check},
        "outcomes": outcomes,
    }


def _request_path(name: str, root: Path) -> Path:
    if Path(name).name != name or not name.endswith(".json"):
        raise ValueError("--request must be a JSON file name in the canonical request directory")
    directory = (root / REQUESTS).resolve()
    path = (directory / name).resolve(strict=True)
    if path.parent != directory or not path.is_file():
        raise ValueError("--request must name a file directly under the canonical request directory")
    return path


def _install_verified_outputs(head: Path, root: Path, files: list[str]) -> None:
    root = root.resolve()
    for rel in files:
        relative = Path(rel)
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError(f"verifier returned an unsafe derived path: {rel!r}")
        source = head / relative
        target = root / relative
        if not target.resolve().is_relative_to(root):
            raise ValueError(f"derived path escapes the repository through a symlink: {rel!r}")
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as staged:
            staged.write(source.read_bytes())
            temporary = Path(staged.name)
        try:
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)


def apply_one(name: str, root: Path = ROOT) -> dict[str, Any]:
    """Apply one request only after the canonical transition verifier returns ALLOW."""
    request_path = _request_path(name, root)
    registry_path = root / REGISTRY
    predecessor_bytes = registry_path.read_bytes()
    predecessor = json.loads(predecessor_bytes)

    with tempfile.TemporaryDirectory(prefix="canonical-registry-apply-") as tmp:
        head = Path(tmp) / "head"
        head.mkdir()
        applied = _transition.run("apply", request_path, root, head)
        if applied.get("disposition") != "ALLOW":
            return applied
        verified = _transition.run("verify", request_path, root, head)
        if verified.get("disposition") != "ALLOW":
            return verified
        if registry_path.read_bytes() != predecessor_bytes:
            return {
                "disposition": "FAIL_CLOSED",
                "failure_code": "REGISTRY_GENERATION_NOT_OBSERVED_TIP",
                "failed_predicate": "REGISTRY_GENERATION_NOT_OBSERVED_TIP",
                "detail": "registry changed during derivation; no staged output was installed",
            }
        files = verified["derived_files"]
        _install_verified_outputs(head, root, files)

    successor = load_json(registry_path)
    return {
        "schema": "stegverse.canonical-task-registry-derivation-apply/v1",
        "disposition": "ALLOW",
        "authority_effect": "NONE_REGISTRATION_ONLY",
        "request": name,
        "predecessor_registry_generation": predecessor["generation"],
        "successor_registry_generation": successor["generation"],
        "verifier_disposition": verified["disposition"],
        "written_files": files,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="report all pending legacy-seal requests; default")
    mode.add_argument("--apply", action="store_true", help="derive and verify one request before writing")
    parser.add_argument("--request", help="request filename; required with --apply")
    args = parser.parse_args(argv)
    if args.apply:
        if not args.request:
            parser.error("--apply requires --request NAME")
        result = apply_one(args.request)
    else:
        if args.request:
            parser.error("--request is only valid with --apply")
        result = dry_run()
    output = json.dumps(result, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    print(output, end="")
    return 0 if result.get("disposition") == "ALLOW" else 1


if __name__ == "__main__":
    raise SystemExit(main())
