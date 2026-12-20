"""Reproduce the two observed refusal layers without applying a transition."""
from pathlib import Path
import copy
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))
import canonical_task_registration_transition as crt
import goal_scope_seal as seal

registry = json.loads((ROOT / crt.REGISTRY).read_text())
if registry["generation"] != 353:
    raise SystemExit("Refresh the evidence against the current generation; this reproduction is pinned to G353.")
for leg in ("gb1-local-model-standing", "gb2-source-generation-activation"):
    name = f"sv011-{leg}-001"
    original_path = ROOT / f"control/canonical-task-registration-requests/{name}.json"
    candidate_path = HERE / f"{name}.schema-repair.request.json"
    original = json.loads(original_path.read_text())
    candidate = json.loads(candidate_path.read_text())
    expected = copy.deepcopy(original)
    expected["sealed_scope"]["schema"] = seal.SEAL_SCHEMA
    assert candidate == expected, "Candidate differs beyond the schema correction"
    assert not crt.schema_errors(candidate, crt.load(ROOT / crt.REQUEST_SCHEMA_PATH))
    assert not crt.schema_errors(candidate["record"], crt.load(ROOT / crt.RECORD_SCHEMA_PATH))
    seal.validate_sealed_scope(candidate["sealed_scope"], candidate["task_id"], candidate["record"], new_identity=True)
    before = crt.run("plan", original_path, ROOT)
    after = crt.run("plan", candidate_path, ROOT)
    assert before["failed_predicate"] == "REGISTRATION_REQUEST_SCHEMA_INVALID", before
    assert after["failed_predicate"] == "REGISTRATION_PARENT_NOT_REGISTERED", after
    assert before["consequence_committed"] is False and after["consequence_committed"] is False
    print(candidate["task_id"], "schema/seal PASS; parent refusal retained;", hashlib.sha256(candidate_path.read_bytes()).hexdigest())
