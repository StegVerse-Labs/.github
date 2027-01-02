#!/usr/bin/env python3
"""Resident consumption of organization claim-allocator requests.

Every allocation attempt is a manifest-bound state transition with a retained
terminal disposition: ORGANIZATION_WORKER_CLAIM_GRANTED (ALLOW),
ORGANIZATION_WORKER_CLAIM_REFUSED (DENY) or ORGANIZATION_WORKER_CLAIM_FAIL_CLOSED.
Each is appended through the existing repository emitter and organization
aggregation, at ledger roots supplied by the materializer and never derived.

The fence is reconciled from the verified Organization claim-receipt chain, not
from a checkout projection: candidate = max(verified chain_max, verified
provenance floor) + 1, computed and appended inside the organization ledger's
existing append lock. A runtime generation behind the issued fences fails
closed; one ahead of them carries fences the chain does not record and fails
closed as unverified fence history.
An empty chain never mints a fence: no genesis is synthesized, and a fence is
minted only on a non-empty chain rooted at a receipt without predecessor,
continuous to HEAD and carrying the contract organization on every receipt.
That verification is hash-chain continuity only; it is not authenticated
organization custody and is never runtime ALLOW authority.
The Organization receipt is appended before the task's active projection and the
runtime claim registry are written, so a projection never exists without it.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Mapping

REQUEST_REL = Path("control/resident-execution-request.d/org-claim-allocator-001.json")
REQUEST_RELS = (
    REQUEST_REL,
    Path("control/resident-execution-request.d/org-claim-allocator-sdk-manifest-001.json"),
    Path("control/resident-execution-request.d/org-claim-allocator-sdk-structural-validator-001.json"),
    Path("control/resident-execution-request.d/org-claim-allocator-workspace-kv-site-001.json"),
)
# Projection only: the write-once records under CONSUMPTION_DIR are the evidence.
RECEIPT_REL = Path("receipts/sovereign-host/org-claim-allocator-request-consumption.latest.json")
CONSUMPTION_DIR = Path("receipts/sovereign-host/org-claim-allocator-consumptions")
GRANT_DIR = Path("receipts/sovereign-host/org-claim-allocator-grants")
ALLOCATOR_REL = Path("scripts/allocate_claims.py")
PROVENANCE_FLOOR_REL = Path("tasks/TASK-2026-0012.json")
PROVENANCE_FLOOR_POINTER = "predecessor_provenance.allocator_fence"
FENCE_HISTORY_UNVERIFIED = "LEDGER_HEAD_OR_FENCE_HISTORY_UNVERIFIED"
ORGANIZATION_APPEND_FAILED = "ORGANIZATION_APPEND_FAILED"
GRANT_EPOCH_NOT_CARRIER_SUPPLIED = "GRANT_EPOCH_NOT_CARRIER_SUPPLIED"
GRANT_EPOCH_INVALID = "GRANT_EPOCH_INVALID"
# What the chain verification establishes, and all it establishes.
CUSTODY_AUTHENTICATION = "HASH_CHAIN_CONTINUITY_ONLY"
PREDECESSOR_PROVENANCE_IMMUTABLE = "PREDECESSOR_PROVENANCE_IMMUTABLE"
GRANTED = "ORGANIZATION_WORKER_CLAIM_GRANTED"
REFUSED = "ORGANIZATION_WORKER_CLAIM_REFUSED"
FAIL_CLOSED = "ORGANIZATION_WORKER_CLAIM_FAIL_CLOSED"
DISPOSITION = {GRANTED: "ALLOW", REFUSED: "DENY", FAIL_CLOSED: "FAIL_CLOSED"}
RETRY_ENTRYPOINT = "scripts/consume_org_claim_allocator_request.py::consume"
TASK_ID = "SHWP-ORG-CLAIM-ALLOCATOR-001"
MODE = "CANONICAL_ORGANIZATION_CLAIM_ALLOCATION"
HOSTED_ENV = (
    "GITHUB_ACTIONS", "CI", "RENDER", "RENDER_SERVICE_ID", "VERCEL", "VERCEL_ENV",
    "CF_PAGES", "CLOUDFLARE_WORKERS",
)
ORG_CONTRACT_REL = Path(".stegverse/transition-ledger/org-contract.json")
GIT_SCHEME = "git+"
EVENT_EPHEMERAL_ENTRYPOINT = ".github/workflows/organization-claim-allocator-transition-writer.yml"


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise RuntimeError(f"expected JSON object: {path}")
    return value


def stable_hash(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def truthy(value: str | None) -> bool:
    return str(value or "").strip().lower() not in {"", "0", "false", "no"}


def validate_request(request: dict[str, Any]) -> None:
    required = {
        "schema": "stegverse.resident-execution-request/v1",
        "state": "REQUESTED",
        "task_id": TASK_ID,
        "mode": MODE,
        "entrypoint": "scripts/consume_org_claim_allocator_request.py",
        "canonical_allocator": "scripts/allocate_claims.py",
        "credential_authority": "TV/TVC",
        "github_token_runtime_authority": "NONE",
        "authority_effect": "NONE_REQUEST_ONLY",
    }
    for key, expected in required.items():
        if request.get(key) != expected:
            raise RuntimeError(f"organization allocator request {key} mismatch")
    if request.get("repeat_on_resident_dispatch") is not True:
        raise RuntimeError("organization allocator request must be repeatable on resident dispatch")
    if request.get("github_token_required") is not False:
        raise RuntimeError("organization allocator request may not require GitHub token")
    if request.get("network_source_fetch_allowed") is not False:
        raise RuntimeError("organization allocator request may not allow network source fetch")
    if request.get("second_machine_required") is not False:
        raise RuntimeError("organization allocator request may not require a second machine")
    if request.get("heartbeat_grants_execution_authority") is not False:
        raise RuntimeError("heartbeat may not grant organization allocator authority")
    if request.get("request_grants_claim_authority") is not False:
        raise RuntimeError("resident request may not grant claim authority")
    if request.get("allocator_remains_claim_authority") is not True:
        raise RuntimeError("canonical allocator must remain claim authority")
    target = request.get("target_task_id")
    if target is not None and (not isinstance(target, str) or not target.startswith("TASK-")):
        raise RuntimeError("organization allocator request target_task_id invalid")


def parse_last_json(stdout: str) -> dict[str, Any] | None:
    for line in reversed([line.strip() for line in stdout.splitlines() if line.strip()]):
        try:
            value = json.loads(line)
        except Exception:
            continue
        if isinstance(value, dict):
            return value
    return None


def event_ephemeral_materialization(source: Path, repo_ledger_root: Any, org_ledger_root: Path | None) -> bool:
    """Whether this execution appends only to the manifest-declared non-posix Organization store.

    True only when no explicit Organization root is supplied, the Organization
    manifest declares a non-posix store with a ref, and the repository ledger
    is a git locator on that same declared ref. Such an execution leaves no
    chain on the host it ran on: every receipt is on the declared ref, and
    the ref's fast-forward publication is the only egress. It is not
    authority; the receipts it appends are the evidence.
    """
    if org_ledger_root is not None or repo_ledger_root is None:
        return False
    try:
        locus = load_json(source / ORG_CONTRACT_REL).get("organization_ledger")
    except Exception:
        return False
    if not isinstance(locus, dict) or locus.get("store") in (None, "posix") or not locus.get("ref"):
        return False
    text = str(repo_ledger_root)
    if not text.startswith(GIT_SCHEME):
        return False
    repository, separator, ref = text[len(GIT_SCHEME):].rpartition("#")
    return bool(separator and repository) and ref.partition(":")[0] == locus["ref"]


def clean_env(values: Mapping[str, str] | None = None, *, event_ephemeral: bool = False) -> dict[str, str]:
    """The allocator's environment. A hosted environment is refused unless this is an
    event-ephemeral materialization against the declared non-posix store
    (event_ephemeral_materialization); an explicit POSIX root stays refused there."""
    source = dict(os.environ if values is None else values)
    hosted = [name for name in HOSTED_ENV if truthy(source.get(name))]
    if hosted and not event_ephemeral:
        raise RuntimeError("hosted environment may not execute resident organization allocator: " + ",".join(sorted(hosted)))
    env = {}
    for key in ("PATH", "HOME", "LANG", "LC_ALL"):
        if source.get(key):
            env[key] = source[key]
    env["STEGVERSE_TV_TVC_CREDENTIAL_AUTHORITY"] = "TV/TVC"
    env["STEGVERSE_GITHUB_TOKEN_RUNTIME_AUTHORITY"] = "NONE"
    return env




def validate_source_catalog_floor(source: Path, request: dict[str, Any]) -> dict[str, Any]:
    floor = request.get("source_catalog_floor")
    if not isinstance(floor, dict):
        raise RuntimeError("organization allocator request source catalog floor missing")
    task_id = floor.get("task_id")
    if not isinstance(task_id, str) or not task_id:
        raise RuntimeError("organization allocator source catalog floor task missing")
    task_path = source / "tasks" / f"{task_id}.json"
    if not task_path.is_file():
        raise RuntimeError(f"STALE_SOURCE_CATALOG: required task missing: {task_id}")
    task = load_json(task_path)
    if task.get("task_id") != task_id:
        raise RuntimeError("STALE_SOURCE_CATALOG: task identity mismatch")
    if task.get("requested_at") != floor.get("requested_at"):
        raise RuntimeError("STALE_SOURCE_CATALOG: requested_at floor mismatch")
    mandatory = (task.get("requirements") or {}).get("mandatory") or []
    repository = floor.get("repository_full_name")
    surface = floor.get("required_dependency_surface")
    matched = False
    matched_scope = None
    for requirement in mandatory:
        if not isinstance(requirement, dict):
            continue
        repo = (requirement.get("repository") or {}).get("full_name")
        scope = requirement.get("scope") or {}
        surfaces = (scope.get("dependency_surfaces") or [])
        if repo == repository and surface in surfaces:
            matched = True
            matched_scope = scope
            break
    if not matched or not isinstance(matched_scope, dict):
        raise RuntimeError("STALE_SOURCE_CATALOG: required repository/dependency surface missing")
    observed_scope_sha256 = stable_hash(matched_scope)
    expected_scope_sha256 = floor.get("scope_sha256")
    if not isinstance(expected_scope_sha256, str) or len(expected_scope_sha256) != 64:
        raise RuntimeError("source catalog floor scope digest missing")
    if observed_scope_sha256 != expected_scope_sha256:
        raise RuntimeError(
            "STALE_SOURCE_CATALOG: claim scope digest mismatch "
            + observed_scope_sha256 + " != " + expected_scope_sha256
        )
    if floor.get("purpose") != "MINIMUM_SOURCE_CATALOG_FRESHNESS_ONLY":
        raise RuntimeError("source catalog floor purpose mismatch")
    if floor.get("task_eligibility_effect") != "NONE":
        raise RuntimeError("source catalog floor may not determine task eligibility")
    return {
        "state": "SOURCE_CATALOG_FLOOR_SATISFIED",
        "task_id": task_id,
        "requested_at": task.get("requested_at"),
        "repository_full_name": repository,
        "required_dependency_surface": surface,
        "scope_sha256": observed_scope_sha256,
        "task_status_observed": task.get("status"),
        "task_eligibility_effect": "NONE",
        "network_fetch_performed": False,
        "authority_effect": "NONE_FRESHNESS_ONLY",
    }

# This map declares routing only. Neither a filename nor an epoch grants a claim.
SITE_ROUTES = {
    REQUEST_REL.with_name("org-claim-allocator-site-social-001.json"):
        ("TASK-2026-0017", "SITE-SOCIAL-PRESENCE-BOOTSTRAP-REMEDIATION-001",
         "RESIDENT-EXEC-ORG-CLAIM-ALLOCATOR-SITE-SOCIAL-001"),
    REQUEST_REL.with_name("org-claim-allocator-site-enforcement-001.json"):
        ("TASK-2026-0018", "SITE-MAIN-MERGE-GATE-ENFORCEMENT-001",
         "RESIDENT-EXEC-ORG-CLAIM-ALLOCATOR-SITE-ENFORCEMENT-001"),
    REQUEST_REL.with_name("org-claim-allocator-site-gallery-001.json"):
        ("TASK-2026-0020", "KV-AVATAR-ARTKV-CREATOR-ECONOMY-001",
         "RESIDENT-EXEC-ORG-CLAIM-ALLOCATOR-SITE-GALLERY-001"),
    # Proposed parent maintenance route. This is a routing label only, not an
    # issued request, ingress materialization, admission, or branch claim.
    REQUEST_REL.with_name("org-claim-allocator-site-recheck-001.json"):
        ("TASK-2026-0019", "SITE-RECHECK-CLAIM-COSV-REMEDIATION-001",
         "RESIDENT-EXEC-ORG-CLAIM-ALLOCATOR-SITE-RECHECK-001"),
}


SITE_DEPENDENCY_SURFACES = {
    "TASK-2026-0017": "site:social-presence",
    "TASK-2026-0018": "site:main-merge-enforcement",
    "TASK-2026-0020": "site:workspace-device-kv",
    "TASK-2026-0019": "site:domain-node-claim-cosv-maintenance",
}


GALLERY_TASK = "TASK-2026-0020"
GALLERY_GOAL = "KV-AVATAR-ARTKV-CREATOR-ECONOMY-001"
GALLERY_COSV = "10100000110000"


SITE_ADMISSION_TASKS = {"TASK-2026-0017", "TASK-2026-0018", "TASK-2026-0019"}


# Pin the original social ingress identity. This is ONLY a source consistency
# gate on the canonical projection; it does not authenticate a TV/TVC receipt,
# mint admission, or replace the actual native prior-consumption verification.
SITE_SOCIAL_INGRESS = {
    "materialization_id": "INTR-MAT-3c244a8672c45815167048b1",
    "request_hash": "sha256:930b785c811c54e93df148d46b05b407bbe488b59cbab4b464d24be7f1f3045f",
    "payload_hash": "sha256:65880da1c9b17b7103ec466ebe3d418c620a820d6d3854852e19ecec33201cee",
}


# Separate original enforcement intake, reviewed as source consistency only.
SITE_ENFORCEMENT_INGRESS = {
    "materialization_id": "INTR-MAT-e4859152588201a8a312f2fa",
    "request_hash": "sha256:71c7a6445918a79ab2c5e6d3d5a24b41bcb7f9f4a39e8c994ed481af7e62bf95",
    "payload_hash": "sha256:1765d007d2ddc863b901039b5f7be2eeac41b1c7471691db2e1573f85617c81c",
}


def require_site_ingress_projection(
        source: Path, catalog: Mapping[str, Any], target: str, goal: str) -> None:
    """Check the existing admission projection before a scoped request is selected.

    The actual ingress, consumption and claim/fence receipts must still
    originate in their existing native authorities. This gate neither verifies
    a signature from source metadata nor creates an authorization.
    """
    prefix = "GALLERY" if target == GALLERY_TASK else "SITE"
    ref = catalog.get("canonical_task_record")
    try:
        record = load_json(source / str(ref))
        registry = load_json(source / "data/canonical-task-registry.json")
    except (OSError, ValueError, RuntimeError) as exc:
        raise RuntimeError(f"{prefix}_CANONICAL_INGRESS_NOT_PROJECTED") from exc
    rows = [row for row in registry.get("tasks", []) if isinstance(row, dict)
            and row.get("task_id") == goal]
    if len(rows) != 1 or rows[0] != record:
        raise RuntimeError(f"{prefix}_CANONICAL_PROJECTION_MISMATCH")
    runtime = record.get("runtime_refs")
    claim = record.get("worker_claim")
    completion = record.get("completion")
    evidence = record.get("existing_evidence_refs")
    if (record.get("task_id") != goal
            or record.get("correlation_id") != goal
            or (target == GALLERY_TASK and record.get("cosv_task_vector") != GALLERY_COSV)
            or record.get("coordination_state") not in {"INGRESS_ADMITTED", "CLAIMABLE"}
            or not isinstance(runtime, dict) or runtime.get("ingress_state") != "INGRESS_ADMITTED"
            or not isinstance(claim, dict) or claim.get("authority") != "WORKERCOORDINATOR"
            or claim.get("claim_ref") is not None or claim.get("fence_ref") is not None
            or not isinstance(completion, dict) or completion.get("claimed") is not False
            or completion.get("validated") is not False or not isinstance(evidence, list)):
        raise RuntimeError(f"{prefix}_CANONICAL_INGRESS_NOT_PROJECTED")
    mid = runtime.get("materialization_id")
    if (not isinstance(mid, str) or not mid.startswith("INTR-MAT-")
            or len(mid) != 33 or any(ch not in "0123456789abcdef" for ch in mid[9:])):
        raise RuntimeError(f"{prefix}_CANONICAL_INGRESS_REFERENCE_INVALID")
    for field in ("request_hash", "payload_hash"):
        digest = runtime.get(field)
        if (not isinstance(digest, str) or not digest.startswith("sha256:")
                or len(digest) != 71 or any(ch not in "0123456789abcdef" for ch in digest[7:])):
            raise RuntimeError(f"{prefix}_CANONICAL_INGRESS_REFERENCE_INVALID")
    for field in ("ingress_receipt_ref", "consumption_receipt_ref"):
        value = runtime.get(field)
        if not isinstance(value, str) or not value.strip() or value not in evidence:
            raise RuntimeError(f"{prefix}_CANONICAL_INGRESS_REFERENCE_INVALID")

    if target == "TASK-2026-0017" and any(
            runtime[key] != value for key, value in SITE_SOCIAL_INGRESS.items()):
        raise RuntimeError("SITE_SOCIAL_ORIGINAL_INGRESS_MISMATCH")
    if target == "TASK-2026-0018" and any(
            runtime[key] != value for key, value in SITE_ENFORCEMENT_INGRESS.items()):
        raise RuntimeError("SITE_ENFORCEMENT_ORIGINAL_INGRESS_MISMATCH")
    if target == "TASK-2026-0019":
        if any(runtime[key] == value for key, value in SITE_SOCIAL_INGRESS.items()):
            raise RuntimeError("SITE_PARENT_CHILD_INGRESS_REUSE")
        if any(runtime[key] == value for key, value in SITE_ENFORCEMENT_INGRESS.items()):
            raise RuntimeError("SITE_PARENT_ENFORCEMENT_INGRESS_REUSE")


def single_site_request(source: Path, root: Path, rel: Path):
    path = root / rel
    if path.is_symlink() or not path.is_file() or path.resolve() != root.resolve() / rel:
        raise RuntimeError("SITE_REQUEST_PATH_INVALID")
    request = load_json(path)
    validate_request(request)
    target, goal, request_id = SITE_ROUTES[rel]
    floor = request.get("source_catalog_floor") or {}
    if (request.get("target_task_id") != target or request.get("request_id") != request_id
            or floor.get("required_dependency_surface") != SITE_DEPENDENCY_SURFACES[target]
            or floor.get("task_id") != target or floor.get("repository_full_name") != "StegVerse-Labs/Site"):
        raise RuntimeError("SITE_REQUEST_BINDING_MISMATCH")
    observed = validate_source_catalog_floor(source, request)
    catalog = load_json(source / "tasks" / (target + ".json"))
    if catalog.get("canonical_task_record") != "data/canonical-task-records/" + goal + ".json":
        raise RuntimeError("SITE_CATALOG_GOAL_MISMATCH")
    if observed.get("task_status_observed") != "queued":
        raise RuntimeError("TARGET_TASK_NOT_QUEUED")
    if target == GALLERY_TASK or target in SITE_ADMISSION_TASKS:
        require_site_ingress_projection(source, catalog, target, goal)
    return request


def request_paths(source: Path, root: Path):
    """Keep legacy dispatch unchanged unless a single Site request is selected."""
    matches = list((root / REQUEST_REL.parent).glob("org-claim-allocator-site-*.json"))
    if not matches:
        return tuple(rel for rel in REQUEST_RELS if (root / rel).is_file())
    if len(matches) != 1 or matches[0].relative_to(root) not in SITE_ROUTES:
        raise RuntimeError("SITE_REQUEST_AMBIGUOUS_OR_UNKNOWN")
    rel = matches[0].relative_to(root)
    if any((root / old).exists() for old in REQUEST_RELS):
        raise RuntimeError("MIXED_ALLOCATOR_RUNTIME")
    single_site_request(source, root, rel)
    return (rel,)


def verify_site_attempt(source: Path, root: Path, result: Mapping[str, Any]):
    paths = request_paths(source, root)
    if not any(rel in SITE_ROUTES for rel in paths):
        return
    rel, = paths
    req = single_site_request(source, root, rel)
    target = req["target_task_id"]
    if ("attempts" in result or result.get("request_ref") != rel.as_posix()
            or result.get("target_task_id") != target or result.get("request_id") != req["request_id"]
            or result.get("request_sha256") != stable_hash(req)
            or result.get("transition_class") not in DISPOSITION
            or result.get("disposition") != DISPOSITION[result["transition_class"]]):
        raise RuntimeError("SITE_DISPOSITION_MISMATCH")
    if result["transition_class"] == GRANTED:
        fence = result.get("fencing_token")
        if (result.get("selected_task_id") != target or result.get("claim_task_id") != target
                or result.get("claim_grant_occurred") is not True or result.get("fence_issued") is not True
                or type(fence) is not int or fence < 1 or not result.get("organization_receipt_sha256")
                or result.get("organization_disposition_retained") is not True):
            raise RuntimeError("SITE_GRANT_MISMATCH")
    elif result.get("claim_grant_occurred") is not False or result.get("fencing_token") is not None:
        raise RuntimeError("SITE_REFUSAL_INCONSISTENT")


def workflow_request_paths(source: Path, event: str, payload: Mapping[str, Any]):
    """Select a single changed Site request, never queue every resident target beside it."""
    if event == "workflow_dispatch":
        inputs = payload.get("inputs")
        if inputs is None:
            inputs = {}
        fields = ("request_path", "request_sha256", "target_task_id")
        if not isinstance(inputs, Mapping) or set(inputs) - set(fields):
            raise RuntimeError("SITE_DISPATCH_INPUTS_INVALID")
        values = tuple(inputs.get(field, "") for field in fields)
        # Preserve the incumbent's legacy no-input operation, but an explicit
        # Site retry can never fall back to that operation.
        if all(value in ("", None) for value in values):
            return tuple(rel for rel in REQUEST_RELS if (source / rel).is_file())
        if not all(isinstance(value, str) and value for value in values):
            raise RuntimeError("SITE_DISPATCH_INPUTS_INVALID")
        if payload.get("ref") not in ("main", "refs/heads/main"):
            raise RuntimeError("SITE_DISPATCH_MAIN_REQUIRED")
        path, raw_digest, target = values
        rel = Path(path)
        if path != rel.as_posix() or rel not in SITE_ROUTES:
            raise RuntimeError("SITE_DISPATCH_PATH_NOT_ALLOWLISTED")
        if target != SITE_ROUTES[rel][0]:
            raise RuntimeError("SITE_DISPATCH_TARGET_MISMATCH")
        if len(raw_digest) != 64 or any(ch not in "0123456789abcdef" for ch in raw_digest):
            raise RuntimeError("SITE_DISPATCH_DIGEST_INVALID")
        request = single_site_request(source, source, rel)
        committed = subprocess.run(
            ["git", "show", f"HEAD:{rel.as_posix()}"], cwd=source, capture_output=True,
        )
        if committed.returncode != 0:
            raise RuntimeError("SITE_DISPATCH_REQUEST_NOT_COMMITTED")
        raw = (source / rel).read_bytes()
        if (raw != committed.stdout or hashlib.sha256(committed.stdout).hexdigest() != raw_digest
                or json.loads(raw) != request):
            raise RuntimeError("SITE_DISPATCH_REQUEST_BYTES_MISMATCH")
        return (rel,)
    if event == "push":
        base = payload["before"]
    elif event == "pull_request":
        base = payload["pull_request"]["base"]["sha"]
    else:
        raise RuntimeError("UNEXPECTED_ALLOCATOR_EVENT")
    if len(base) != 40 or any(c not in "0123456789abcdef" for c in base):
        raise RuntimeError("INVALID_ALLOCATOR_BASE")
    delta = subprocess.check_output(
        ["git", "diff", "--no-renames", "--name-only", "-z", base, "HEAD", "--",
         str(REQUEST_REL.parent)], cwd=source)
    changed = {Path(os.fsdecode(p)) for p in delta.split(b"\0") if p}
    relevant = {p for p in changed if p.name.startswith("org-claim-allocator-")}
    if not any(p.name.startswith("org-claim-allocator-site-") for p in relevant):
        return tuple(rel for rel in REQUEST_RELS if (source / rel).is_file())
    if len(relevant) != 1 or not relevant.issubset(SITE_ROUTES):
        raise RuntimeError("SITE_REQUEST_AMBIGUOUS_OR_UNKNOWN")
    rel, = relevant
    single_site_request(source, source, rel)
    return (rel,)


def materialize_org_control_inputs(source: Path, runtime: Path) -> dict[str, Any]:
    """Append missing organization task definitions without overwriting runtime task state."""
    source_tasks = source / "tasks"
    runtime_tasks = runtime / "tasks"
    if not source_tasks.is_dir():
        raise RuntimeError("canonical organization task catalog missing")
    runtime_tasks.mkdir(parents=True, exist_ok=True)
    imported: list[str] = []
    preserved: list[str] = []
    superseded_queued: list[str] = []
    supersession_deferred_active: list[str] = []
    source_values: list[dict[str, Any]] = []
    for task_path in sorted(source_tasks.glob("TASK-*.json")):
        value = load_json(task_path)
        if value.get("task_id") != task_path.stem:
            raise RuntimeError(f"organization task identity mismatch: {task_path.name}")
        source_values.append(value)
        destination = runtime_tasks / task_path.name
        if destination.exists():
            preserved.append(task_path.name)
            continue
        destination.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        imported.append(task_path.name)

    for value in source_values:
        supersedes = value.get("supersedes")
        if not isinstance(supersedes, str) or not supersedes:
            continue
        prior_path = runtime_tasks / f"{supersedes}.json"
        if not prior_path.is_file():
            continue
        prior = load_json(prior_path)
        prior_status = prior.get("status")
        if prior_status in {"queued", "proposed"}:
            prior["status"] = "proposed"
            prior["flags"] = sorted(set((prior.get("flags") or []) + ["superseded"]))
            prior_path.write_text(json.dumps(prior, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            superseded_queued.append(supersedes)
        elif prior_status in {"active", "checkin_pending"}:
            supersession_deferred_active.append(supersedes)

    initialized: list[str] = []
    for rel in (Path("control/claims-active.json"), Path("control/queue.json")):
        destination = runtime / rel
        if destination.exists():
            continue
        source_path = source / rel
        if not source_path.is_file():
            raise RuntimeError(f"canonical organization control input missing: {rel}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(source_path.read_bytes())
        initialized.append(rel.as_posix())

    return {
        "state": "CONTROL_INPUTS_READY",
        "imported_task_files": imported,
        "preserved_runtime_task_files": preserved,
        "superseded_queued_task_ids": superseded_queued,
        "supersession_deferred_active_task_ids": supersession_deferred_active,
        "initialized_control_files": initialized,
        "runtime_task_state_overwritten": False,
        "network_source_fetch_performed": False,
        "authority_effect": "NONE_LOCAL_MATERIALIZATION_ONLY",
    }


class OrganizationAppendFailed(Exception):
    """The repository receipt was appended; the organization receipt consuming it was not."""

    def __init__(self, repository_receipt: Mapping[str, Any], cause: BaseException):
        super().__init__(ORGANIZATION_APPEND_FAILED + ": " + type(cause).__name__)
        self.repository_receipt = repository_receipt
        self.detail = type(cause).__name__ + ": " + str(cause)


class ClaimFailClosed(Exception):
    """An allocation attempt that cannot reach ALLOW or DENY; no fence is issued."""

    def __init__(self, predicate: str, detail: str, repair: str):
        super().__init__(predicate + ": " + detail)
        self.predicate = predicate
        self.detail = detail
        self.repair = repair


def require_grant_request_binding(evidence: Mapping[str, Any], request_sha256: str,
                                  claim_task: str, target: str | None) -> None:
    """Refuse a retained grant unless its consumed request is this exact request.

    The Organization boundary carries request_sha256 (canonical request JSON,
    which binds request_id and target_task_id). Task identity alone is not
    intake identity. A mismatched prior grant remains in fence history and
    must be reconciled; this guard never allocates a replacement fence.
    """
    if (not isinstance(request_sha256, str) or len(request_sha256) != 64
            or any(char not in "0123456789abcdef" for char in request_sha256)
            or not isinstance(claim_task, str) or not claim_task.startswith("TASK-")
            or evidence.get("request_sha256") != request_sha256
            or evidence.get("task_id") != claim_task
            or (target is not None and target != claim_task)):
        raise ClaimFailClosed(
            "PRIOR_GRANT_REQUEST_BINDING_MISMATCH",
            "retained Organization grant does not bind the current request digest and task",
            "reconcile the original intake and retained grant with the existing owner; "
            "do not reissue or project a different request's grant")


# The repair each allocator refusal names, so a refused claim always carries
# required_evidence_or_repair. Predicates are scripts/allocate_claims.py's.
ALLOCATOR_REFUSAL_REPAIR = {
    "NO_ELIGIBLE_TASK": "queue an admissible, dependency-complete, conflict-free task in tasks/",
    "TARGET_TASK_NOT_QUEUED": "the targeted task must exist in tasks/ with status queued",
    "DEPENDENCIES_INCOMPLETE": "complete every task the targeted task lists in dependencies",
    "NOT_ADMISSIBLE": "declare dependency_surfaces (or dependency_surface_exempt) on every mutable mandatory claim "
                      "of the targeted task; the allocator does not admit it otherwise",
    "CONFLICTS_WITH_HELD_CLAIM": "wait for the conflicting held claim to be released, then retry",
}


class OrganizationLedgerNotAdmitted(ClaimFailClosed):
    """The Organization ledger the manifest declares was not admitted; nothing is read or appended (OL-3)."""


class OrganizationReadbackRefused(ClaimFailClosed):
    """The existing verifier refused an Organization receipt; its refusal passes through unchanged."""

    def __init__(self, refusal: Mapping[str, Any]):
        super().__init__(refusal["failed_predicate"], str(refusal.get("detail") or ""),
                         "supply an organization ledger root whose receipt verifies, bound to its repository receipt")
        self.refusal = dict(refusal)


# Serializes the by-name binding below; concurrent materializations share one process.
_RECEIPT_CUSTODY_LOAD = threading.Lock()


def _load_module(name: str, path: Path):
    if not path.is_file():
        raise ClaimFailClosed("ORGANIZATION_EMITTER_MISSING", str(path), "materialize the canonical ledger emitters")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def organization_ledger_locus(organization: Any, org_ledger_root: Path | None) -> tuple[Path | None, Any]:
    """The Organization ledger this execution appends to: (POSIX root, None) or (None, declared store).

    An explicit root is a POSIX root, admitted only under a declared
    {store: posix}; under any other declaration it is FAIL_CLOSED
    ORGANIZATION_LEDGER_STORE_KIND_MISMATCH before anything is read or
    appended (OL-3), so a second chain is never forked beside the declared
    store. Without one, a declared {store: posix} still needs the root
    supplied, as before; any other declaration is the store
    organization_store() selects.
    """
    if org_ledger_root is not None:
        try:
            organization.refuse_explicit_posix_root()
        except organization.LedgerStoreKindMismatch as exc:
            raise OrganizationLedgerNotAdmitted(exc.failed_predicate, str(exc), exc.repair) from exc
        return Path(org_ledger_root).expanduser().resolve(), None
    locus = organization.C.get(organization.LEDGER_LOCUS_KEY)
    if not isinstance(locus, dict) or locus.get("store") in (None, "posix"):
        raise OrganizationLedgerNotAdmitted("LEDGER_LOCATION_REQUIRED_FROM_MATERIALIZER", "ledger roots not supplied",
                                            "supply --repo-ledger-root and --org-ledger-root")
    try:
        return None, organization.organization_store()
    except organization.LedgerLocationRequired as exc:
        raise OrganizationLedgerNotAdmitted(
            exc.failed_predicate, str(exc),
            getattr(exc, "repair", None) or "materialize this execution with " + exc.variable) from exc


def repository_ledger_store(emitter: Any, repo_ledger_root: Any) -> Any:
    """The repository ledger at the supplied location: a POSIX root, or a git locator.

    A `git+<repository>#<ref>:<namespace>` locator is the repository subtree of
    the designated ledger ref (contract.json repository_ledger_location); it is
    opened as that ref, never as a directory named after the locator.
    """
    text = str(repo_ledger_root)
    if text.startswith(GIT_SCHEME):
        return emitter.ledger_store.open_store(text)
    return emitter.ledger_store.PosixLedgerStore(Path(repo_ledger_root).expanduser().resolve())


def shares_organization_ref(repository_store: Any, organization_store: Any) -> bool:
    """Whether the repository chain is a subtree of the very ref the Organization store pins."""
    return (organization_store is not None
            and getattr(repository_store, "kind", None) == "GIT_REF"
            and getattr(organization_store, "kind", None) == "GIT_REF"
            and repository_store.git_dir == organization_store.git_dir
            and repository_store.ref == organization_store.ref)


def ledger_custody(source: Path, repo_ledger_root: Any, org_ledger_root: Path | None, *,
                   hb_epoch: int | None = None, event_ephemeral: bool = False) -> dict[str, Any]:
    """The existing emitters, at the ledger roots this execution was supplied.

    The Organization ledger is the supplied POSIX root only under a declared
    {store: posix}; otherwise it is the declared store (organization_ledger_locus).
    `hb_epoch` is the epoch this execution was supplied; every append through
    this custody carries it, and none is made without it.
    An event-ephemeral materialization is admitted only when its repository
    chain is the subtree of that same declared ref, so nothing it appends
    stays on the host it ran on.
    """
    emitter = _load_module("org_claim_repository_ledger", source / ".stegverse/transition-ledger/emit.py")
    organization = _load_module("org_claim_organization_ledger", source / "resident-runtime/aggregate_repo_transition.py")
    organization_root, organization_store = organization_ledger_locus(organization, org_ledger_root)
    # The EXISTING Organization receipt verifier, bound to the ledger module just
    # loaded: it imports that module by name, so the name resolves to it while it loads.
    with _RECEIPT_CUSTODY_LOAD:
        previous = sys.modules.get("aggregate_repo_transition")
        sys.modules["aggregate_repo_transition"] = organization
        try:
            receipt_custody = _load_module("org_claim_organization_receipt_custody",
                                           source / "resident-runtime/organization_batch_custody.py")
        finally:
            if previous is None:
                sys.modules.pop("aggregate_repo_transition", None)
            else:
                sys.modules["aggregate_repo_transition"] = previous
    repository_store = repository_ledger_store(emitter, repo_ledger_root)
    shared_ref = shares_organization_ref(repository_store, organization_store)
    if event_ephemeral and not shared_ref:
        raise OrganizationLedgerNotAdmitted(
            "EVENT_EPHEMERAL_REPOSITORY_LEDGER_NOT_ON_DECLARED_REF",
            "the repository ledger is not the subtree of the declared Organization ledger ref",
            "supply --repo-ledger-root as git+<checkout>#<declared ref>:<repository_ledger_location.namespace>")
    return {
        "emitter": emitter,
        "organization_ledger": organization,
        "organization_receipt_custody": receipt_custody,
        "repository_store": repository_store,
        "organization_root": organization_root,
        "organization_store": organization_store,
        "hb_epoch": hb_epoch,
        "shared_ref": shared_ref,
        "event_ephemeral": bool(event_ephemeral),
    }


def organization_target(custody: Mapping[str, Any]) -> Any:
    """The POSIX root, or the declared store, every Organization append and readback addresses."""
    return custody["organization_root"] if custody["organization_root"] is not None else custody["organization_store"]


def verify_organization_chain(custody: Mapping[str, Any]) -> dict[str, Any]:
    """Walk the organization chain from HEAD, recomputing every receipt digest.

    A root that is absent, empty, has receipts but no HEAD, or whose chain does
    not recompute is unverified, and an unverified chain cannot issue a fence.
    An empty chain is never accepted: nothing here can authenticate a genesis,
    and none is synthesized. What a verified chain establishes is hash-chain
    continuity only, never authenticated organization custody.
    """
    org = custody["organization_ledger"]
    root = custody["organization_root"]

    def unverified(detail: str) -> ClaimFailClosed:
        return ClaimFailClosed(FENCE_HISTORY_UNVERIFIED, detail,
                               "supply an organization ledger root whose HEAD and chain verify")

    if root is None:
        return _verify_store_chain(custody, unverified)
    if not root.is_dir():
        raise unverified("organization ledger root absent")
    receipts = root / "receipts"
    head_path = root / "HEAD.json"
    if not head_path.is_file():
        # An empty chain, initialized receipts/ directory or not, cannot vouch
        # that no fence was ever issued: it is indistinguishable from a lost or
        # unmaterialized ledger location.
        if receipts.is_dir() and any(receipts.glob("*.json")):
            raise unverified("organization receipts present without HEAD")
        raise unverified("organization chain empty: no authenticated genesis")
    try:
        head = org.load(head_path)
    except Exception as exc:
        raise unverified("HEAD unreadable: " + type(exc).__name__) from exc
    if head.get("organization") != org.C["organization"]:
        raise unverified("HEAD organization mismatch")
    chain: list[dict[str, Any]] = []
    seen: set[str] = set()
    cursor = head.get("receipt_sha256")
    if not isinstance(cursor, str) or not cursor.startswith("sha256:"):
        raise unverified("HEAD receipt digest invalid")
    while cursor:
        if cursor in seen:
            raise unverified("organization chain cycle")
        seen.add(cursor)
        path = receipts / (cursor.split(":", 1)[1] + ".json")
        if not path.is_file():
            raise unverified("organization chain receipt missing: " + cursor)
        row = org.load(path)
        body = dict(row)
        claimed = body.pop("receipt_sha256", None)
        if claimed != cursor or org.sha(body) != claimed or row.get("organization") != org.C["organization"]:
            raise unverified("organization chain receipt does not recompute: " + cursor)
        chain.append(row)
        cursor = row.get("previous_receipt_sha256")
    chain.reverse()
    # Non-empty, rooted at a receipt without predecessor, continuous to HEAD.
    if not chain or chain[0].get("previous_receipt_sha256") is not None:
        raise unverified("organization chain not rooted")
    for earlier, later in zip(chain, chain[1:]):
        if later.get("previous_receipt_sha256") != earlier["receipt_sha256"]:
            raise unverified("organization chain discontinuous at " + later["receipt_sha256"])
    if chain[-1]["receipt_sha256"] != head["receipt_sha256"]:
        raise unverified("organization HEAD is not the chain tip")
    return {"head_sha256": head["receipt_sha256"], "receipts": chain,
            "custody_authentication": CUSTODY_AUTHENTICATION}


def _verify_store_chain(custody: Mapping[str, Any], unverified) -> dict[str, Any]:
    """verify_organization_chain on the declared store, through the store's own read API (OL-3).

    The same predicates as the POSIX walk: HEAD and every receipt read by key
    from one store, each digest recomputed, rooted and continuous to HEAD.
    """
    org = custody["organization_ledger"]
    store = custody["organization_store"]
    keys = org.ledger_store
    try:
        head = store.get(keys.HEAD_KEY)
    except Exception as exc:
        raise unverified("HEAD unreadable: " + type(exc).__name__) from exc
    if head is None:
        if store.list_prefix(keys.RECEIPT_PREFIX):
            raise unverified("organization receipts present without HEAD")
        raise unverified("organization chain empty: no authenticated genesis")
    if head.get("organization") != org.C["organization"]:
        raise unverified("HEAD organization mismatch")
    chain: list[dict[str, Any]] = []
    seen: set[str] = set()
    cursor = head.get("receipt_sha256")
    if not isinstance(cursor, str) or not cursor.startswith("sha256:"):
        raise unverified("HEAD receipt digest invalid")
    while cursor:
        if cursor in seen:
            raise unverified("organization chain cycle")
        seen.add(cursor)
        row = store.get(keys.receipt_key(cursor))
        if row is None:
            raise unverified("organization chain receipt missing: " + cursor)
        body = dict(row)
        claimed = body.pop("receipt_sha256", None)
        if claimed != cursor or org.sha(body) != claimed or row.get("organization") != org.C["organization"]:
            raise unverified("organization chain receipt does not recompute: " + cursor)
        chain.append(row)
        cursor = row.get("previous_receipt_sha256")
    chain.reverse()
    if not chain or chain[0].get("previous_receipt_sha256") is not None:
        raise unverified("organization chain not rooted")
    for earlier, later in zip(chain, chain[1:]):
        if later.get("previous_receipt_sha256") != earlier["receipt_sha256"]:
            raise unverified("organization chain discontinuous at " + later["receipt_sha256"])
    if chain[-1]["receipt_sha256"] != head["receipt_sha256"]:
        raise unverified("organization HEAD is not the chain tip")
    return {"head_sha256": head["receipt_sha256"], "receipts": chain,
            "custody_authentication": CUSTODY_AUTHENTICATION}


def chain_grants(chain: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Organization claim grants in chain order, as their receipts carry them."""
    grants = []
    for row in chain["receipts"]:
        evidence = row.get("boundary_evidence") or {}
        if evidence.get("operation") != GRANTED:
            continue
        fence = evidence.get("fencing_token")
        if not isinstance(fence, int) or isinstance(fence, bool) or fence < 1:
            raise ClaimFailClosed(FENCE_HISTORY_UNVERIFIED, "granted receipt fence invalid",
                                  "repair the organization claim receipt chain")
        # Continuity is all the chain proves; a grant claiming more is refused.
        label = evidence.get("custody_authentication")
        if label is not None and label != CUSTODY_AUTHENTICATION:
            raise ClaimFailClosed(FENCE_HISTORY_UNVERIFIED, "granted receipt overstates custody authentication",
                                  "repair the organization claim receipt chain")
        grants.append(row)
    return grants


