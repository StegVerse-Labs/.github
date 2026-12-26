"""Offline G435 review. Reads the checkout and writes only in a temporary directory."""
import copy
import json
import runpy
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[3]
here = Path(__file__).resolve().parent
if not __debug__:
    raise SystemExit("Assertions must be enabled")

def read(path):
    return json.loads(path.read_text())

def module(name):
    return runpy.run_path(str(root / "scripts" / (name + ".py")))

allocator = module("allocate_claims")
consumer = module("consume_org_claim_allocator_request")
validator = module("validate_org_control_plane")
tasks = {p.stem: read(p) for p in (root / "tasks").glob("TASK-*.json")}
validator["detect_dependency_cycles"](tasks)
registry = read(root / "data/canonical-task-registry.json")
for label, tid, goal in [
    ("social", "TASK-2026-0017", "SITE-SOCIAL-PRESENCE-BOOTSTRAP-REMEDIATION-001"),
    ("enforcement", "TASK-2026-0018", "SITE-MAIN-MERGE-GATE-ENFORCEMENT-001"),
]:
    task = tasks[tid]
    validator["validate_task"](root / "tasks" / (tid + ".json"), task)
    ref = f"data/canonical-task-records/{goal}.json"
    assert [k for k, v in tasks.items() if v.get("canonical_task_record") == ref] == [tid]
    row = read(root / ref)
    assert [r for r in registry["tasks"] if r["task_id"] == goal] == [row]
    seal = read(root / f"control/goal-scope-seals/{goal}.json")
    assert seal["task_id"] == goal
    assert seal["scope_digest"] == "sha256:" + consumer["stable_hash"](seal["scope"])
    for key in ("targets", "goal", "expected_evidence_predicates"):
        assert row[key] == seal["scope"][key]
    assert task["status"] == "proposed" and row["coordination_state"] == "PROPOSED"
    assert not any(row["worker_claim"][k] for k in ("claim_ref", "fence_ref"))
    req = read(here / (label + ".request.json.txt"))
    assert req["target_task_id"] == req["source_catalog_floor"]["task_id"] == task["task_id"] == tid
    consumer["validate_request"](req)
    assert consumer["validate_source_catalog_floor"](root, req)["task_status_observed"] == "proposed"
    assert consumer["task_cosv"](root, task) == row["cosv_task_vector"]
    assert allocator["evaluate_target"](tid, tasks, []) == (None, "TARGET_TASK_NOT_QUEUED")
    bad = copy.deepcopy(req)
    bad["source_catalog_floor"]["scope_sha256"] = "0" * 64
    try:
        consumer["validate_source_catalog_floor"](root, bad)
    except RuntimeError as exc:
        assert "scope" in str(exc).lower()
    else:
        raise AssertionError("changed scope accepted")
    path = Path("control/resident-execution-request.d") / f"org-claim-allocator-site-{label}-001.json"
    assert path not in consumer["REQUEST_RELS"] and not (root / path).exists()
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / path
        p.parent.mkdir(parents=True)
        p.write_text(json.dumps(req))
        if path in consumer.get("SITE_ROUTES", {}):
            # A recognized request must fail before allocation while still proposed.
            assert consumer["SITE_ROUTES"][path] == (tid, goal, req["request_id"])
            try:
                consumer["request_paths"](root, Path(tmp))
            except RuntimeError as exc:
                if str(exc) != "TARGET_TASK_NOT_QUEUED":
                    raise
            else:
                raise AssertionError("proposed task was selectable")
            outcome = "recognized route refused proposed task"
        else:
            result = consumer["consume"](root, Path(tmp))
            assert result["state"] == "NO_REQUEST" and not result["runtime_execution_attempted"]
            outcome = "unlisted file NO_REQUEST"
    print(tid, "catalog matches, changed scope rejected, TARGET_TASK_NOT_QUEUED,", outcome)
