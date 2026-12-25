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

Repair domain (bounded): only the two legacy strings in LEGACY_SEAL_SCHEMAS
are repaired. Any other non-contract seal string (a future or unknown version)
is reported as UNKNOWN_SEAL_SCHEMA and never changed; digest equality proves
the scope bytes, not schema-version compatibility.

* ``--check`` (default) reports, for every unregistered request carrying a
  non-contract seal string, the repairs that apply and the residual `plan`
  disposition after them. Nothing is written.
* ``--write --request NAME [...]`` applies the repairs in place only to the
  named requests, and only when all of these hold: the filed seal is a legacy
  string, the scope digest still recomputes, and `plan` returns ALLOW on the
  repaired request. Where `plan` stops at REGISTRY_GENERATION_NOT_OBSERVED_TIP
  (a check that runs before derivation, so it proves nothing about what follows),
  a temporary copy observed at the live tip is planned instead, and only its
  ALLOW admits the write; the temporary generation is never persisted. Anything
  else - no receipt, an unrecognized failure, an authorial schema defect, or a
  downstream failure behind the stale generation - is refused, and the file is
  left byte-identical.

Seal location (report only): the repair domain is a seal at the request root.
A request whose seal sits only at `record.sealed_scope` is reported as
NESTED_SEAL, and one with a seal at both places as AMBIGUOUS_SEAL_LOCATION,
with the nested digest recomputed for information. Neither is ever repaired or
written, selected or not: moving a seal is an authorial decision, and the
mechanical repairs above do not make such a request plan-clean on their own.
A request with no seal anywhere stays out of domain, as before. A root seal
that is present but not an object, or whose schema is not a string, is
reported as MALFORMED and never planned, repaired or written. Registered
requests are skipped before any seal is inspected.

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
LEGACY_SEAL_SCHEMAS = frozenset({"stegverse.dual-scope-seal/v1", "stegverse.dualscope-seal/v1"})
STALE_GENERATION = "REGISTRY_GENERATION_NOT_OBSERVED_TIP"


def seal_status(request: dict) -> str:
    """CANONICAL, LEGACY (repairable), NO_SEAL (out of domain), UNKNOWN or MALFORMED (reported, never changed).

    Types are checked before membership: a root seal present but not an object,
    or a schema that is not a string, is MALFORMED, never read as absent.
    """
    root = request.get("sealed_scope")
    if root is None:
        return "NO_SEAL"
    if not isinstance(root, dict):
        return "MALFORMED"
    schema = root.get("schema")
    if schema is not None and not isinstance(schema, str):
        return "MALFORMED"
    if schema == SEAL_SCHEMA:
        return "CANONICAL"
    if schema in LEGACY_SEAL_SCHEMAS:
        return "LEGACY"
    if schema is None:
        return "NO_SEAL"
    return "UNKNOWN"


def seal_location(request: dict) -> str:
    """ROOT, NESTED (record.sealed_scope only), BOTH, or NONE."""
    root = request.get("sealed_scope") is not None
    record = request.get("record")
    nested = isinstance(record, dict) and record.get("sealed_scope") is not None
    return {(True, True): "BOTH", (True, False): "ROOT", (False, True): "NESTED", (False, False): "NONE"}[(root, nested)]


LOCATION_STATUS = {"NESTED": "NESTED_SEAL", "BOTH": "AMBIGUOUS_SEAL_LOCATION"}


def location_row(name: str, request: dict, location: str, selected: bool) -> dict:
    """Report-only row for a seal outside the root; never repaired, never written."""
    nested = request["record"]["sealed_scope"]
    status = LOCATION_STATUS[location]
    root = request.get("sealed_scope")
    row = {"request": name, "task_id": request.get("task_id"),
           "seal_schema_filed": root.get("schema") if isinstance(root, dict) else None,
           "root_seal_malformed": seal_status(request) == "MALFORMED",
           "nested_seal_schema_filed": nested.get("schema") if isinstance(nested, dict) else None,
           "seal_status": status, "repairs": [], "plan_after_repair": None,
           "nested_scope_digest_recomputes": digest_holds({"sealed_scope": nested}) if isinstance(nested, dict) else False,
           "disposition": f"{status}_REPORTED_UNCHANGED"}
    if selected:
        row["disposition"] = "WRITE_REFUSED_UNCHANGED"
        row["refusal"] = f"SEAL_LOCATION_NOT_IN_REPAIR_DOMAIN:{location}"
    return row


def needs_seal_repair(request: dict) -> bool:
    return seal_status(request) == "LEGACY"


def outcome_key(plan_result: dict) -> str | None:
    if plan_result.get("disposition") == "ALLOW":
        return "ALLOW"
    return plan_result.get("failure_code")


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