def verify_grant_sources(custody: Mapping[str, Any], grants: list[dict[str, Any]]) -> None:
    """Read back the retained source receipt of every grant on the chain, through the existing verifier.

    A chain that recomputes proves only that Organization receipts are continuous. A grant counts toward
    fence history only if organization_readback binds it to the exact repository receipt it consumed, and
    organization_batch_custody.verified_organization_source_receipt reads that receipt back. The receipt
    must be this repository's own, carrying the grant's boundary evidence as record_transition carries it.
    It is never authenticated custody.
    """
    verifier = custody["organization_receipt_custody"]
    issuer = custody["emitter"].C["repository"]
    for row in grants:
        digest, transition_id = row["receipt_sha256"], row.get("source_transition_id")
        organization_readback(custody, digest, repository_receipt_sha256=retained_repository_receipt_sha256(custody, row),
                              transition_id=transition_id)
        try:
            _, source = verifier.verified_organization_source_receipt(
                organization_target(custody), digest, state_receipt_sha256=row["source_transition_sha256"],
                expected_transition_id=transition_id)
        except verifier.OrganizationReceiptRefused as exc:
            raise OrganizationReadbackRefused(exc.refusal()) from exc
        recorded = source.get("evidence") or {}
        carried = {"operation": source.get("transition_class"), **{key: recorded.get(key) for key in CARRIED},
                   **{key: recorded[key] for key in CARRIED_IF_RECORDED if key in recorded}}
        evidence = row["boundary_evidence"]
        if (source.get("schema") != "stegverse.repo-transition-receipt/v1" or source.get("repository") != issuer
                or source.get("transition_id") != transition_id
                or any(evidence.get(key) != value for key, value in carried.items())):
            raise ClaimFailClosed(FENCE_HISTORY_UNVERIFIED, "granted receipt source does not record this grant: " + digest,
                                  "repair the organization claim receipt chain")


