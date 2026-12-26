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
        surface = ("site:social-presence", "site:main-merge-enforcement")[idx]
        scope = {"dependency_surfaces":[surface]}
        req["source_catalog_floor"].update(task_id=target, requested_at="fixture",
            required_dependency_surface=surface, scope_sha256=c.stable_hash(scope))
        self.write(Path("tasks")/(target+".json"), dict(task_id=target, status=status,
            canonical_task_record="data/canonical-task-records/"+goal+".json", requested_at="fixture",
            requirements={"mandatory":[dict(repository={"full_name":"StegVerse-Labs/Site"},scope=scope)]}))
        self.write(self.rel,req)
        self.req=req

    def select(self):
        return c.workflow_request_paths(self.src,"push",{"before":self.base})

    def test_targets(self):
        for idx in (0,1):
            self.stage(idx)
            self.commit()
            self.assertEqual(self.select(),(self.rel,))
            self.assertEqual(c.workflow_request_paths(self.src,"pull_request",
                {"pull_request":{"base":{"sha":self.base}}}),(self.rel,))
            self.base=self.git("rev-parse","HEAD")

    def test_consistent_but_wrong_site_surface(self):
        for idx in (0, 1):
            with self.subTest(index=idx):
                self.stage(idx)
                task_path = Path("tasks") / (self.req["target_task_id"] + ".json")
                task = c.load_json(self.src / task_path)
                other = ("site:main-merge-enforcement", "site:social-presence")[idx]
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
