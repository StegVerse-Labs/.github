#!/usr/bin/env python3
"""Scope-seal registration request conformance (build R1).

Some canonical task registration requests were minted with a sealed-scope
schema string other than the repository contract's (`stegverse.dual-scope-seal/v1`
or `stegverse.dualscope-seal/v1`, against the const `SEAL_SCHEMA` in
scripts/goal_scope_seal.py). They also carried record fields in non-canonical
forms. `scripts/canonical_task_registration_transition.py plan` refuses each of
them at schema, so none can be derived by the repository's own tool.

The G428 cure (main 82a50ab1) repaired one such request by hand with mechanical
changes. This tool performs those same changes, and nothing else:

1. `sealed_scope.schema` -> SEAL_SCHEMA. The scope digest is computed over the
   scope content, not this name string, so the seal is unaffected.
2. `record.parent_task_id` equal to the task's own id -> null (the root-goal
   form; `root_correlation_id` is left as filed).
3. `record.authority_model`, `record.completion` and `record.worker_claim`, when
   not in their schema form -> the canonical forms (worker_claim projection-only,
   per TASK_REGISTRY_CANONICAL_INVARIANTS.md).

It never touches `sealed_scope.scope` or `scope_digest`, never rebases
`observed_registry_generation`, and never derives or writes the registry.

* ``--check`` (default) reports, for every unregistered request carrying a
  non-contract seal string, the repairs that apply and the residual `plan`
  disposition after them. Nothing is written.
* ``--write`` applies the repairs in place to those requests whose scope digest
  still recomputes, and reports the same table.

Authority NONE: a repaired request is still only a request. Registration
remains the registrar's act.
"""
from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUESTS = ROOT / "control" / "canonical-task-registration-requests"
REGISTRY = ROOT / "data" / "canonical-task-registry.json"
TRANSITION = ROOT / "scripts" / "canonical_task_registration_transition.py"

_spec = importlib.util.spec_from_file_location("goal_scope_seal", ROOT / "scripts" / "goal_scope_seal.py")
_seal = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_seal)
SEAL_SCHEMA: str = _seal.SEAL_SCHEMA

AUTHORITY_MODEL = {
    "task_registry_mints_execution_authority": False,
    "source_state_proves_execution": False,
    "worker_claim_authority": "WORKERCOORDINATOR",
    "master_records_reality_authority": False,
    "interlock_intr_required_for_governed_ingress_egress": True,
}
COMPLETION = {"claimed": False, "validated": False, "reconciliation_ref": None}
WORKER_CLAIM = {"authority": "WORKERCOORDINATOR", "claim_ref": None, "fence_ref": None, "projection_only": True}


def needs_seal_repair(request: dict) -> bool:
    schema = (request.get("sealed_scope") or {}).get("schema")
    return isinstance(schema, str) and schema != SEAL_SCHEMA


def repair(request: dict) -> tuple[dict, list[str]]:
    """Return a repaired copy and the names of the repairs applied."""
    out = copy.deepcopy(request)
    applied: list[str] = []
    seal = out.get("sealed_scope") or {}
    if seal.get("schema") != SEAL_SCHEMA:
        seal["schema"] = SEAL_SCHEMA
        applied.append("seal_schema")
    record = out.get("record")
    if isinstance(record, dict):
        if record.get("task_id") is not None and record.get("parent_task_id") == record.get("task_id"):
            record["parent_task_id"] = None
            applied.append("self_parent")
        if record.get("authority_model") != AUTHORITY_MODEL and not isinstance(record.get("authority_model"), dict):
            record["authority_model"] = dict(AUTHORITY_MODEL)
            applied.append("authority_model")
        completion = record.get("completion")
        if not (isinstance(completion, dict) and set(completion) == set(COMPLETION)):
            record["completion"] = dict(COMPLETION)
            applied.append("completion")
        if not isinstance(record.get("worker_claim"), dict):
            record["worker_claim"] = dict(WORKER_CLAIM)
            applied.append("worker_claim")
    return out, applied


def digest_holds(request: dict) -> bool:
    seal = request.get("sealed_scope") or {}
    try:
        return seal.get("scope_digest") == _seal.digest(seal["scope"])
    except Exception:
        return False


def plan(request: dict) -> dict:
    """Run the repository's own plan on a request held in a temporary file."""
    with tempfile.TemporaryDirectory() as tmp:
        req = Path(tmp) / "request.json"
        rec = Path(tmp) / "receipt.json"
        req.write_text(json.dumps(request, indent=2, ensure_ascii=False) + "\n")
        subprocess.run([sys.executable, "-I", str(TRANSITION), "plan", "--request", str(req),
                        "--receipt-out", str(rec)], capture_output=True, text=True, cwd=ROOT)
        try:
            receipt = json.loads(rec.read_text())
        except Exception:
            return {"disposition": "NO_RECEIPT", "failure_code": None, "detail": None}
        return {k: receipt.get(k) for k in ("disposition", "failure_code", "detail")}


def survey(write: bool = False) -> list[dict]:
    registered = {t["task_id"] for t in json.loads(REGISTRY.read_text())["tasks"]}
    rows = []
    for path in sorted(REQUESTS.glob("*.json")):
        request = json.loads(path.read_text())
        if not needs_seal_repair(request) or request.get("task_id") in registered:
            continue
        repaired, applied = repair(request)
        holds = digest_holds(repaired)
        row = {"request": path.name, "task_id": request.get("task_id"),
               "seal_schema_filed": request["sealed_scope"]["schema"], "repairs": applied,
               "scope_digest_recomputes": holds, "plan_after_repair": plan(repaired)}
        if write and holds:
            path.write_text(json.dumps(repaired, indent=2, ensure_ascii=False) + "\n")
            row["written"] = True
        rows.append(row)
    return rows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="report only (default)")
    mode.add_argument("--write", action="store_true", help="apply the mechanical repairs in place")
    args = ap.parse_args(argv)
    rows = survey(write=args.write)
    summary: dict[str, int] = {}
    for r in rows:
        key = r["plan_after_repair"]["failure_code"] or r["plan_after_repair"]["disposition"]
        summary[key] = summary.get(key, 0) + 1
    print(json.dumps({"seal_schema": SEAL_SCHEMA, "requests": len(rows),
                      "residual_after_repair": summary, "rows": rows}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