def provenance_floor(source: Path) -> dict[str, Any]:
    """The fence already issued outside the chain, read from its provenance record."""
    path = source / PROVENANCE_FLOOR_REL
    try:
        task = load_json(path)
        provenance = task["predecessor_provenance"]
        fence = provenance["allocator_fence"]
    except Exception as exc:
        raise ClaimFailClosed(FENCE_HISTORY_UNVERIFIED, "predecessor provenance unreadable: " + str(PROVENANCE_FLOOR_REL),
                              "materialize " + PROVENANCE_FLOOR_REL.as_posix()) from exc
    if (not isinstance(fence, int) or isinstance(fence, bool) or fence < 1
            or provenance.get("allocator_generation") != fence
            or not isinstance(provenance.get("allocator_task"), str)
            or provenance.get("reactivation_or_scope_widening_allowed") is not False):
        raise ClaimFailClosed(FENCE_HISTORY_UNVERIFIED, "predecessor provenance incomplete or inconsistent",
                              "restore the immutable " + PROVENANCE_FLOOR_REL.as_posix() + " predecessor_provenance")
    return {
        "fence": fence,
        "provenance": PROVENANCE_FLOOR_REL.as_posix() + "#" + PROVENANCE_FLOOR_POINTER,
        "allocator_task": provenance.get("allocator_task"),
        "allocator_generation": provenance.get("allocator_generation"),
        "provenance_record_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


FENCE_FLOOR_REMATERIALIZATION_BASIS = "ORGANIZATION_CHAIN_MAX_FENCE_AND_PROVENANCE_FLOOR"


def rematerialize_runtime_claim_generation(runtime: Path, issued: int, *, chain_max: int,
                                           floor: Mapping[str, Any], head: str | None,
                                           initialized_from_source: bool, event_ephemeral: bool) -> dict[str, Any] | None:
    """Raise a stale, empty ephemeral runtime claim registry to the verified issued fence.

    Only in the event-ephemeral materialization, and only when this run initialized
    the runtime registry from the committed source copy (no runtime state is
    preserved) and that copy holds no claims. The generation is derived from the
    verified Organization chain (`chain_max`) and the immutable provenance floor,
    never from a clock and never lowered; the next fence is still issued + 1, so no
    fence is reissued. The committed control/claims-active.json is not touched: the
    basis is recorded in the transition's own receipt evidence. Anything else stays
    FAIL_CLOSED FENCE_GENERATION_BEHIND_ISSUED_FENCES.
    """
    path = runtime / "control/claims-active.json"
    state = load_json(path)
    generation = state.get("generation", 0)
    if (not event_ephemeral or not initialized_from_source or state.get("claims")
            or not isinstance(generation, int) or isinstance(generation, bool) or generation >= issued):
        return None
    state["generation"] = issued
    state["generation_basis"] = {
        "basis": FENCE_FLOOR_REMATERIALIZATION_BASIS,
        "chain_max_fence": chain_max,
        "provenance_floor_fence": floor["fence"],
        "provenance_floor_sha256": floor["provenance_record_sha256"],
        "organization_head_sha256": head,
        "source_generation": generation,
    }
    path.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return dict(state["generation_basis"], rematerialized_generation=issued,
                authority_effect="NONE_EPHEMERAL_RUNTIME_PROJECTION_ONLY")


def task_cosv(source: Path, task: Mapping[str, Any]) -> str | None:
    ref = task.get("canonical_task_record")
    if ref is None:
        return None
    try:
        return load_json(source / str(ref)).get("cosv_task_vector")
    except Exception as exc:
        raise ClaimFailClosed("CANONICAL_TASK_RECORD_UNRESOLVED", str(ref),
                              "materialize the task's canonical task record") from exc


def write_once(path: Path, value: Mapping[str, Any]) -> Path:
    """Create `path` atomically if absent; the same bytes again is a no-op, different bytes refuse."""
    rendered = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".once-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(rendered)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(name, path)
        except FileExistsError:
            if path.read_bytes() != rendered:
                raise RuntimeError("write_once_collision: " + path.name)
    finally:
        os.unlink(name)
    return path


def write_projection(path: Path, value: Mapping[str, Any], evidence_ref: Path) -> None:
    """Latest-pointer projection for observers. It is not evidence; `evidence_ref` is."""
    path.parent.mkdir(parents=True, exist_ok=True)
    projected = {**value, "projection_only": True, "evidence_role": "PROJECTION_ONLY_NOT_EVIDENCE",
                 "evidence_ref": evidence_ref.as_posix()}
    path.write_text(json.dumps(projected, indent=2, sort_keys=True) + "\n", encoding="utf-8")


@contextmanager
def organization_append_lock(org: Any, root: Path):
    """Hold the organization ledger's EXISTING append lock.

    `aggregate_transition` serializes on this same `.append.lock`. Holding it
    here, and appending through `_aggregate_transition_locked` beneath it, puts
    the chain read, the fence computation and the receipt that issues the fence
    in one critical section, so a concurrent materialization cannot mint the
    same fence. No second lock or CAS is introduced.
    """
    with (root / ".append.lock").open("a+b") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


@contextmanager
def organization_lock(custody: Mapping[str, Any]):
    """The existing POSIX append lock, or the declared store's own exclusive section.

    On the Git store, exclusive pins one committed snapshot and the append's
    compare-and-swap on that tip is the lock (ledger_store.GitLedgerStore), so
    a concurrent materialization that moved the ref loses the race FAIL_CLOSED.
    """
    if custody["organization_root"] is not None:
        with organization_append_lock(custody["organization_ledger"], custody["organization_root"]):
            yield
        return
    with custody["organization_store"].exclusive():
        yield


def predecessor_scope_sha256(source: Path, allocator_task: str) -> str | None:
    path = source / "tasks" / f"{allocator_task}.json"
    try:
        return stable_hash(load_json(path)["requirements"]["mandatory"])
    except Exception:
        return None


def verify_fence_history(runtime: Path, grants: list[dict[str, Any]], floor: Mapping[str, Any],
                         source: Path | None = None, custody: Mapping[str, Any] | None = None) -> None:
    """Refuse unless chain grants, the floor and retained grant evidence agree.

    Retained evidence above the floor must cite the chain receipt that granted
    it, with the same task, fence and claim scope. Evidence at or below the
    floor is PREDECESSOR_PROVENANCE_IMMUTABLE: accepted only when bound to the
    exact predecessor provenance record, its allocator task and, where the
    evidence carries one, that task's scope. There is no other bypass. With
    `custody`, every cited Organization receipt is read back through the
    existing verifier, bound to the repository receipt it consumes.
    """
    def conflict(detail: str) -> ClaimFailClosed:
        return ClaimFailClosed(FENCE_HISTORY_UNVERIFIED, detail,
                               "reconcile retained claim evidence with the organization chain and predecessor floor")

    by_fence: dict[int, str] = {}
    for row in grants:
        evidence = row["boundary_evidence"]
        fence, task = evidence["fencing_token"], evidence.get("task_id")
        if fence in by_fence and by_fence[fence] != task:
            raise conflict(f"fence {fence} granted to both {by_fence[fence]} and {task}")
        if fence <= floor["fence"]:
            raise conflict(f"chain grant fence {fence} does not exceed predecessor floor {floor['fence']}")
        cited = evidence.get("provenance_floor_sha256")
        if cited is not None and cited != floor["provenance_record_sha256"]:
            raise conflict("predecessor provenance changed since a recorded grant cited it")
        by_fence[fence] = task
    chain_receipts = {row["receipt_sha256"]: row for row in grants}
    directory = runtime / GRANT_DIR
    for path in sorted(directory.glob("*.json")) if directory.is_dir() else ():
        try:
            value = load_json(path)
        except Exception as exc:
            raise conflict("retained claim-grant evidence unreadable: " + path.name) from exc
        if value.get("projection_only") is True:
            continue
        task = value.get("task_id")
        fences = value.get("fencing_tokens")
        if not isinstance(task, str) or not isinstance(fences, list) or not fences:
            raise conflict("retained claim-grant evidence incomplete: " + path.name)
        cited = value.get("organization_receipt_sha256")
        if cited is not None and cited not in chain_receipts:
            raise conflict("retained claim-grant evidence cites a receipt absent from the chain: " + path.name)
        for fence in fences:
            if not isinstance(fence, int) or isinstance(fence, bool):
                raise conflict("retained claim-grant evidence fence invalid: " + path.name)
            if fence > floor["fence"]:
                if cited is None:
                    raise conflict(f"retained evidence {path.name} holds fence {fence} without its organization receipt")
                if custody is not None:
                    organization_readback(
                        custody, cited,
                        repository_receipt_sha256=retained_repository_receipt_sha256(custody, chain_receipts[cited]),
                        transition_id=chain_receipts[cited]["source_transition_id"])
                granted = chain_receipts[cited]["boundary_evidence"]
                for key, observed in (("task_id", task), ("fencing_token", fence),
                                      ("claim_scope_sha256", value.get("claim_scope_sha256"))):
                    if granted.get(key) != observed:
                        raise conflict(f"retained evidence {path.name} {key} differs from organization receipt {cited}")
                continue
            # At or below the floor the evidence is predecessor provenance, immutable.
            if value.get("provenance_floor_sha256") != floor["provenance_record_sha256"]:
                raise conflict(f"{PREDECESSOR_PROVENANCE_IMMUTABLE}: retained evidence {path.name} fence {fence} "
                               "is not bound to the predecessor provenance record")
            if task != floor["allocator_task"]:
                raise conflict(f"{PREDECESSOR_PROVENANCE_IMMUTABLE}: retained evidence {path.name} "
                               f"holds a predecessor fence for {task}")
            scope = value.get("claim_scope_sha256")
            if scope is not None and (source is None or scope != predecessor_scope_sha256(source, task)):
                raise conflict(f"{PREDECESSOR_PROVENANCE_IMMUTABLE}: retained evidence {path.name} "
                               "scope differs from the predecessor task")


CARRIED = ("disposition", "task_id", "fencing_token", "failed_predicate", "request_sha256",
           "claim_scope_sha256", "organization_head_sha256", "cosv_task_vector", "provenance_floor_sha256")
# Carried only when the repository evidence records it, so receipts written
# before it existed replay to the same organization receipt.
CARRIED_IF_RECORDED = ("custody_authentication",)


def record_transition(custody: Mapping[str, Any], transition_class: str, transition_id: str,
                      predecessor: str, evidence: dict[str, Any], *, organization: bool,
                      identity: tuple[str, ...], lock_held: bool = False,
                      hb_epoch: int | None = None) -> dict[str, Any]:
    """Append the repository receipt, then the organization receipt consuming it.

    `hb_epoch` is the carrier-supplied heartbeat epoch. Supplied, it passes
    through to both receipts, so neither falls back to a clock-derived
    reference; a grant is never recorded without it (consume_request refuses
    GRANT_EPOCH_NOT_CARRIER_SUPPLIED first).

    The organization receipt is built from the returned repository receipt, so
    a retry of a recorded transition consumes the same source with the same
    context and the organization ledger returns the receipt it already holds.
    A failed organization append raises OrganizationAppendFailed carrying the
    repository receipt; a retry reuses that exact receipt.
    """
    hb_epoch = custody.get("hb_epoch")
    if hb_epoch is None:
        # No supplied epoch in scope: nothing is read, appended or derived from a clock.
        kernel = custody["organization_ledger"].kernel
        raise kernel.SuppliedEpochRefused(kernel.no_epoch_caller_refusal(
            "scripts/consume_org_claim_allocator_request.py::record_transition", retry_entrypoint=RETRY_ENTRYPOINT))
    successor = "sha256:" + stable_hash({"transition_id": transition_id, "evidence": evidence})
    # The repository ledger compares the successor on every exact retry, and a
    # retry's evidence carries fields outside its identity (the Organization
    # head it observed moves once the first attempt is recorded). A retry of
    # the transition already recorded under the same identity names the
    # successor that attempt recorded; a different identity keeps its own
    # successor and collides.
    emitter, store = custody["emitter"], custody["repository_store"]
    prior = emitter.recorded(store, store.get(emitter.ledger_store.HEAD_KEY),
                             transition_id, transition_class)
    if prior is not None and all(
            (prior.get("evidence") or {}).get(key) == evidence.get(key) for key in identity):
        successor = prior["successor_state_sha256"]
    pinned = adopted = None
    if lock_held and custody.get("shared_ref"):
        pinned = custody["organization_store"]._snapshot()
    repository_receipt = custody["emitter"].append(
        transition_id, transition_class, predecessor, successor, evidence, "NONE",
        hb_epoch=hb_epoch, store=custody["repository_store"], idempotent_on=identity)
    if pinned is not None:
        adopted = adopt_repository_append(custody, pinned, repository_receipt)
    organization_receipt = None
    if organization:
        recorded = repository_receipt.get("evidence") or {}
        context = dict(
            org_transition_class="REPO_STATE_PROPAGATION",
            predecessor_org_state_sha256=repository_receipt["predecessor_state_sha256"],
            successor_org_state_sha256=repository_receipt["successor_state_sha256"],
            boundary_evidence={"operation": transition_class, **{key: recorded.get(key) for key in CARRIED},
                               **{key: recorded[key] for key in CARRIED_IF_RECORDED if key in recorded}},
            authority_effect="NONE", hb_epoch=hb_epoch)
        organization = custody["organization_ledger"]
        # The materializer-supplied repository ledger reaches aggregate only through its private channel.
        channel = organization._materialized_repository_ledger(custody["repository_store"])
        try:
            with channel:
                if adopted is not None and not adopted:
                    raise ClaimFailClosed("ORGANIZATION_LEDGER_SNAPSHOT_MOVED",
                                          "the shared ledger ref moved outside this transition's repository append",
                                          "retry; the repository receipt is retained and the organization append is replayed")
                if lock_held:
                    # Already inside the existing append lock: the same locked append
                    # aggregate_transition performs, without re-taking the lock.
                    held = ({"root": custody["organization_root"]} if custody["organization_root"] is not None
                            else {"store": custody["organization_store"]})
                    organization_receipt = organization._aggregate_transition_locked(
                        repository_receipt, **held, **context)
                else:
                    organization_receipt = organization.aggregate_transition(
                        repository_receipt, ledger=organization_target(custody), **context)
        except Exception as exc:
            raise OrganizationAppendFailed(repository_receipt, exc) from exc
    return {"repository_receipt": repository_receipt, "organization_receipt": organization_receipt}


def adopt_repository_append(custody: Mapping[str, Any], pinned: str | None,
                            repository_receipt: Mapping[str, Any]) -> bool:
    """Carry the Organization pin over this transition's own repository append on the shared ref.

    The repository chain is a subtree of the ref the Organization store pinned,
    so its append moved that ref. The pin advances only to a tip that is the
    pinned snapshot itself (an idempotent replay) or a commit whose sole parent
    is the pinned snapshot and whose repository HEAD is the receipt just
    appended. Anything else is a move this critical section did not make, and
    the Organization append is not attempted on it.
    """
    store = custody["organization_store"]
    tip = store._tip()
    if tip == pinned:
        return True
    parents = store._git("rev-list", "--parents", "-n", "1", tip).stdout.decode().split()[1:]
    repository_head = custody["repository_store"]._read(tip, custody["emitter"].ledger_store.HEAD_KEY)
    if parents != ([pinned] if pinned else []) or (repository_head or {}).get("receipt_sha256") != \
            repository_receipt.get("receipt_sha256"):
        return False
    store._pinned = (tip,)
    return True


def retained_repository_receipt_sha256(custody: Mapping[str, Any], row: Mapping[str, Any]) -> str | None:
    """The repository receipt the Organization ledger retained as this receipt's source, recomputed.

    aggregate_transition retains the exact source bytes under the ledger root it
    appended to, so a grant recorded by another runtime binds to the same bytes.
    """
    digest = row.get("source_transition_sha256")
    if not isinstance(digest, str) or not digest.startswith("sha256:"):
        return None
    org = custody["organization_ledger"]
    try:
        if custody["organization_root"] is None:
            retained = custody["organization_store"].get(org.ledger_store.source_key(digest))
        else:
            retained = org.load(custody["organization_root"] / "source-receipts" / (digest.split(":", 1)[1] + ".json"))
        return org.verify_source(retained)["repo_receipt_sha256"]
    except Exception:
        return None


def organization_readback(custody: Mapping[str, Any], digest: str | None, *,
                          repository_receipt_sha256: str | None, transition_id: str) -> str:
    """Read the Organization receipt back through organization_batch_custody.verified_organization_receipt.

    Bound to the exact ledger root the append used, the exact repository receipt
    it consumes and the deterministic transition id. A refusal raises
    OrganizationReadbackRefused carrying the verifier's own DENY or FAIL_CLOSED.
    Returns the readback's custody basis, which is never custody authority.
    """
    verifier = custody["organization_receipt_custody"]
    try:
        row = verifier.verified_organization_receipt(
            organization_target(custody), digest,
            state_receipt_sha256=repository_receipt_sha256, expected_transition_id=transition_id)
    except verifier.OrganizationReceiptRefused as exc:
        raise OrganizationReadbackRefused(exc.refusal()) from exc
    return verifier.readback_custody_basis(row)


def readback_state(refusal: Mapping[str, Any] | None) -> str:
    return "VERIFIED" if refusal is None else "REFUSED:" + refusal["failed_predicate"]


def run_allocator(runner, runtime: Path, env: Mapping[str, str], *args: str) -> dict[str, Any]:
    completed = runner(
        [sys.executable, str(runtime / ALLOCATOR_REL), *args],
        cwd=runtime, capture_output=True, text=True, check=False, timeout=120, env=dict(env),
    )
    result = parse_last_json(completed.stdout or "")
    if not isinstance(result, dict):
        raise ClaimFailClosed("ALLOCATOR_NO_MACHINE_RESULT", "returncode " + str(completed.returncode),
                              "materialize the canonical allocator")
    if result.get("state") == "ALLOCATOR_BUSY":
        raise ClaimFailClosed("ALLOCATOR_BUSY", "allocator lock held by pid " + str(result.get("allocator_lock_owner_pid")),
                              "retry after the holding allocator exits")
    return result


def verify_exact_grant_scope(source: Path, runtime: Path, task_id: str,
                             expected_scope: str | None) -> dict[str, Any]:
    """Compare the complete source and runtime mandatory lists before issuing
    or projecting a fence. One repository's catalog floor is insufficient.
    """
    values = []
    for root in (source, runtime):
        try:
            task = load_json(root / "tasks" / f"{task_id}.json")
            mandatory = task["requirements"]["mandatory"]
            exact = (task.get("task_id") == task_id and isinstance(mandatory, list)
                     and bool(mandatory) and stable_hash(mandatory) == expected_scope)
        except (OSError, RuntimeError, ValueError, KeyError, TypeError):
            exact = False
        if not exact:
            raise ClaimFailClosed("PRIOR_GRANT_SCOPE_MISMATCH",
                                  "current source or runtime mandatory scope differs from the planned or recorded grant",
                                  "reconcile exact scope with the native owner; do not issue or reproject a mismatched fence")
        values.append(task)
    if values[0].get("canonical_task_record") != values[1].get("canonical_task_record"):
        raise ClaimFailClosed("GRANT_CANONICAL_BINDING_MISMATCH",
                              "source and runtime canonical task binding differ",
                              "reconcile canonical task binding before granting or reprojecting")
    return values[0]


def runtime_claim_projection(runtime: Path, task_id: str) -> tuple[int, list[dict[str, Any]], str | None]:
    claims_state = load_json(runtime / "control/claims-active.json")
    generation = claims_state.get("generation", 0)
    if not isinstance(generation, int) or isinstance(generation, bool) or generation < 0:
        raise ClaimFailClosed("RUNTIME_CLAIM_REGISTRY_INVALID", "generation invalid",
                              "repair the runtime claim registry")
    claims = [c for c in (claims_state.get("claims") or []) if isinstance(c, dict) and c.get("task_id") == task_id]
    task_path = runtime / "tasks" / f"{task_id}.json"
    status = load_json(task_path).get("status") if task_path.is_file() else None
    return generation, claims, status


def retain_claim_grant_evidence(runtime: Path, task_id: str, fence: int, organization_receipt_sha256: str,
                                claim_scope_sha256: str | None) -> dict[str, Any]:
    """Write-once observation of the projected claim, keyed by task and generation."""
    _generation, granted, _status = runtime_claim_projection(runtime, task_id)
    granted = [c for c in granted if (c.get("lease") or {}).get("fencing_token") == fence]
    if not granted:
        raise RuntimeError("selected task has no retained canonical claim")
    dependency_surfaces = sorted({
        str(value).strip() for claim in granted
        for value in ((claim.get("scope") or {}).get("dependency_surfaces") or []) if str(value).strip()
    })
    snapshot = {"task_id": task_id, "claim_registry_generation": fence, "claims": granted}
    receipt = {
        "schema": "stegverse.org-claim-grant-observation/v1",
        "state": "CLAIM_GRANT_OBSERVED",
        "task_id": task_id,
        "claim_registry_generation": fence,
        "fencing_tokens": [fence],
        "dependency_surfaces": dependency_surfaces,
        "claims": granted,
        "claim_snapshot_sha256": stable_hash(snapshot),
        "organization_receipt_sha256": organization_receipt_sha256,
        "claim_scope_sha256": claim_scope_sha256,
        "custody_authentication": CUSTODY_AUTHENTICATION,
        "allocator_remains_claim_authority": True,
        "observation_grants_claim_authority": False,
        "heartbeat_grants_claim_authority": False,
        "github_token_required": False,
        "network_source_fetch_performed": False,
        "credential_authority": "TV/TVC",
        "second_machine_required": False,
        "authority_effect": "NONE_OBSERVATION_ONLY",
    }
    generation_rel = GRANT_DIR / f"{task_id}-G{fence}.json"
    latest_rel = GRANT_DIR / f"{task_id}.latest.json"
    write_once(runtime / generation_rel, receipt)
    write_projection(runtime / latest_rel, receipt, generation_rel)
    return {
        "state": "CLAIM_GRANT_EVIDENCE_RETAINED",
        "task_id": task_id,
        "claim_registry_generation": fence,
        "generation_receipt": generation_rel.as_posix(),
        "latest_receipt": latest_rel.as_posix(),
        "latest_receipt_is_projection_only": True,
        "claim_snapshot_sha256": receipt["claim_snapshot_sha256"],
        "custody_authentication": CUSTODY_AUTHENTICATION,
        "authority_effect": "NONE_OBSERVATION_ONLY",
    }


def _ledger_refusal(request: Mapping[str, Any] | None, detail: str, *,
                    predicate: str = "LEDGER_LOCATION_REQUIRED_FROM_MATERIALIZER",
                    repair: str = "supply --repo-ledger-root and --org-ledger-root") -> dict[str, Any]:
    return {
        "schema": "stegverse.resident-execution-request-consumption/v1",
        "state": "FAIL_CLOSED",
        "request_id": (request or {}).get("request_id"),
        "task_id": TASK_ID,
        "disposition": "FAIL_CLOSED",
        "failure_code": predicate,
        "failed_predicate": predicate,
        "detail": detail,
        "required_evidence_or_repair": repair,
        "retry_entrypoint": RETRY_ENTRYPOINT,
        "owning_existing_goal": (request or {}).get("task_id") or TASK_ID,
        "next_attempt": "on the next request event after the repair is recorded",
        "runtime_execution_attempted": False,
        "fence_issued": False,
        "consequence_committed": False,
        "authority_effect": "NONE_REFUSAL_ONLY",
    }


def consume_request(source: Path, runtime: Path, request_rel: Path, *, custody: Mapping[str, Any],
                    runner, safe_env: Mapping[str, str], hb_epoch: int | None = None) -> dict[str, Any]:
    request = load_json(runtime / request_rel)
    validate_request(request)
    request_hash = stable_hash(request)
    target = request.get("target_task_id")
    source_catalog_floor = validate_source_catalog_floor(source, request)
    control_inputs = materialize_org_control_inputs(source, runtime)
    if not (runtime / ALLOCATOR_REL).is_file():
        raise RuntimeError("canonical organization allocator not materialized")

    base = {
        "schema": "stegverse.resident-execution-request-consumption/v1",
        "request_id": request.get("request_id"),
        "request_ref": request_rel.as_posix(),
        "request_sha256": request_hash,
        "task_id": TASK_ID,
        "mode": MODE,
        "target_task_id": target,
        "runtime_execution_attempted": True,
        "source_catalog_floor": source_catalog_floor,
        "control_inputs": control_inputs,
        "request_granted_claim_authority": False,
        "allocator_remains_claim_authority": True,
        "heartbeat_grants_execution_authority": False,
        "github_token_required": False,
        "github_token_runtime_authority": "NONE",
        "network_source_fetch_performed": False,
        "credential_authority": "TV/TVC",
        "second_machine_required": False,
        "repeat_on_resident_dispatch": True,
    }

    def retained(transition_id: str, body: dict[str, Any]) -> dict[str, Any]:
        """The write-once record of this transition: the prior one if it exists."""
        rel = CONSUMPTION_DIR / f"{transition_id}.json"
        path = runtime / rel
        if path.is_file():
            prior = load_json(path)
        else:
            write_once(path, body)
            prior = body
        write_projection(runtime / RECEIPT_REL, prior, rel)
        return prior

    def non_allow(transition_class: str, claim_task: str, predicate: str, detail: str, repair: str | None,
                  *, organization: bool, head: str | None, lock_held: bool = False,
                  unpropagated: Mapping[str, Any] | None = None,
                  readback_refusal: Mapping[str, Any] | None = None) -> dict[str, Any]:
        identity = {"task_id": claim_task, "request_sha256": request_hash, "failed_predicate": predicate}
        if unpropagated is not None:
            # One record per repository receipt the organization did not consume.
            identity["unpropagated_repository_receipt_sha256"] = unpropagated["receipt_sha256"]
        transition_id = transition_class.replace("_", "-") + "-" + stable_hash(identity)[:16]
        evidence = {
            "disposition": DISPOSITION[transition_class],
            "task_id": claim_task,
            "request_id": request.get("request_id"),
            "request_sha256": request_hash,
            "target_task_id": target,
            "failure_code": predicate,
            "failed_predicate": predicate,
            "detail": detail,
            "organization_head_sha256": head,
            "fencing_token": None,
            "fence_issued": False,
            "required_evidence_or_repair": repair,
            "retry_entrypoint": EVENT_EPHEMERAL_ENTRYPOINT if custody.get("event_ephemeral") else RETRY_ENTRYPOINT,
            "owning_existing_goal": request.get("task_id") or TASK_ID,
            "next_attempt": "on the next request event after the repair is recorded",
            "consequence_committed": False,
        }
        if readback_refusal is not None:
            # The verifier's own disposition, predicate and retry entrypoint pass through.
            evidence["retry_entrypoint"] = readback_refusal.get("retry_entrypoint")
        if unpropagated is not None:
            evidence["unpropagated_repository_receipt_sha256"] = unpropagated["receipt_sha256"]
        receipts = record_transition(
            custody, transition_class, transition_id, "sha256:" + request_hash, evidence,
            organization=organization, identity=("task_id", "request_sha256", "failed_predicate"),
            lock_held=lock_held, hb_epoch=hb_epoch)
        organization_receipt = receipts["organization_receipt"]
        organization_sha = organization_receipt and organization_receipt["receipt_sha256"]
        own_refusal = readback_basis = None
        if organization_receipt is not None:
            try:
                readback_basis = organization_readback(custody, organization_sha,
                                      repository_receipt_sha256=receipts["repository_receipt"]["receipt_sha256"],
                                      transition_id=transition_id)
            except OrganizationReadbackRefused as exc:
                own_refusal = exc.refusal
        read_back = organization_receipt is not None and own_refusal is None
        record_rel = CONSUMPTION_DIR / f"{transition_id}.json"
        body = {
            **base,
            "state": "FAIL_CLOSED" if transition_class == FAIL_CLOSED else "ATTEMPT_RECORDED",
            "transition_class": transition_class,
            "transition_id": transition_id,
            "disposition": DISPOSITION[transition_class],
            "claim_task_id": claim_task,
            "failure_code": predicate,
            "failed_predicate": predicate,
            "detail": detail,
            "required_evidence_or_repair": repair,
            "retry_entrypoint": evidence["retry_entrypoint"],
            "owning_existing_goal": evidence["owning_existing_goal"],
            "next_attempt": evidence["next_attempt"],
            "fencing_token": None,
            "fence_issued": False,
            "selected_task_id": None,
            "claim_grant_occurred": False,
            "claim_grant_evidence": None,
            "repository_receipt_sha256": receipts["repository_receipt"]["receipt_sha256"],
            "organization_receipt_sha256": organization_sha,
            "organization_receipt_appended": organization_receipt is not None,
            # The disposition is retained where it was appended; a repository-only
            # record never counts as an organization disposition. Whether it read
            # back is reported separately, as the verifier decided.
            "repository_disposition_retained": True,
            "organization_disposition_retained": organization_receipt is not None,
            "organization_readback": (readback_state(readback_refusal) if readback_refusal is not None
                                      else "NOT_PERFORMED" if organization_receipt is None
                                      else readback_state(own_refusal)),
            "organization_readback_refusal": readback_refusal or own_refusal,
            "organization_readback_custody_basis": readback_basis,
            "unpropagated_repository_receipt_sha256": unpropagated and unpropagated["receipt_sha256"],
            "evidence_refs": {
                "consumption_record": record_rel.as_posix(),
                "repository_receipt_sha256": receipts["repository_receipt"]["receipt_sha256"],
                "unpropagated_repository_receipt_sha256": unpropagated and unpropagated["receipt_sha256"],
                "organization_receipt_sha256": organization_sha if read_back else None,
            },
            "authority_effect": "NONE_REFUSAL_ONLY",
        }
        return retained(transition_id, body)

    def allow(claim_task: str, grant_row: Mapping[str, Any], receipts: Mapping[str, Any] | None,
              *, replayed: bool) -> dict[str, Any]:
        """Project a recorded grant (committing it only if absent) and retain its record."""
        evidence = grant_row["boundary_evidence"]
        require_grant_request_binding(evidence, request_hash, claim_task, target)
        fence = evidence["fencing_token"]
        transition_id = grant_row["source_transition_id"]
        # Nothing is projected and claims-active never advances unless the grant reads back.
        readback_basis = organization_readback(
            custody, grant_row["receipt_sha256"],
            repository_receipt_sha256=(receipts["repository_receipt"]["receipt_sha256"] if receipts
                                       else retained_repository_receipt_sha256(custody, grant_row)),
            transition_id=transition_id)
        generation, claims, status = runtime_claim_projection(runtime, claim_task)
        # A source-catalog floor covers one requirement, not the full grant.
        # Bind both the current source catalog and the preserved runtime task to
        # the entire historical grant BEFORE projecting a prior fence. A scope
        # change requires an independent new owner disposition, not a replay.
        expected_scope = evidence.get("claim_scope_sha256")
        task = verify_exact_grant_scope(source, runtime, claim_task, expected_scope)
        if task_cosv(source, task) != evidence.get("cosv_task_vector"):
            raise ClaimFailClosed("PRIOR_GRANT_CANONICAL_VECTOR_MISMATCH",
                                  "current canonical task vector differs from the recorded grant",
                                  "reconcile the canonical task identity and original grant with the native owner")
        same_fence = [c for c in claims if (c.get("lease") or {}).get("fencing_token") == fence]
        projected = bool(same_fence)
        if claims:
            observed_scope = [{k: v for k, v in c.items() if k not in {"task_id", "lease"}} for c in same_fence]
            if (len(claims) != len(same_fence) or stable_hash(observed_scope) != expected_scope
                    or status not in {"active", "checkin_pending"}):
                raise ClaimFailClosed("PRIOR_GRANT_PROJECTION_SCOPE_MISMATCH",
                                      "retained claim projection does not match the complete recorded scope and fence",
                                      "reconcile all native claims against the original grant; do not widen or renew it")
        elif status != "queued":
            raise ClaimFailClosed("PRIOR_GRANT_PROJECTION_NOT_ELIGIBLE",
                                  "historical grant has neither a valid active projection nor an eligible queued task",
                                  "reconcile the live owner disposition before any re-projection")
        if not projected and status == "queued":
            if generation >= fence:
                raise ClaimFailClosed("PRIOR_GRANT_PROJECTION_UNRECONCILABLE",
                                      f"runtime generation {generation} already at or beyond granted fence {fence}",
                                      "rematerialize the runtime claim registry from the organization chain")
            commit = run_allocator(runner, runtime, safe_env, "--task", claim_task, "--fencing-token", str(fence))
            if commit.get("selected") != claim_task:
                raise ClaimFailClosed("PROJECTION_COMMIT_REFUSED",
                                      str(commit.get("refusal_predicate") or commit.get("state")),
                                      "retry; the organization grant receipt is retained and is replayed")
            projected = True
        grant_evidence = (retain_claim_grant_evidence(runtime, claim_task, fence, grant_row["receipt_sha256"],
                                                      evidence.get("claim_scope_sha256"))
                          if projected else None)
        body = {
            **base,
            "state": "ATTEMPT_RECORDED",
            "transition_class": GRANTED,
            "transition_id": transition_id,
            "disposition": "ALLOW",
            "claim_task_id": claim_task,
            "failed_predicate": None,
            "fencing_token": fence,
            "fence_issued": True,
            "organization_head_sha256": evidence.get("organization_head_sha256"),
            "claim_scope_sha256": evidence.get("claim_scope_sha256"),
            "cosv_task_vector": evidence.get("cosv_task_vector"),
            "selected_task_id": claim_task,
            "claim_grant_occurred": True,
            "claim_grant_evidence": grant_evidence,
            "replayed_prior_grant": replayed,
            "repository_receipt_sha256": receipts["repository_receipt"]["receipt_sha256"] if receipts else None,
            "organization_receipt_sha256": grant_row["receipt_sha256"],
            "organization_receipt_appended": True,
            "organization_receipt_precedes_projection": True,
            "repository_disposition_retained": receipts is not None,
            "organization_disposition_retained": True,
            "organization_readback": "VERIFIED",
            "organization_readback_custody_basis": readback_basis,
            "custody_authentication": CUSTODY_AUTHENTICATION,
            "authority_effect": "CANONICAL_ALLOCATOR_ONLY_IF_SELECTED",
        }
        return retained(transition_id, body)

    def prior_grant(grants: list[dict[str, Any]], claim_task: str | None) -> dict[str, Any] | None:
        rows = [row for row in grants if (row.get("boundary_evidence") or {}).get("task_id") == claim_task]
        return rows[-1] if rows else None

    org_root = custody["organization_root"]
    head: str | None = None
    chain_verified = False
    claim_task = target or "NONE"
    try:
        try:
            if org_root is not None and not org_root.is_dir():
                raise ClaimFailClosed(FENCE_HISTORY_UNVERIFIED, "organization ledger root absent",
                                      "supply an organization ledger root whose HEAD and chain verify")
            with organization_lock(custody):
                chain = verify_organization_chain(custody)
                head = chain["head_sha256"]
                chain_verified = True
                grants = chain_grants(chain)
                # Every check completes before any fence is computed.
                verify_grant_sources(custody, grants)
                floor = provenance_floor(source)
                verify_fence_history(runtime, grants, floor, source, custody)
                prior = prior_grant(grants, target) if target else None
                if prior is not None:
                    return allow(target, prior, None, replayed=True)
                # Only a run that may mint rematerializes; a replay reprojects the retained grant.
                claims_rel = runtime / "control/claims-active.json"
                runtime_claims_before = claims_rel.read_bytes()
                verified_chain_max = max([row["boundary_evidence"]["fencing_token"] for row in grants], default=0)
                rematerialized = rematerialize_runtime_claim_generation(
                    runtime, max(verified_chain_max, floor["fence"]), chain_max=verified_chain_max,
                    floor=floor, head=head,
                    initialized_from_source="control/claims-active.json" in control_inputs.get("initialized_control_files", []),
                    event_ephemeral=bool(custody.get("event_ephemeral")))
                plan = run_allocator(runner, runtime, safe_env, "--plan", *(("--task", target) if target else ()))
                selected = plan.get("selected")
                if not isinstance(selected, str) or not selected:
                    predicate = plan.get("refusal_predicate") or "NO_ELIGIBLE_TASK"
                    return non_allow(REFUSED, claim_task, predicate,
                                     "allocator evaluated " + ("target " + target if target else "the ranked queue"),
                                     ALLOCATOR_REFUSAL_REPAIR.get(predicate, ALLOCATOR_REFUSAL_REPAIR["NO_ELIGIBLE_TASK"]),
                                     organization=True, head=head, lock_held=True)
                claim_task = selected
                prior = prior_grant(grants, selected)
                if prior is not None:
                    if rematerialized is not None:
                        claims_rel.write_bytes(runtime_claims_before)
                    return allow(selected, prior, None, replayed=True)
                chain_max = max([row["boundary_evidence"]["fencing_token"] for row in grants], default=0)
                runtime_generation = plan.get("claim_registry_generation")
                if not isinstance(runtime_generation, int) or isinstance(runtime_generation, bool):
                    raise ClaimFailClosed("RUNTIME_CLAIM_REGISTRY_INVALID", "generation invalid",
                                          "repair the runtime claim registry")
                issued = max(chain_max, floor["fence"])
                if runtime_generation < issued:
                    # Never lowered and never reissued: a registry behind the fences
                    # already issued is a stale projection, not a new origin.
                    raise ClaimFailClosed(
                        "FENCE_GENERATION_BEHIND_ISSUED_FENCES",
                        f"runtime generation {runtime_generation} < issued fence {issued}",
                        "rematerialize the runtime claim registry at or beyond the issued fences")
                if runtime_generation > issued:
                    raise ClaimFailClosed(
                        FENCE_HISTORY_UNVERIFIED,
                        f"runtime generation {runtime_generation} carries fences beyond the verified history {issued}",
                        "record or retire the runtime fences the organization chain does not hold")
                if hb_epoch is None:
                    if rematerialized is not None:
                        claims_rel.write_bytes(runtime_claims_before)
                    # A grant's receipts carry the carrier's heartbeat epoch; one is
                    # never synthesized from the host clock (kernel.hb_reference).
                    raise ClaimFailClosed(
                        GRANT_EPOCH_NOT_CARRIER_SUPPLIED,
                        "no carrier heartbeat epoch was supplied for this grant",
                        "supply the carrier heartbeat epoch with --hb-epoch; no epoch is derived from a clock")
                fence = issued + 1
                task = load_json(runtime / "tasks" / f"{selected}.json")
                requested = plan.get("requested_claims") or task["requirements"]["mandatory"]
                # Do not append a new grant from stale preserved runtime scope
                # even when the source-catalog minimum floor still matches.
                source_task = verify_exact_grant_scope(source, runtime, selected, stable_hash(requested))
                evidence = {
                    "disposition": "ALLOW",
                    "task_id": selected,
                    "cosv_task_vector": task_cosv(source, source_task),
                    "claim_scope_sha256": stable_hash(requested),
                    "claimed_repositories": sorted({(r.get("repository") or {}).get("full_name") for r in requested}),
                    "fencing_token": fence,
                    "organization_head_sha256": head,
                    "chain_max_fence": chain_max,
                    "provenance_floor": floor,
                    "provenance_floor_sha256": floor["provenance_record_sha256"],
                    "runtime_claims_generation_observed": runtime_generation,
                    "runtime_claims_generation_rematerialized": rematerialized,
                    "request_id": request.get("request_id"),
                    "request_sha256": request_hash,
                    "target_task_id": target,
                    "failed_predicate": None,
                    "custody_authentication": chain["custody_authentication"],
                    "consequence_committed": True,
                }
                transition_id = f"ORGANIZATION-WORKER-CLAIM-GRANTED-{selected}-G{fence}"
                predecessor = "sha256:" + stable_hash({"organization_head_sha256": head, "task_id": selected})
                receipts = record_transition(
                    custody, GRANTED, transition_id, predecessor, evidence, organization=True,
                    identity=("task_id", "fencing_token", "claim_scope_sha256", "organization_head_sha256"),
                    lock_held=True, hb_epoch=hb_epoch)
                return allow(selected, receipts["organization_receipt"], receipts, replayed=False)
        except OrganizationReadbackRefused as exc:
            transition_class = REFUSED if exc.refusal["disposition"] == "DENY" else FAIL_CLOSED
            return non_allow(transition_class, claim_task, exc.predicate, exc.detail, exc.repair,
                             organization=chain_verified, head=head, readback_refusal=exc.refusal)
        except ClaimFailClosed as exc:
            # Recorded at the organization only on a chain that verified; an
            # unverified chain is never extended.
            return non_allow(FAIL_CLOSED, claim_task, exc.predicate, exc.detail, exc.repair,
                             organization=chain_verified, head=head)
    except OrganizationAppendFailed as exc:
        # The repository receipt is retained; the organization disposition is
        # not, and is never reported as if it were. A retry reuses that exact
        # repository receipt and completes the organization append once.
        return non_allow(FAIL_CLOSED, claim_task, ORGANIZATION_APPEND_FAILED, exc.detail,
                         "retry; the repository receipt is retained and the organization append is replayed",
                         organization=False, head=head, unpropagated=exc.repository_receipt)


def consume(
    source_root: Path,
    runtime_root: Path,
    *,
    repo_ledger_root: Path | str | None = None,
    org_ledger_root: Path | None = None,
    runner=subprocess.run,
    env: Mapping[str, str] | None = None,
    hb_epoch: int | None = None,
) -> dict[str, Any]:
    """Consume the allocator requests present, at the supplied ledger roots and epoch.

    Without a supplied `hb_epoch` nothing is materialized, allocated or
    appended: the result is the six-field NO_EPOCH_CALLER_FAILS_CLOSED, and no
    clock is read to stand in for it.
    """
    source = source_root.expanduser().resolve()
    runtime = runtime_root.expanduser().resolve()
    present = request_paths(source, runtime)
    if not present:
        return {
            "schema": "stegverse.resident-execution-request-consumption/v1",
            "state": "NO_REQUEST",
            "task_id": TASK_ID,
            "runtime_execution_attempted": False,
            "authority_effect": "NONE",
        }
    if repo_ledger_root is None:
        # Supplied, never derived: nothing is materialized or allocated without it.
        return _ledger_refusal(load_json(runtime / present[0]), "ledger roots not supplied")
    if hb_epoch is None:
        kernel = _load_module("org_claim_kernel", source / "org-kernel/kernel.py")
        # The hosted event-ephemeral run is retried through its writer workflow, as its other refusals are.
        retry = (EVENT_EPHEMERAL_ENTRYPOINT if event_ephemeral_materialization(source, repo_ledger_root, org_ledger_root)
                 else RETRY_ENTRYPOINT + " (hb_epoch=, or --hb-epoch)")
        refusal = kernel.no_epoch_caller_refusal("scripts/consume_org_claim_allocator_request.py::consume",
                                                 retry_entrypoint=retry)
        return {**_ledger_refusal(load_json(runtime / present[0]), refusal["detail"],
                                  predicate=refusal["failed_predicate"],
                                  repair=refusal["required_evidence_or_repair"]),
                **{key: refusal[key] for key in kernel.SIX_FIELDS}}
    # A hosted environment may run only the event-ephemeral materialization:
    # the declared non-posix store, no explicit root, the repository chain on
    # the same declared ref. Every other hosted execution is refused here.
    event_ephemeral = event_ephemeral_materialization(source, repo_ledger_root, org_ledger_root)
    safe_env = clean_env(env, event_ephemeral=event_ephemeral)
    try:
        # The Organization ledger is the supplied root only under a declared
        # {store: posix}; otherwise the declared store, and an explicit root is
        # FAIL_CLOSED before anything is read or appended (OL-3).
        custody = ledger_custody(source, repo_ledger_root, org_ledger_root, hb_epoch=hb_epoch,
                                 event_ephemeral=event_ephemeral)
    except OrganizationLedgerNotAdmitted as exc:
        return _ledger_refusal(load_json(runtime / present[0]), exc.detail, predicate=exc.predicate, repair=exc.repair)
    except ClaimFailClosed as exc:
        return _ledger_refusal(load_json(runtime / present[0]), exc.predicate + ": " + exc.detail)
    if hb_epoch is not None:
        try:
            # The kernel validates a carrier epoch; an invalid one is refused before anything is read or appended.
            custody["organization_ledger"].kernel.hb_reference(epoch=hb_epoch)
        except ValueError as exc:
            return _ledger_refusal(load_json(runtime / present[0]), f"carrier heartbeat epoch invalid: {exc}",
                                   predicate=GRANT_EPOCH_INVALID,
                                   repair="supply the carrier heartbeat epoch as an integer at or after the HB32 anchor")
    attempts = [consume_request(source, runtime, rel, custody=custody, runner=runner, safe_env=safe_env,
                                hb_epoch=hb_epoch)
                for rel in present]
    if len(attempts) == 1:
        verify_site_attempt(source, runtime, attempts[0])
        return attempts[0]
    state = "FAIL_CLOSED" if any(a["state"] == "FAIL_CLOSED" for a in attempts) else "ATTEMPT_RECORDED"
    return {
        "schema": "stegverse.resident-execution-request-consumption/v1",
        "state": state,
        "task_id": TASK_ID,
        "attempts": attempts,
        "runtime_execution_attempted": True,
        "request_granted_claim_authority": False,
        "allocator_remains_claim_authority": True,
        "authority_effect": "CANONICAL_ALLOCATOR_ONLY_IF_SELECTED",
    }


def readback(source_root: Path, repo_ledger_root: str, result: Mapping[str, Any]) -> dict[str, Any]:
    """Read every Organization receipt a consumption appended back from the supplied ledger.

    Run against a fresh fetch of the published ref, through the existing
    verifier (organization_readback), bound to each attempt's repository
    receipt and transition id. An attempt that reports an appended receipt
    which does not read back is FAIL_CLOSED; an attempt that appended none
    is reported as such and is not counted as an Organization disposition.
    """
    source = source_root.expanduser().resolve()
    custody = ledger_custody(source, repo_ledger_root, None,
                             event_ephemeral=event_ephemeral_materialization(source, repo_ledger_root, None))
    attempts = result.get("attempts") if isinstance(result.get("attempts"), list) else [result]
    rows = []
    for attempt in attempts:
        digest = attempt.get("organization_receipt_sha256")
        row = {"request_ref": attempt.get("request_ref"), "transition_class": attempt.get("transition_class"),
               "transition_id": attempt.get("transition_id"), "disposition": attempt.get("disposition"),
               "fencing_token": attempt.get("fencing_token"), "organization_receipt_sha256": digest}
        if not attempt.get("organization_receipt_appended"):
            row["organization_readback"] = "NOT_APPENDED"
        elif not isinstance(digest, str):
            row["organization_readback"] = "REFUSED:ORGANIZATION_RECEIPT_DIGEST_MISSING"
        else:
            repository = attempt.get("repository_receipt_sha256")
            if repository is None:
                grant = custody["organization_store"].get(
                    custody["organization_ledger"].ledger_store.receipt_key(digest)) or {}
                repository = retained_repository_receipt_sha256(custody, grant)
            try:
                if attempt.get("transition_class") == GRANTED:
                    retained_grant = custody["organization_store"].get(
                        custody["organization_ledger"].ledger_store.receipt_key(digest)) or {}
                    require_grant_request_binding(
                        retained_grant.get("boundary_evidence") or {},
                        attempt.get("request_sha256"), attempt.get("claim_task_id"),
                        attempt.get("target_task_id"))
                row["organization_readback_custody_basis"] = organization_readback(
                    custody, digest, repository_receipt_sha256=repository,
                    transition_id=attempt.get("transition_id"))
                row["organization_readback"] = "VERIFIED"
            except ClaimFailClosed as exc:
                row["organization_readback"] = "REFUSED:" + exc.predicate
                row["organization_readback_refusal"] = {
                    "failed_predicate": exc.predicate, "detail": exc.detail,
                    "required_evidence_or_repair": exc.repair,
                    "authority_effect": "NONE_REFUSAL_ONLY"}
            except OrganizationReadbackRefused as exc:
                row["organization_readback"] = readback_state(exc.refusal)
                row["organization_readback_refusal"] = exc.refusal
        rows.append(row)
    verified = all(r["organization_readback"] in ("VERIFIED", "NOT_APPENDED") for r in rows)
    return {
        "schema": "stegverse.organization-claim-allocator-readback/v1",
        "disposition": "VERIFIED" if verified else "FAIL_CLOSED",
        "attempts": rows,
        "retry_entrypoint": None if verified else EVENT_EPHEMERAL_ENTRYPOINT,
        "readback_grants_claim_authority": False,
        "authority_effect": "NONE_READBACK_ONLY",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Invoke the canonical organization claim allocator from resident dispatch.")
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--runtime-root", type=Path, required=True)
    # A POSIX root, or git+<checkout>#<ref>:<namespace>; kept as given so a locator is not path-normalized.
    parser.add_argument("--repo-ledger-root", type=str, default=None)
    parser.add_argument("--org-ledger-root", type=Path, default=None)
    parser.add_argument("--hb-epoch", type=str, default=None,
                        help="carrier-supplied heartbeat epoch, ASCII digits >= 32; required to append, never coerced")
    parser.add_argument("--readback-result", type=Path, default=None,
                        help="read back the Organization receipts a prior consumption result reports")
    args = parser.parse_args()
    if args.readback_result is not None:
        try:
            verdict = readback(args.source_root, args.repo_ledger_root, load_json(args.readback_result))
        except ClaimFailClosed as exc:
            verdict = {"schema": "stegverse.organization-claim-allocator-readback/v1", "disposition": "FAIL_CLOSED",
                       "failed_predicate": exc.predicate, "detail": exc.detail,
                       "required_evidence_or_repair": exc.repair, "retry_entrypoint": EVENT_EPHEMERAL_ENTRYPOINT,
                       "authority_effect": "NONE_READBACK_ONLY"}
        print(json.dumps(verdict, sort_keys=True))
        return 0 if verdict["disposition"] == "VERIFIED" else 1
    hb_epoch = None
    if args.hb_epoch is not None:
        # The kernel's shared supplied-epoch rule sees the raw text: '+33', ' 33', '3_3' are refused.
        spec = importlib.util.spec_from_file_location("consumer_org_kernel_epoch",
                                                      args.source_root / "org-kernel/kernel.py")
        kernel = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(kernel)
        failure = kernel.supplied_epoch_failure(args.hb_epoch)
        if failure is not None:
            print(json.dumps({"schema": "stegverse.resident-execution-request-consumption/v1",
                              "state": "FAIL_CLOSED", "task_id": TASK_ID, "disposition": "FAIL_CLOSED",
                              "failure_code": GRANT_EPOCH_INVALID, "failed_predicate": GRANT_EPOCH_INVALID,
                              "detail": failure[1],
                              "required_evidence_or_repair": "pass --hb-epoch as the carrier supplied it: ASCII digits >= 32",
                              "retry_entrypoint": RETRY_ENTRYPOINT, "owning_existing_goal": TASK_ID,
                              "next_attempt": "run again with the supplied epoch; nothing was read or appended",
                              "runtime_execution_attempted": False, "fence_issued": False,
                              "consequence_committed": False, "authority_effect": "NONE_REFUSAL_ONLY"}, sort_keys=True))
            return 1
        hb_epoch = int(args.hb_epoch)
    try:
        receipt = consume(args.source_root, args.runtime_root,
                          repo_ledger_root=args.repo_ledger_root, org_ledger_root=args.org_ledger_root,
                          hb_epoch=hb_epoch)
    except Exception as exc:
        receipt = {
            "schema": "stegverse.resident-execution-request-consumption/v1",
            "state": "BLOCKED",
            "task_id": TASK_ID,
            "runtime_execution_attempted": False,
            "reason": str(exc),
            "authority_effect": "NONE",
        }
        print(json.dumps(receipt, sort_keys=True))
        return 2
    print(json.dumps(receipt, sort_keys=True))
    return 0 if receipt["state"] in {"NO_REQUEST", "ATTEMPT_RECORDED"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
