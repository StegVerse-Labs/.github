"""Isolated source review of the proposed parent catalog binding; no dispatch."""
import copy
import json
import runpy
from pathlib import Path

root = Path(__file__).resolve().parents[3]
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
registry = read(root / "data/canonical-task-registry.json")
pid = "TASK-2026-0019"
cid = "TASK-2026-0017"
eid = "TASK-2026-0018"
goal = "SITE-RECHECK-CLAIM-COSV-REMEDIATION-001"
parent, child, enforcement = (tasks[t] for t in (pid, cid, eid))
ref = f"data/canonical-task-records/{goal}.json"
row = read(root / ref)
seal = read(root / "control/goal-scope-seals" / (goal + ".json"))
scope = parent["requirements"]["mandatory"][0]["scope"]
child_scope = child["requirements"]["mandatory"][0]["scope"]
parent_req = parent["requirements"]["mandatory"][0]
child_req = child["requirements"]["mandatory"][0]
checks = {}
def check(name, condition):
    assert condition, name
    checks[name] = "PASS"

validator["validate_task"](root / "tasks" / (pid + ".json"), parent)
validator["detect_dependency_cycles"](tasks)
check("unique_parent_mapping", [k for k,v in tasks.items() if v.get("canonical_task_record")==ref]==[pid])
check("exact_aggregate_shard", registry["generation"]==435 and [r for r in registry["tasks"] if r["task_id"]==goal]==[row])
check("sealed_scope", seal["task_id"]==goal and seal["scope_digest"]=="sha256:"+consumer["stable_hash"](seal["scope"]) and all(row[k]==seal["scope"][k] for k in ("targets","goal","expected_evidence_predicates")))
check("proposed_null_fence", parent["status"]==child["status"]==enforcement["status"]=="proposed" and row["coordination_state"]=="PROPOSED" and not any(row["worker_claim"][k] for k in ("claim_ref","fence_ref")))
check("cosv_exact", consumer["task_cosv"](root,parent)==row["cosv_task_vector"])
check("two_parent_paths", set(scope["paths"])=={"data/session-work-claims.d/SITE-DOMAIN-NODE-CONNECTION-20261119.json","docs/COSV_SITE_ADOPTION_MIRROR_HANDOFF.md"})
check("six_child_paths", set(child_scope["paths"])=={"README.md","assets/social-presence.js","data/social-presence.json","docs/SOCIAL_PRESENCE_MIRROR_HANDOFF.md","scripts/check_social_presence.py","tests/test_social_presence.py"})
check("enforcement_not_repurposed", enforcement["requirements"]["mandatory"][0]["scope"]["paths"]==[])
check("no_overlap_two_exclusive_scopes", not allocator["conflicts"](parent_req,child_req))
overlap=copy.deepcopy(parent_req)
overlap["scope"]["paths"].append("README.md")
check("double_exclusive_readme_conflicts", allocator["conflicts"](overlap,child_req))
check("combined_eight_source_paths", len(set(scope["paths"])|set(child_scope["paths"]))==8)
review_only_remaining={"data/session-work-claims.d/SITE-SOCIAL-PRESENCE-1761-20261224.json","data/cosv/task-vector-index.json","data/cosv/active-claim-projections.json"}
check("three_bookkeeping_paths_explicitly_not_allocated", not (review_only_remaining & (set(scope["paths"])|set(child_scope["paths"]))))
check("eleven_path_union_not_claim", len(set(scope["paths"])|set(child_scope["paths"])|review_only_remaining)==11)
branch = "claim-release/domain-node-connection-1713-live-census"
for item in (parent, child):
    workspace = item["workspace"]
    check(item["task_id"] + "_branch", workspace["branch"] == branch and
          workspace["merge_target"] == "main" and workspace["direct_push_allowed"] is False and
          workspace["pull_request_required"] is True)
    requirements = item["requirements"]
    check(item["task_id"] + "_bounded", len(requirements["mandatory"]) == 1 and
          not requirements["optional"] and
          requirements["mandatory"][0]["repository"]["full_name"] == "StegVerse-Labs/Site")
check("no_duplicate_paths", len(scope["paths"]) + len(child_scope["paths"]) == 8)
check("native_target_refuses_proposed", allocator["evaluate_target"](pid,tasks,[])==(None,"TARGET_TASK_NOT_QUEUED"))
check("not_ranked_eligible", pid not in [t["task_id"] for t in tasks.values() if t["status"]=="queued" and allocator["dependencies_complete"](t,tasks)])
# Catalog floor fixture is constructed in memory only, never issued or routed.
floor={"task_id":pid,"requested_at":parent["requested_at"],"repository_full_name":"StegVerse-Labs/Site","required_dependency_surface":scope["dependency_surfaces"][0],"purpose":"MINIMUM_SOURCE_CATALOG_FRESHNESS_ONLY","task_eligibility_effect":"NONE","scope_sha256":consumer["stable_hash"](scope)}
check("actual_native_floor_pass", consumer["validate_source_catalog_floor"](root,{"source_catalog_floor":floor})["task_status_observed"]=="proposed")
bad=copy.deepcopy(floor); bad["scope_sha256"]="0"*64
try:
    consumer["validate_source_catalog_floor"](root,{"source_catalog_floor":bad})
except RuntimeError as exc:
    check("changed_floor_refused","scope digest mismatch" in str(exc))
else:
    raise AssertionError("stale scope accepted")
check("no_parent_request_path", not any(pid in p.read_text(errors="ignore") for p in (root/"control/resident-execution-request.d").glob("*.json")))
print(json.dumps({"review_only":True,"uncovered_provisional_paths":sorted(review_only_remaining),"checks":checks,"count":len(checks),"candidate":pid,"authority_effect":"NONE","scope_floor_sha256":floor["scope_sha256"]},indent=2,sort_keys=True))
