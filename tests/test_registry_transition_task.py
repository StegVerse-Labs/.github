from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TASK_PATH = ROOT / "tools/tasks/registry_transition/registry_transition.py"
SPEC = importlib.util.spec_from_file_location("registry_transition_task", TASK_PATH)
assert SPEC and SPEC.loader
TASK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(TASK)

FIXTURE = ROOT / "tests/fixtures/canonical_task_registration/fixture.request.json"
CHECKIN_FILES = (
    "scripts/check_registry_collision_checkin.py",
    "scripts/evaluate_task_registry_collision_checkin.py",
    "scripts/task_registry_checkin_event_history.py",
    "scripts/validate_task_registration_substrate_resolution.py",
    "data/task-registry-global-invariants.json",
    "data/task-registry-general-checkin-caller-policy.json",
)


def write(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


class RegistryTransitionTaskTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.temp)
        self.root = self.temp / "root"
        self.root.mkdir()
        self.request = json.loads(FIXTURE.read_text(encoding="utf-8"))
        self.request["observed_registry_generation"] = 0
        (self.root / "schemas").mkdir()
        shutil.copy(ROOT / "schemas/canonical-task-record.schema.json", self.root / "schemas/canonical-task-record.schema.json")
        write(self.root / TASK.TRANSITION.REGISTRY, {
            "schema": "fixture.registry/v1",
            "generation": 41,
            "tasks": [{"task_id": "ALREADY-REGISTERED-001"}],
        })
        for rel in CHECKIN_FILES:
            destination = self.root / rel
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / rel, destination)
        write(self.root / f"{TASK.TRANSITION.REQUESTS}/fixture.json", self.request)

    def test_batch_appends_rowless_request_and_ignores_observed_generation(self):
        receipt = TASK.run_batch(self.root)
        registry = json.loads((self.root / TASK.TRANSITION.REGISTRY).read_text(encoding="utf-8"))
        row = registry["tasks"][-1]
        task_id = self.request["task_id"]

        self.assertEqual(receipt["disposition"], "ALLOW")
        self.assertEqual((receipt["predecessor_registry_generation"], receipt["successor_registry_generation"]), (41, 42))
        self.assertEqual((receipt["prior_task_count"], receipt["appended_task_count"], receipt["task_count"]), (1, 1, 2))
        self.assertEqual(registry["tasks"][0], {"task_id": "ALREADY-REGISTERED-001"})
        self.assertEqual(row["task_id"], task_id)
        self.assertEqual(row["cosv_task_vector"], "10100000110000")
        self.assertEqual(row["source_state_vector_ref"], f"control/task-vectors/{task_id}.json")
        self.assertTrue(all(row[key] == value for key, value in self.request["record"].items()))
        self.assertTrue(receipt["non_completion_report"])
        self.assertTrue((self.root / receipt["non_completion_report"]).is_file())
        for relative in (
            f"data/canonical-task-records/{task_id}.json",
            f"control/task-vectors/{task_id}.json",
            f"control/task-vector-index.d/{task_id}.json",
            f"control/goal-scope-seals/{task_id}.json",
        ):
            self.assertTrue((self.root / relative).is_file(), relative)

    def test_legacy_prose_finish_point_without_record_local_fields_is_six_fielded(self):
        self.request["sealed_scope"]["scope"]["finish_point"] = "Acceptance prose remains verbatim."
        self.request["sealed_scope"]["scope_digest"] = TASK.TRANSITION.sha(
            TASK.TRANSITION.canon(self.request["sealed_scope"]["scope"])
        )
        write(self.root / f"{TASK.TRANSITION.REQUESTS}/fixture.json", self.request)

        receipt = TASK.run_batch(self.root)

        self.assertEqual(receipt["disposition"], "ALLOW_WITH_NON_COMPLETIONS")
        self.assertEqual(receipt["appended_task_count"], 0)
        failure = receipt["non_completions"][0]
        self.assertEqual(failure["failed_predicate"], "GOAL_FINISH_POINT_NOT_TESTABLE")
        for field in ("failure_code", "failed_predicate", "required_evidence_or_repair",
                      "retry_entrypoint", "owning_existing_goal", "next_attempt"):
            self.assertTrue(failure.get(field), field)
        report = json.loads((self.root / receipt["non_completion_report"]).read_text())
        self.assertEqual(report["non_completions"], [{
            field: failure[field] for field in (
                "task_id", "failure_code", "failed_predicate", "required_evidence_or_repair",
                "retry_entrypoint", "owning_existing_goal", "next_attempt",
            )
        }])
        registry = json.loads((self.root / TASK.TRANSITION.REGISTRY).read_text(encoding="utf-8"))
        self.assertEqual(registry["generation"], 41)
        self.assertEqual(len(registry["tasks"]), 1)

    def test_legacy_prose_finish_point_uses_record_local_derivation_fields(self):
        self.request["record"]["finish_point"] = {
            "acceptance_test": "Record-local acceptance is not substituted for the filed prose.",
            "predicate": "RECORD_LOCAL_PREDICATE",
            "verifier_entrypoint": "python tests/test_registry_transition_task.py",
            "lowest_supported_mode": "E0",
        }
        self.request["sealed_scope"]["scope"]["finish_point"] = "The request's acceptance prose stays verbatim."
        self.request["sealed_scope"]["scope_digest"] = TASK.TRANSITION.sha(
            TASK.TRANSITION.canon(self.request["sealed_scope"]["scope"])
        )
        write(self.root / f"{TASK.TRANSITION.REQUESTS}/fixture.json", self.request)

        receipt = TASK.run_batch(self.root)
        task_id = self.request["task_id"]
        seal = json.loads((self.root / f"control/goal-scope-seals/{task_id}.json").read_text())

        self.assertEqual(receipt["disposition"], "ALLOW")
        self.assertEqual(seal["scope"]["finish_point"], {
            "acceptance_test": "The request's acceptance prose stays verbatim.",
            "predicate": "RECORD_LOCAL_PREDICATE",
            "verifier_entrypoint": "python tests/test_registry_transition_task.py",
            "lowest_supported_mode": "E0",
        })
        self.assertEqual(seal["scope_digest"], TASK.TRANSITION.sha(TASK.TRANSITION.canon(seal["scope"])))

    def test_duplicate_rowless_requests_are_reported_not_arbitrarily_selected(self):
        duplicate = copy.deepcopy(self.request)
        duplicate["request_id"] = "fixture-canonical-task-registration-duplicate"
        write(self.root / f"{TASK.TRANSITION.REQUESTS}/duplicate.json", duplicate)

        receipt = TASK.run_batch(self.root)

        self.assertEqual(receipt["appended_task_count"], 0)
        self.assertEqual(len(receipt["non_completions"]), 2)
        self.assertTrue(all(row["failed_predicate"] == "TASK_IDENTITY_NOT_UNIQUE"
                            for row in receipt["non_completions"]))

    def test_unsafe_task_id_cannot_escape_generated_output_directories(self):
        self.request["task_id"] = "../OUTSIDE-001"
        self.request["record"]["task_id"] = "../OUTSIDE-001"
        write(self.root / f"{TASK.TRANSITION.REQUESTS}/fixture.json", self.request)

        receipt = TASK.run_batch(self.root)

        self.assertEqual(receipt["appended_task_count"], 0)
        self.assertEqual(receipt["non_completions"][0]["failed_predicate"], "REGISTRATION_REQUEST_SCHEMA_INVALID")
        self.assertFalse((self.root.parent / "OUTSIDE-001.json").exists())

    def test_filed_cosv_specimens_recompute_exactly(self):
        from scripts.cosv import encode_task

        jordan = json.loads((ROOT / "control/canonical-task-registration-requests/jordan-cures-remainder-001.json").read_text())
        ss_vector = json.loads((ROOT / "control/task-vectors/SS-ERL-KV-PROPAGATION-VERIFICATION-001.json").read_text())
        self.assertEqual(encode_task(jordan["vector"]["exact_metrics"]), "10100000110000")
        self.assertEqual(encode_task(ss_vector["exact_metrics"]), "71000000100101")

    def test_catalog_selects_pushes_touching_registration_requests(self):
        catalog = json.loads((ROOT / "tools/tasks/task_catalog.json").read_text())
        group = catalog["groups"][0]
        self.assertEqual(group["events"], ["push"])
        self.assertEqual(group["path_filters"]["push"]["paths"],
                         ["control/canonical-task-registration-requests/**"])
        step = group["steps"][0]
        content = (ROOT / step["run_file"]).read_bytes()
        self.assertEqual(hashlib.sha256(content).hexdigest(), step["run_sha256"])


if __name__ == "__main__":
    unittest.main()