def at_tip_probe(repaired: dict, tip: int, plan_fn) -> dict:
    """Plan a temporary copy observed at the live tip, to expose failures the stale-generation stop hides.

    The probe's generation is never persisted: only the mechanical repair is ever written.
    """
    probe = copy.deepcopy(repaired)
    probe["observed_registry_generation"] = tip
    return plan_fn(probe)


def survey(write_selection: frozenset[str] = frozenset(), requests_dir: Path = REQUESTS,
           registry: Path = REGISTRY, plan_fn=None) -> list[dict]:
    """Report every unregistered non-canonical request; write only selected, in-domain ones."""
    plan_fn = plan_fn or plan
    reg = json.loads(registry.read_text())
    registered = {t["task_id"] for t in reg["tasks"]}
    tip = reg.get("generation")
    rows = []
    for path in sorted(requests_dir.glob("*.json")):
        raw = path.read_bytes()
        request = json.loads(raw)
        if request.get("task_id") in registered:
            continue
        location = seal_location(request)
        if location in LOCATION_STATUS:
            rows.append(location_row(path.name, request, location, path.name in write_selection))
            if path.read_bytes() != raw:
                raise RuntimeError(f"{path.name}: report-only row changed the file")
            continue
        status = seal_status(request)
        if status in ("CANONICAL", "NO_SEAL"):
            continue
        if status == "MALFORMED":
            root = request.get("sealed_scope")
            row = {"request": path.name, "task_id": request.get("task_id"),
                   "seal_schema_filed": root.get("schema") if isinstance(root, dict) else None,
                   "seal_status": status, "repairs": [], "plan_after_repair": None,
                   "disposition": "MALFORMED_SEAL_REPORTED_UNCHANGED"}
            if path.name in write_selection:
                row["disposition"] = "WRITE_REFUSED_UNCHANGED"
                row["refusal"] = "SEAL_MALFORMED_NOT_IN_REPAIR_DOMAIN"
            rows.append(row)
            continue
        row = {"request": path.name, "task_id": request.get("task_id"),
               "seal_schema_filed": (request.get("sealed_scope") or {}).get("schema"), "seal_status": status}
        if status == "UNKNOWN":
            row.update(repairs=[], plan_after_repair=None, disposition="UNKNOWN_SEAL_SCHEMA_REPORTED_UNCHANGED")
        else:
            repaired, applied = repair(request)
            holds = digest_holds(repaired)
            result = plan_fn(repaired)
            row.update(repairs=applied, scope_digest_recomputes=holds, plan_after_repair=result)
            effective = result
            if outcome_key(result) == STALE_GENERATION:
                # The generation check stops plan before derivation, so it proves nothing about what follows.
                effective = at_tip_probe(repaired, tip, plan_fn)
                row["plan_at_tip_probe"] = effective
            if path.name in write_selection:
                key = outcome_key(effective)
                if holds and key == "ALLOW":
                    path.write_text(json.dumps(repaired, indent=2, ensure_ascii=False) + "\n")
                    row["disposition"] = "WRITTEN"
                else:
                    row["disposition"] = "WRITE_REFUSED_UNCHANGED"
                    row["refusal"] = ("SCOPE_DIGEST_DOES_NOT_RECOMPUTE" if not holds
                                      else f"PLAN_OUTCOME_NOT_WRITABLE:{key or 'NO_RECEIPT'}")
                    if path.read_bytes() != raw:
                        raise RuntimeError(f"{path.name}: refused write changed the file")
        rows.append(row)
    unknown_selected = write_selection - {r["request"] for r in rows}
    for name in sorted(unknown_selected):
        rows.append({"request": name, "disposition": "WRITE_REFUSED_NOT_IN_DOMAIN"})
    return rows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="report only (default)")
    mode.add_argument("--write", action="store_true", help="apply repairs to the --request names only")
    ap.add_argument("--request", action="append", default=[], help="request file name to write (repeatable)")
    args = ap.parse_args(argv)
    if args.write and not args.request:
        ap.error("--write requires at least one --request NAME; batch mode is --check only")
    rows = survey(write_selection=frozenset(args.request) if args.write else frozenset())
    summary: dict[str, int] = {}
    for r in rows:
        p = r.get("plan_at_tip_probe") or r.get("plan_after_repair")
        key = (outcome_key(p) or "NO_RECEIPT") if p else r.get("disposition", "UNKNOWN")
        if r.get("plan_at_tip_probe") is not None:
            key = "STALE_GENERATION_THEN:" + key
        summary[key] = summary.get(key, 0) + 1
    print(json.dumps({"seal_schema": SEAL_SCHEMA, "requests": len(rows),
                      "residual_after_repair": summary, "rows": rows}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
