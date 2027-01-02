"""No issuer, ledger or worker used. All catalog changes are in temporary fixtures."""
import hashlib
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
        if status == "queued":
            if target == c.GALLERY_TASK:
                self.project_gallery_fixture()
            elif target in c.SITE_ADMISSION_TASKS:
                self.project_site_fixture(target, goal)

    def project_site_fixture(self, target, goal):
        identity = dict(c.SITE_SOCIAL_INGRESS)
        if target == "TASK-2026-0018":
            identity = dict(c.SITE_ENFORCEMENT_INGRESS)
        elif target == "TASK-2026-0019":
            identity = {
                "materialization_id": "INTR-MAT-" + "a" * 24,
                "request_hash": "sha256:" + "b" * 64,
                "payload_hash": "sha256:" + "c" * 64,
            }
        return self.project_ingress_fixture(goal, identity)

    def project_gallery_fixture(self):
        return self.project_ingress_fixture(c.GALLERY_GOAL, {})

    def project_ingress_fixture(self, goal, identity):
        # A deliberately synthetic *source projection*, not an ingress receipt.
        # It verifies source consistency only; never invokes either authority.
        rel = Path("data/canonical-task-records") / (goal + ".json")
        record = c.load_json(ROOT / rel)
        refs = {
            "materialization_id": "INTR-MAT-" + "a" * 24,
            "request_hash": "sha256:" + "b" * 64,
            "payload_hash": "sha256:" + "c" * 64,
            "ingress_receipt_ref": "fixture:ingress",
            "consumption_receipt_ref": "fixture:consumption",
            "ingress_state": "INGRESS_ADMITTED",
            **identity,
        }
        record.update(coordination_state="INGRESS_ADMITTED", runtime_refs=refs)
        record["existing_evidence_refs"] += [refs["ingress_receipt_ref"], refs["consumption_receipt_ref"]]
        self.write(rel, record)
        self.write(Path("data/canonical-task-registry.json"), {"tasks":[record]})
        return rel, record

    def dispatch(self, **overrides):
        inputs = {
            "request_path": self.rel.as_posix(),
            "request_sha256": hashlib.sha256((self.src / self.rel).read_bytes()).hexdigest(),
            "target_task_id": self.req["target_task_id"],
        }
        inputs.update(overrides)
        return c.workflow_request_paths(self.src, "workflow_dispatch", {
            "ref": "refs/heads/main", "inputs": inputs,
        })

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
        # A source-only queued edit is insufficient, even in a fixture.
        with self.assertRaisesRegex(RuntimeError, "GALLERY_CANONICAL_INGRESS_NOT_PROJECTED"):
            self.select()
        record_rel, record = self.project_gallery_fixture()
        self.commit()
        self.assertEqual(self.select(), (rel,))
        # Mismatched aggregate/shard and invalid materialization references refuse.
        record["runtime_refs"]["materialization_id"] = "unbound"
        self.write(record_rel, record)
        self.commit()
        with self.assertRaisesRegex(RuntimeError, "GALLERY_CANONICAL_PROJECTION_MISMATCH"):
            self.select()
        self.write(Path("data/canonical-task-registry.json"), {"tasks":[record]})
        self.commit()
        with self.assertRaisesRegex(RuntimeError, "GALLERY_CANONICAL_INGRESS_REFERENCE_INVALID"):
            self.select()
        self.project_gallery_fixture()
        task["canonical_task_record"] = "data/canonical-task-records/OTHER-001.json"
        self.write(Path("tasks") / "TASK-2026-0020.json", task)
        self.commit()
        with self.assertRaisesRegex(RuntimeError, "SITE_CATALOG_GOAL_MISMATCH"):
            self.select()

    def test_site_queued_catalog_requires_matching_unclaimed_admission(self):
        for index, (_, (target, goal, _)) in enumerate(c.SITE_ROUTES.items()):
            if target not in c.SITE_ADMISSION_TASKS:
                continue
            with self.subTest(target=target):
                self.stage(index)
                rel, record = self.project_site_fixture(target, goal)
                self.commit()
                self.assertEqual(self.dispatch(), (self.rel,))
                record["coordination_state"] = "CLAIMED"
                self.write(rel, record)
                with self.assertRaisesRegex(RuntimeError, "SITE_CANONICAL_PROJECTION_MISMATCH"):
                    self.dispatch()
                self.write(Path("data/canonical-task-registry.json"), {"tasks": [record]})
                with self.assertRaisesRegex(RuntimeError, "SITE_CANONICAL_INGRESS_NOT_PROJECTED"):
                    self.dispatch()
                (self.src / rel).unlink()
                with self.assertRaisesRegex(RuntimeError, "SITE_CANONICAL_INGRESS_NOT_PROJECTED"):
                    self.dispatch()

    def test_site_ingress_identities_cannot_be_swapped(self):
        for index, (_, (target, goal, _)) in enumerate(c.SITE_ROUTES.items()):
            if target not in c.SITE_ADMISSION_TASKS:
                continue
            with self.subTest(target=target):
                self.stage(index)
                self.commit()
                if target == "TASK-2026-0019":
                    identity = dict(c.SITE_SOCIAL_INGRESS)
                    error = "SITE_PARENT_CHILD_INGRESS_REUSE"
                elif target == "TASK-2026-0018":
                    identity = dict(c.SITE_SOCIAL_INGRESS)
                    error = "SITE_ENFORCEMENT_ORIGINAL_INGRESS_MISMATCH"
                else:
                    identity = {"materialization_id": "INTR-MAT-" + "a" * 24}
                    error = "SITE_SOCIAL_ORIGINAL_INGRESS_MISMATCH"
                self.project_ingress_fixture(goal, identity)
                with self.assertRaisesRegex(RuntimeError, error):
                    self.dispatch()

    def test_enforcement_actual_proposed_record_refuses_queued_specimen(self):
        task = c.load_json(ROOT / "tasks/TASK-2026-0018.json")
        req = c.load_json(ROOT / "docs/evidence/site-allocator/enforcement.request.json.txt")
        rel = c.REQUEST_REL.with_name("org-claim-allocator-site-enforcement-001.json")
        record_rel = Path(task["canonical_task_record"])
        record = c.load_json(ROOT / record_rel)
        self.assertEqual(record["coordination_state"], "PROPOSED")
        self.assertEqual(task["status"], "proposed")
        self.assertFalse((ROOT / rel).exists())
        task["status"] = "queued"  # isolated negative fixture; never a live request
        self.rel, self.req = rel, req
        self.write(Path("tasks/TASK-2026-0018.json"), task)
        self.write(rel, req)
        self.write(record_rel, record)
        self.write(Path("data/canonical-task-registry.json"), {"tasks": [record]})
        self.commit()
        for action in (self.select, self.dispatch):
            with self.assertRaisesRegex(RuntimeError, "SITE_CANONICAL_INGRESS_NOT_PROJECTED"):
                action()
        runtime = self.src / "runtime"
        self.write(Path("runtime") / rel, req)
        with self.assertRaisesRegex(RuntimeError, "SITE_CANONICAL_INGRESS_NOT_PROJECTED"):
            c.request_paths(self.src, runtime)

    def test_enforcement_each_original_binding_required(self):
        i = next(i for i, value in enumerate(c.SITE_ROUTES.values())
                 if value[0] == "TASK-2026-0018")
        self.stage(i)
        self.commit()
        goal = c.SITE_ROUTES[self.rel][1]
        for field, value in c.SITE_ENFORCEMENT_INGRESS.items():
            with self.subTest(field=field):
                identity = dict(c.SITE_ENFORCEMENT_INGRESS)
                identity[field] = value[:-1] + ("0" if value[-1] != "0" else "1")
                self.project_ingress_fixture(goal, identity)
                with self.assertRaisesRegex(RuntimeError, "SITE_ENFORCEMENT_ORIGINAL_INGRESS_MISMATCH"):
                    self.dispatch()

    def test_parent_cannot_reuse_enforcement_identity(self):
        i = next(i for i, value in enumerate(c.SITE_ROUTES.values())
                 if value[0] == "TASK-2026-0019")
        self.stage(i)
        self.commit()
        goal = c.SITE_ROUTES[self.rel][1]
        self.project_ingress_fixture(goal, c.SITE_ENFORCEMENT_INGRESS)
        with self.assertRaisesRegex(RuntimeError, "SITE_PARENT_ENFORCEMENT_INGRESS_REUSE"):
            self.dispatch()

    def test_exact_manual_site_retry_never_fans_out(self):
        for idx in range(len(c.SITE_ROUTES)):
            self.stage(idx)
            self.commit()
            self.assertEqual(self.dispatch(), (self.rel,))
        # The old no-input operation is preserved explicitly; partial parameters
        # must never accidentally trigger it.
        self.assertEqual(c.workflow_request_paths(self.src, "workflow_dispatch", {}),
                         (c.REQUEST_REL,))
        for kwargs, error in (
            ({"request_path": ""}, "SITE_DISPATCH_INPUTS_INVALID"),
            ({"request_path": "control/resident-execution-request.d/../other.json"}, "SITE_DISPATCH_PATH_NOT_ALLOWLISTED"),
            ({"request_path": c.REQUEST_REL.as_posix()}, "SITE_DISPATCH_PATH_NOT_ALLOWLISTED"),
            ({"target_task_id": "TASK-2026-0015"}, "SITE_DISPATCH_TARGET_MISMATCH"),
            ({"request_sha256": "A" * 64}, "SITE_DISPATCH_DIGEST_INVALID"),
            ({"request_sha256": "0" * 64}, "SITE_DISPATCH_REQUEST_BYTES_MISMATCH"),
            ({"unknown": "explicit"}, "SITE_DISPATCH_INPUTS_INVALID"),
        ):
            with self.subTest(kwargs=kwargs), self.assertRaisesRegex(RuntimeError,error):
                self.dispatch(**kwargs)
        with self.assertRaisesRegex(RuntimeError, "SITE_DISPATCH_MAIN_REQUIRED"):
            c.workflow_request_paths(self.src, "workflow_dispatch", {"ref":"refs/heads/other",
                "inputs":{"request_path":self.rel.as_posix(),
                "request_sha256":hashlib.sha256((self.src/self.rel).read_bytes()).hexdigest(),
                "target_task_id":self.req["target_task_id"]}})

    def test_manual_gallery_proposal_and_unprojected_queue_refuse(self):
        self.stage(2, status="proposed")
        self.commit()
        with self.assertRaisesRegex(RuntimeError, "TARGET_TASK_NOT_QUEUED"):
            self.dispatch()
        path = Path("tasks")/(c.GALLERY_TASK+".json")
        task = c.load_json(self.src/path)
        task["status"] = "queued"
        self.write(path,task)
        self.commit()
        with self.assertRaisesRegex(RuntimeError, "GALLERY_CANONICAL_INGRESS_NOT_PROJECTED"):
            self.dispatch()

    def test_manual_retry_requires_request_in_head(self):
        self.stage()
        self.git("add", self.rel.as_posix())
        with self.assertRaisesRegex(RuntimeError, "SITE_DISPATCH_REQUEST_NOT_COMMITTED"):
            self.dispatch()
        self.commit()
        self.assertEqual(self.dispatch(), (self.rel,))

    def test_manual_retry_rejects_worktree_bytes_even_with_matching_digest(self):
        self.stage()
        self.commit()
        path = self.src / self.rel
        path.write_bytes(path.read_bytes() + b"\n")
        with self.assertRaisesRegex(RuntimeError, "SITE_DISPATCH_REQUEST_BYTES_MISMATCH"):
            self.dispatch()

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
