"""No issuer, ledger or worker used. All catalog changes are in temporary fixtures."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import consume_org_claim_allocator_request as c


class Selection(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src = Path(tmp.name)
        self.git("init", "-q")
        self.write(c.REQUEST_REL, c.load_json(ROOT / c.REQUEST_REL))
        self.base = self.commit()

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.name=fixture", "-c",
            "user.email=fixture@example.invalid", *args], cwd=self.src).decode().strip()

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-qm", "fixture")
        return self.git("rev-parse","HEAD")

    def write(self, rel, obj):
        p = self.src / rel
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(json.dumps(obj))

    def stage(self, idx=0, status="queued"):
        self.rel = list(c.SITE_ROUTES)[idx]
        target, goal, reqid = c.SITE_ROUTES[self.rel]
        req = c.load_json(ROOT / c.REQUEST_REL)
        req.update(target_task_id=target, request_id=reqid)
        surface = c.SITE_DEPENDENCY_SURFACES[target]
        scope = {"dependency_surfaces":[surface]}
        req["source_catalog_floor"].update(task_id=target, requested_at="fixture",
            required_dependency_surface=surface, scope_sha256=c.stable_hash(scope))
        self.write(Path("tasks")/(target+".json"), dict(task_id=target, status=status,
            canonical_task_record="data/canonical-task-records/"+goal+".json", requested_at="fixture",
            requirements={"mandatory":[dict(repository={"full_name":"StegVerse-Labs/Site"},scope=scope)]}))
        self.write(self.rel,req)
        self.req=req
        if target in {"TASK-2026-0017", "TASK-2026-0019"}:
            # Source-projection fixture only; no native attestation, issuance
            # or receipt is constructed. Actual intake bytes are never changed.
            identity = (dict(c.SITE_SOCIAL_INGRESS) if target == "TASK-2026-0017" else
                        {"materialization_id":"INTR-MAT-fixture-parent",
                         "request_hash":"sha256:"+"a"*64,"payload_hash":"sha256:"+"b"*64})
            row={"task_id":goal,"coordination_state":"INGRESS_ADMITTED",
                 "runtime_refs":{**identity,"ingress_state":"INGRESS_ADMITTED",
                                 "ingress_receipt_ref":"fixture:ingress-projection",
                                 "consumption_receipt_ref":"fixture:consumption-projection"}}
            self.write(Path("data/canonical-task-records")/(goal+".json"),row)
            registry_path=Path("data/canonical-task-registry.json")
            registry=c.load_json(self.src/registry_path) if (self.src/registry_path).exists() else {"tasks":[]}
            registry["tasks"]=[r for r in registry["tasks"] if r.get("task_id")!=goal]+[row]
            self.write(registry_path,registry)

    def select(self):
        return c.workflow_request_paths(self.src,"push",{"before":self.base})

    def test_targets(self):
        for idx in range(len(c.SITE_ROUTES)):
            self.stage(idx)
            self.commit()
            self.assertEqual(self.select(),(self.rel,))
            self.assertEqual(c.workflow_request_paths(self.src,"pull_request",
                {"pull_request":{"base":{"sha":self.base}}}),(self.rel,))
            self.base=self.git("rev-parse","HEAD")

    def test_consistent_but_wrong_site_surface(self):
        for idx in range(len(c.SITE_ROUTES)):
            with self.subTest(index=idx):
                self.stage(idx)
                task_path = Path("tasks") / (self.req["target_task_id"] + ".json")
                task = c.load_json(self.src / task_path)
                other = next(value for value in c.SITE_DEPENDENCY_SURFACES.values() if value != c.SITE_DEPENDENCY_SURFACES[self.req["target_task_id"]])
                scope = task["requirements"]["mandatory"][0]["scope"]
                scope["dependency_surfaces"] = [other]
                self.req["source_catalog_floor"].update(
                    required_dependency_surface=other, scope_sha256=c.stable_hash(scope))
                self.write(task_path, task)
                self.write(self.rel, self.req)
                self.commit()
                try:
                    with self.assertRaisesRegex(RuntimeError, "SITE_REQUEST_BINDING_MISMATCH"):
                        self.select()
                finally:
                    self.base = self.git("rev-parse", "HEAD")

    def test_legacy(self):
        self.assertEqual(self.select(),(c.REQUEST_REL,))

    def test_ambiguous(self):
        self.stage()
        self.stage(1)
        self.commit()
        with self.assertRaises(RuntimeError): self.select()

    def test_proposed(self):
        self.stage(status="proposed")
        self.commit()
        with self.assertRaisesRegex(RuntimeError,"TARGET_TASK_NOT_QUEUED"): self.select()

    def test_mismatch(self):
        self.stage()
        for key in ("request_id","target_task_id","source_catalog_floor"):
            self.write(self.rel,{**self.req,key:{} if key=="source_catalog_floor" else "TASK-wrong"})
            self.commit()
            with self.assertRaises(RuntimeError): self.select()

    def test_mixed_runtime(self):
        self.stage()
        with self.assertRaisesRegex(RuntimeError,"MIXED"): c.request_paths(self.src,self.src)

    def test_gallery_exact_catalog_and_proposed_refusal(self):
        # This is the real source-only proposed catalog record and a non-dispatchable
        # documentation specimen. The native routing function is called in a temp repo.
        task = c.load_json(ROOT / "tasks/TASK-2026-0020.json")
        req = c.load_json(ROOT / "docs/evidence/kv-gallery-allocator/gallery.request.json.txt")
        rel = c.REQUEST_REL.with_name("org-claim-allocator-site-gallery-001.json")
        self.assertEqual(task["status"], "proposed")
        self.assertEqual(task["canonical_task_record"],
            "data/canonical-task-records/KV-AVATAR-ARTKV-CREATOR-ECONOMY-001.json")
        self.assertEqual(len(task["requirements"]["mandatory"][0]["scope"]["paths"]), 6)
        self.assertFalse((ROOT / rel).exists())
        self.write(Path("tasks") / "TASK-2026-0020.json", task)
        self.write(rel, req)
        self.commit()
        with self.assertRaisesRegex(RuntimeError, "TARGET_TASK_NOT_QUEUED"):
            self.select()
        # The hypothetical queued copy is never written to the source catalog.
        task["status"] = "queued"
        self.write(Path("tasks") / "TASK-2026-0020.json", task)
        self.commit()
        self.assertEqual(self.select(), (rel,))
        task["canonical_task_record"] = "data/canonical-task-records/OTHER-001.json"
        self.write(Path("tasks") / "TASK-2026-0020.json", task)
        self.commit()
        with self.assertRaisesRegex(RuntimeError, "SITE_CATALOG_GOAL_MISMATCH"):
            self.select()

    def test_parent_proposed_catalog_refuses_and_is_not_child(self):
        # Review-only candidate: use the real two-path parent proposal, but an
        # isolated allocator-selector fixture; no original ingress is reused.
        task = c.load_json(ROOT / "tasks/TASK-2026-0019.json")
        rel = c.REQUEST_REL.with_name("org-claim-allocator-site-recheck-001.json")
        target, goal, request_id = c.SITE_ROUTES[rel]
        self.assertEqual(target, "TASK-2026-0019")
        self.assertEqual(goal, "SITE-RECHECK-CLAIM-COSV-REMEDIATION-001")
        self.assertEqual(task["status"], "proposed")
        self.assertEqual(task["canonical_task_record"], "data/canonical-task-records/" + goal + ".json")
        scope = task["requirements"]["mandatory"][0]["scope"]
        self.assertEqual(set(scope["paths"]), {
            "data/session-work-claims.d/SITE-DOMAIN-NODE-CONNECTION-20261119.json",
            "docs/COSV_SITE_ADOPTION_MIRROR_HANDOFF.md",
        })
        self.assertFalse((ROOT / rel).exists())
        req = c.load_json(ROOT / c.REQUEST_REL)
        req.update(target_task_id=target, request_id=request_id)
        req["source_catalog_floor"].update(
            task_id=target, requested_at=task["requested_at"],
            required_dependency_surface=c.SITE_DEPENDENCY_SURFACES[target],
            scope_sha256=c.stable_hash(scope))
        self.write(Path("tasks") / (target + ".json"), task)
        self.write(rel, req)
        self.commit()
        with self.assertRaisesRegex(RuntimeError, "TARGET_TASK_NOT_QUEUED"):
            self.select()
        # The child's route identity cannot be substituted for this parent.
        child_req_id = c.SITE_ROUTES[c.REQUEST_REL.with_name("org-claim-allocator-site-social-001.json")][2]
        self.write(rel, {**req, "request_id": child_req_id})
        self.commit()
        with self.assertRaisesRegex(RuntimeError, "SITE_REQUEST_BINDING_MISMATCH"):
            self.select()

    def dispatch_payload(self, mode="site"):
        return {"ref":"main", "inputs":{
            "selection_mode":mode, "site_request_path":self.rel.as_posix(),
            "site_request_sha256":c.stable_hash(self.req),
            "site_expected_head":self.git("rev-parse","HEAD")}}

    def test_queued_only_is_not_admission(self):
        self.stage()
        goal=c.SITE_ROUTES[self.rel][1]
        (self.src/"data/canonical-task-records"/(goal+".json")).unlink()
        self.commit()
        with self.assertRaisesRegex(RuntimeError,"SITE_CANONICAL_ADMISSION_PROJECTION_ABSENT"):
            self.select()

    def test_parent_must_not_reuse_child_ingress(self):
        parent_index=next(i for i, rel in enumerate(c.SITE_ROUTES)
                          if c.SITE_ROUTES[rel][0]=="TASK-2026-0019")
        self.stage(parent_index)
        goal=c.SITE_ROUTES[self.rel][1]
        rel=Path("data/canonical-task-records")/(goal+".json")
        registry_path=Path("data/canonical-task-registry.json")
        original=c.load_json(self.src/rel)
        reg=c.load_json(self.src/registry_path)
        row={**original,"runtime_refs":{**original["runtime_refs"],**c.SITE_SOCIAL_INGRESS}}
        self.write(rel,row)
        self.write(registry_path,{"tasks":[row if r["task_id"]==goal else r for r in reg["tasks"]]})
        self.commit()
        with self.assertRaisesRegex(RuntimeError,"SITE_PARENT_CHILD_INGRESS_REUSE"):
            self.select()

    def test_social_original_ingress_and_aggregate_shard_binding(self):
        self.stage()
        goal=c.SITE_ROUTES[self.rel][1]
        rel=Path("data/canonical-task-records")/(goal+".json")
        regpath=Path("data/canonical-task-registry.json")
        original=c.load_json(self.src/rel)
        reg=c.load_json(self.src/regpath)
        row={**original,"runtime_refs":{**original["runtime_refs"],
                                      "materialization_id":"INTR-MAT-fixture-other"}}
        self.write(rel,row)
        self.commit()
        with self.assertRaisesRegex(RuntimeError,"SITE_CANONICAL_ADMISSION_PROJECTION_MISMATCH"):
            self.select()
        self.write(regpath,{"tasks":[row if r["task_id"]==goal else r for r in reg["tasks"]]})
        self.commit()
        with self.assertRaisesRegex(RuntimeError,"SITE_SOCIAL_ORIGINAL_INGRESS_MISMATCH"):
            self.select()

    def test_manual_site_dispatch_pins_exact_single_committed_request(self):
        self.stage()
        self.commit()
        payload=self.dispatch_payload()
        self.assertEqual(c.workflow_request_paths(self.src,"workflow_dispatch",payload),(self.rel,))
        # Existing legacy dispatch remains intentional, never a Site retry.
        self.assertEqual(c.workflow_request_paths(self.src,"workflow_dispatch",{}),(c.REQUEST_REL,))
        for key, value, failure in (
            ("selection_mode","legacy","SITE_DISPATCH_REQUIRES_EXPLICIT_MODE"),
            ("selection_mode","other","INVALID_ALLOCATOR_DISPATCH_MODE"),
            ("site_request_path","../../not-a-request","SITE_REQUEST_AMBIGUOUS_OR_UNKNOWN"),
            ("site_request_sha256","0"*64,"SITE_DISPATCH_REQUEST_HASH_MISMATCH"),
            ("site_request_sha256","","SITE_DISPATCH_PIN_REQUIRED"),
            ("site_expected_head","0"*40,"SITE_DISPATCH_HEAD_MISMATCH"),
            ("site_expected_head","","SITE_DISPATCH_PIN_REQUIRED"),
        ):
            with self.subTest(key=key, value=value):
                bad={**payload,"inputs":{**payload["inputs"],key:value}}
                with self.assertRaisesRegex(RuntimeError,failure):
                    c.workflow_request_paths(self.src,"workflow_dispatch",bad)
        with self.assertRaisesRegex(RuntimeError,"SITE_DISPATCH_MAIN_REQUIRED"):
            c.workflow_request_paths(self.src,"workflow_dispatch",{**payload,"ref":"draft"})
        # Editing a request in the worktree does not change the pinned commit.
        self.write(self.rel,{**self.req,"review_only_mutation":"not committed"})
        with self.assertRaisesRegex(RuntimeError,"SITE_DISPATCH_REQUEST_HASH_MISMATCH"):
            c.workflow_request_paths(self.src,"workflow_dispatch",payload)

    def test_manual_site_dispatch_refuses_uncommitted_and_proposed(self):
        self.stage()
        with self.assertRaisesRegex(RuntimeError,"SITE_DISPATCH_REQUEST_NOT_COMMITTED"):
            c.workflow_request_paths(self.src,"workflow_dispatch",self.dispatch_payload())
        self.stage(status="proposed")
        self.commit()
        with self.assertRaisesRegex(RuntimeError,"TARGET_TASK_NOT_QUEUED"):
            c.workflow_request_paths(self.src,"workflow_dispatch",self.dispatch_payload())

    def test_receipt_binding(self):
        self.stage()
        runtime=self.src/"runtime"
        self.write(Path("runtime")/self.rel,self.req)
        target=self.req["target_task_id"]
        fixture=dict(request_ref=self.rel.as_posix(),request_id=self.req["request_id"],
            request_sha256=c.stable_hash(self.req),target_task_id=target,transition_class=c.REFUSED,
            disposition="DENY",claim_grant_occurred=False,fencing_token=None)
        c.verify_site_attempt(self.src,runtime,fixture)
        grant = dict(fixture, selected_task_id=target, claim_task_id=target,
                     transition_class=c.GRANTED, disposition="ALLOW", fencing_token=3,
                     fence_issued=True, claim_grant_occurred=True,
                     organization_receipt_sha256="a"*64, organization_disposition_retained=True)
        c.verify_site_attempt(self.src, runtime, grant)
        for bad in (dict(grant, selected_task_id="other"), dict(grant, fencing_token=True),
                dict(grant, organization_receipt_sha256=None), {"state":"NO_REQUEST"},{"attempts":[fixture]},dict(fixture,selected_task_id="other",
                transition_class=c.GRANTED,disposition="ALLOW"),dict(fixture,request_sha256="stale"),
                dict(fixture,target_task_id="unrelated"),dict(fixture,fencing_token=12)):
            with self.assertRaises(RuntimeError): c.verify_site_attempt(self.src,runtime,bad)

if __name__ == "__main__":
    unittest.main()
