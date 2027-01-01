"""Tests for scripts/registration_chain_verify.py.

The chain is built from the committed engine fixture under fixture task IDs, so it never
reads the live registry or live request files and cannot drift as the repository moves.
"""
from __future__ import annotations

import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "canonical_task_registration" / "fixture.request.json"
sys.path.insert(0, str(ROOT / "scripts"))
# The collision check-in predicate runs from the predecessor tree (same set as the engine's own tests).
CHECKIN_FILES = ("scripts/check_registry_collision_checkin.py", "scripts/evaluate_task_registry_collision_checkin.py",
                 "scripts/task_registry_checkin_event_history.py",
                 "scripts/validate_task_registration_substrate_resolution.py",
                 "data/task-registry-global-invariants.json", "data/task-registry-general-checkin-caller-policy.json")

import canonical_task_registration_transition as crt  # noqa: E402
import goal_scope_seal  # noqa: E402

spec = importlib.util.spec_from_file_location("registration_chain_verify",
                                              ROOT / "scripts" / "registration_chain_verify.py")
rcv = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(rcv)


def write(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def renamed(request: dict, new_id: str, generation: int) -> dict:
    """The fixture under another task ID, its sealed-scope digest recomputed, observing `generation`."""
    old_id = request["task_id"]
    clone = json.loads(json.dumps(request).replace(old_id, new_id))
    clone["observed_registry_generation"] = generation
    clone["sealed_scope"]["scope_digest"] = goal_scope_seal.digest(clone["sealed_scope"]["scope"])
    return clone


class Chain(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.base = self.tmp / "base"
        (self.base / "schemas").mkdir(parents=True)
        shutil.copy(ROOT / crt.RECORD_SCHEMA_PATH, self.base / crt.RECORD_SCHEMA_PATH)
        write(self.base / crt.REGISTRY, {"schema": "fixture", "generation": 41,
                                         "tasks": [{"task_id": "EXISTING-001"}]})
        write(self.base / crt.INDEX, {"tasks": [{"task_id": "INDEXED-001"}]})
        for rel in CHECKIN_FILES:
            (self.base / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / rel, self.base / rel)
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        self.a = renamed(fixture, "CHAIN-VERIFY-FIXTURE-A-001", 41)
        self.b = renamed(fixture, "CHAIN-VERIFY-FIXTURE-B-001", 42)

    def manifest(self, request: dict, name: str) -> Path:
        path = self.tmp / "manifests" / name
        write(path, request)
        return path

    def build_head(self, requests: list[tuple[dict, str]]) -> tuple[Path, list[Path]]:
        head = self.tmp / "head"
        shutil.copytree(self.base, head)
        paths = []
        for request, name in requests:
            path = self.manifest(request, name)
            body = crt.run("apply", path, head, head)
            self.assertEqual(body["disposition"], "ALLOW", body)
            paths.append(path)
        return head, paths

    def test_read_only_entrypoint_checks_all_derived_bytes(self):
        import contextlib
        import io
        import verify_canonical_task_registration_transition as verify
        head, paths = self.build_head([(self.a, 'a.json'), (self.b, 'b.json')])
        folder = head / 'control/canonical-task-registration-requests'
        folder.mkdir(parents=True, exist_ok=True)
        for path in paths:
            shutil.copy(path, folder)
        args = ['--base', str(self.base), '--head', str(head),
                *[str((folder / p.name).relative_to(head)) for p in reversed(paths)]]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(verify.main(args), 0)
            registry = head / crt.REGISTRY
            changed = registry.read_bytes() + b' '
            registry.write_bytes(changed)
            self.assertEqual(verify.main(args), 1)
            self.assertEqual(registry.read_bytes(), changed)

    def test_two_link_chain_verifies(self):
        head, paths = self.build_head([(self.a, "a.json"), (self.b, "b.json")])
        body = rcv.verify_chain(self.base, head, paths)
        self.assertEqual(body["disposition"], "ALLOW", body)
        self.assertEqual((body["base_tip"], body["final_generation"]), (41, 43))
        self.assertEqual(body["authority_effect"], "NONE_REGISTRATION_ONLY")

    def test_argument_order_does_not_matter(self):
        head, paths = self.build_head([(self.a, "a.json"), (self.b, "b.json")])
        self.assertEqual(rcv.verify_chain(self.base, head, list(reversed(paths)))["disposition"], "ALLOW")

    def test_the_existing_verifier_refuses_the_second_link(self):
        head, paths = self.build_head([(self.a, "a.json"), (self.b, "b.json")])
        self.assertEqual(crt.run("verify", paths[1], self.base, head)["disposition"], "FAIL_CLOSED")

    def test_tampered_output_is_refused_with_the_path(self):
        head, paths = self.build_head([(self.a, "a.json"), (self.b, "b.json")])
        record = head / crt.RECORDS / "CHAIN-VERIFY-FIXTURE-B-001.json"
        record.write_bytes(record.read_bytes() + b" ")
        body = rcv.verify_chain(self.base, head, paths)
        self.assertEqual(body["failure_code"], "REGISTRATION_BYTES_DIVERGE", body)
        self.assertIn(f"{crt.RECORDS}/CHAIN-VERIFY-FIXTURE-B-001.json", body["detail"]["diverged"])

    def test_missing_output_is_refused(self):
        head, paths = self.build_head([(self.a, "a.json"), (self.b, "b.json")])
        (head / crt.RECORDS / "CHAIN-VERIFY-FIXTURE-A-001.json").unlink()
        self.assertEqual(rcv.verify_chain(self.base, head, paths)["failure_code"], "REGISTRATION_NOT_APPLIED")

    def test_gap_in_generations_is_refused(self):
        head, paths = self.build_head([(self.a, "a.json"), (self.b, "b.json")])
        gap = self.manifest(dict(self.b, observed_registry_generation=43), "gap.json")
        body = rcv.verify_chain(self.base, head, [paths[0], gap])
        self.assertEqual(body["failure_code"], "REGISTRATION_CHAIN_NOT_CONTIGUOUS", body)
        for field in ("failed_predicate", "required_evidence_or_repair", "retry_entrypoint",
                      "owning_existing_goal", "next_attempt"):
            self.assertTrue(body.get(field), field)

    def test_chain_must_start_at_the_base_tip(self):
        head, paths = self.build_head([(self.a, "a.json"), (self.b, "b.json")])
        late = [self.manifest(dict(self.a, observed_registry_generation=42), "a2.json"),
                self.manifest(dict(self.b, observed_registry_generation=43), "b2.json")]
        self.assertEqual(rcv.verify_chain(self.base, head, late)["failure_code"], "REGISTRATION_CHAIN_NOT_CONTIGUOUS")

    def test_single_manifest_delegates_to_the_existing_verifier(self):
        head, paths = self.build_head([(self.a, "a.json")])
        body = rcv.verify_chain(self.base, head, paths)
        self.assertEqual((body["disposition"], body["mode"]), ("ALLOW", "single-delegated"))
        self.assertEqual(body["steps"][0], crt.run("verify", paths[0], self.base, head))

    def batch(self, *requests: dict) -> tuple[Path, list[Path], dict]:
        head = self.tmp / "head"
        shutil.copytree(self.base, head)
        paths = [self.manifest(dict(r, observed_registry_generation=41), f"{i}.json") for i, r in enumerate(requests)]
        return head, paths, rcv.write_batch(self.base, head, paths)

    def test_batch_lands_every_row_in_one_generation(self):
        head, paths, body = self.batch(self.a, self.b)
        self.assertEqual((body["disposition"], body["mode"], body["final_generation"]), ("ALLOW", "batch", 42), body)
        base, new = (json.loads((r / crt.REGISTRY).read_bytes()) for r in (self.base, head))
        self.assertEqual(new["generation"], base["generation"] + 1)
        self.assertEqual(new["tasks"][:len(base["tasks"])], base["tasks"])
        self.assertEqual([t["task_id"] for t in new["tasks"][len(base["tasks"]):]],
                         ["CHAIN-VERIFY-FIXTURE-A-001", "CHAIN-VERIFY-FIXTURE-B-001"])
        self.assertEqual(rcv.verify_chain(self.base, head, list(reversed(paths)))["disposition"], "ALLOW")

    def test_batch_files_equal_the_engine_output_for_each_request_alone(self):
        head, paths, _ = self.batch(self.a, self.b)
        for path, request in zip(paths, (self.a, self.b)):
            alone = self.tmp / ("alone-" + path.stem)
            shutil.copytree(self.base, alone)
            self.assertEqual(crt.run("apply", path, alone, alone)["disposition"], "ALLOW")
            name = request["task_id"] + ".json"
            for folder in (crt.RECORDS, crt.VECTORS, crt.INDEX_SHARDS, crt.SEALS):
                self.assertEqual((head / folder / name).read_bytes(), (alone / folder / name).read_bytes())

    def test_batch_refuses_a_changed_existing_row_or_a_second_generation_step(self):
        for change in ("row", "generation"):
            shutil.rmtree(self.tmp / "head", ignore_errors=True)
            head, paths, _ = self.batch(self.a, self.b)
            registry = json.loads((head / crt.REGISTRY).read_bytes())
            if change == "row":
                registry["tasks"][0]["edited"] = True
            else:
                registry["generation"] += 1
            (head / crt.REGISTRY).write_bytes(crt.dump(registry))
            body = rcv.verify_chain(self.base, head, paths)
            self.assertEqual(body["failure_code"], "REGISTRATION_BYTES_DIVERGE", change)

    def test_batch_with_one_task_twice_is_refused_and_writes_nothing(self):
        head, _, body = self.batch(self.a, self.a)
        self.assertEqual(body["failure_code"], "REGISTRATION_CHAIN_STEP_REFUSED", body)
        self.assertEqual(body["detail"]["failure_code"], "TASK_IDENTITY_NOT_UNIQUE")
        self.assertEqual((head / crt.REGISTRY).read_bytes(), (self.base / crt.REGISTRY).read_bytes())
        self.assertFalse((head / crt.RECORDS / "CHAIN-VERIFY-FIXTURE-A-001.json").exists())

    def child_of(self, child: dict, parent_id: str) -> dict:
        child = json.loads(json.dumps(child))
        child["record"]["parent_task_id"] = child["record"]["root_correlation_id"] = parent_id
        return child

    def test_batch_places_a_parent_before_a_child_whose_file_name_sorts_first(self):
        # batch() names the files 0.json, 1.json, ...: the child sorts before its parent
        head, paths, body = self.batch(self.child_of(self.b, self.a["task_id"]), self.a)
        self.assertEqual((body["disposition"], body.get("final_generation")), ("ALLOW", 42), body)
        tasks = json.loads((head / crt.REGISTRY).read_bytes())["tasks"]
        self.assertEqual([t["task_id"] for t in tasks[-2:]], [self.a["task_id"], self.b["task_id"]])

    def test_batch_refuses_a_parent_cycle(self):
        _, _, body = self.batch(self.child_of(self.a, self.b["task_id"]), self.child_of(self.b, self.a["task_id"]))
        self.assertEqual(body["failure_code"], "REGISTRATION_CHAIN_STEP_REFUSED", body)
        self.assertEqual(body["detail"]["failure_code"], "REGISTRATION_PARENT_NOT_REGISTERED")

    def test_write_refuses_requests_that_do_not_observe_the_tip(self):
        paths = [self.manifest(self.a, "a.json"), self.manifest(self.b, "b.json")]
        body = rcv.write_batch(self.base, self.base, paths)
        self.assertEqual(body["failure_code"], "REGISTRATION_BATCH_NOT_AT_BASE_TIP")

    def test_base_tree_is_not_written(self):
        before = {p.relative_to(self.base): p.read_bytes() for p in self.base.rglob("*") if p.is_file()}
        head, paths = self.build_head([(self.a, "a.json"), (self.b, "b.json")])
        rcv.verify_chain(self.base, head, paths)
        after = {p.relative_to(self.base): p.read_bytes() for p in self.base.rglob("*") if p.is_file()}
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
