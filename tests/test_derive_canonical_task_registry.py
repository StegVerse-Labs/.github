"""Batch registry derivation tooling remains non-authorizing and verifier-gated."""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/derive_canonical_task_registry.py"
FIXTURE = ROOT / "tests/fixtures/canonical_task_registration/fixture.request.json"
CHECKIN_FILES = (
    "scripts/check_registry_collision_checkin.py",
    "scripts/evaluate_task_registry_collision_checkin.py",
    "scripts/task_registry_checkin_event_history.py",
    "scripts/validate_task_registration_substrate_resolution.py",
    "data/task-registry-global-invariants.json",
    "data/task-registry-general-checkin-caller-policy.json",
)


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


derive = load_module("derive_canonical_task_registry", SCRIPT)


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


class DryRunTests(unittest.TestCase):
    def test_schema_identifier_is_loaded_and_compared_by_codepoint(self):
        schema = json.loads((ROOT / "schemas/canonical-task-registration-request.schema.json").read_text())
        expected = schema["properties"]["schema"]["const"]
        self.assertEqual(derive.schema_constant(), expected)
        self.assertTrue(derive.same_codepoints(expected, expected))
        self.assertFalse(derive.same_codepoints(expected + "\u200b", expected))

    def test_suite_gen_scope_digest_recomputes_from_request(self):
        result = derive.digest_fixture()
        self.assertTrue(result["passed"], result)
        self.assertEqual(
            result["recomputed_digest"],
            "sha256:0ce8d80a8145f6a8bc902ee378ebe0ea2f5beb43190706a8c5da18de0b686d95",
        )

    def test_current_dry_run_has_eight_allows_and_named_refusals_without_writes(self):
        request_dir = ROOT / "control/canonical-task-registration-requests"
        tracked = [ROOT / "data/canonical-task-registry.json", *sorted(request_dir.glob("*.json"))]
        before = {path: hashlib.sha256(path.read_bytes()).digest() for path in tracked}

        report = derive.dry_run()

        self.assertEqual(report["registry_generation"], 428)
        self.assertEqual(report["request_files"], 182)
        self.assertEqual(report["pending_legacy_seal_requests"], 34)
        self.assertEqual(report["summary"], {
            "ALLOW": 8,
            "CANONICAL_RECORD_SCHEMA_INVALID": 1,
            "EXISTING_IDENTITY_NOT_ADMISSIBLE": 2,
            "REGISTRATION_PARENT_NOT_REGISTERED": 10,
            "REGISTRATION_REQUEST_SCHEMA_INVALID": 8,
            "REGISTRY_COLLISION_CHECKIN_NOT_CONTINUE": 4,
            "TASK_IDENTITY_NOT_UNIQUE": 1,
        })
        allowed = [row for row in report["outcomes"] if row["disposition"] == "ALLOW"]
        self.assertEqual(len(allowed), 8)
        self.assertTrue(all(isinstance(row["derived_row"], dict) for row in allowed))
        self.assertTrue(all(row["generation_probe"]["filed_request_changed"] is False for row in allowed))
        after = {path: hashlib.sha256(path.read_bytes()).digest() for path in tracked}
        self.assertEqual(after, before, "dry run must not change requests or registry")


class VerifiedApplyTests(unittest.TestCase):
    def test_apply_writes_only_after_transition_verifier_allows(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for rel in ("schemas/canonical-task-record.schema.json", "schemas/canonical-task-registration-request.schema.json"):
                target = root / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(ROOT / rel, target)
            write_json(root / "data/canonical-task-registry.json", {
                "schema": "fixture",
                "generation": 41,
                "tasks": [{"task_id": "EXISTING-001"}],
            })
            write_json(root / "control/task-vector-index.json", {"tasks": [{"task_id": "INDEXED-001"}]})
            for rel in CHECKIN_FILES:
                target = root / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(ROOT / rel, target)
            request = json.loads(FIXTURE.read_text(encoding="utf-8"))
            request_path = root / "control/canonical-task-registration-requests/fixture.request.json"
            request["observed_registry_generation"] = 40
            write_json(request_path, request)

            refused = derive.apply_one("fixture.request.json", root)
            self.assertEqual(refused["failed_predicate"], "REGISTRY_GENERATION_NOT_OBSERVED_TIP")
            self.assertEqual(json.loads((root / "data/canonical-task-registry.json").read_text())["generation"], 41)
            self.assertFalse((root / f"data/canonical-task-records/{request['task_id']}.json").exists())

            request["observed_registry_generation"] = 41
            write_json(request_path, request)
            result = derive.apply_one("fixture.request.json", root)

            self.assertEqual(result["disposition"], "ALLOW", result)
            self.assertEqual(result["verifier_disposition"], "ALLOW", result)
            registry = json.loads((root / "data/canonical-task-registry.json").read_text())
            self.assertEqual(registry["generation"], 42)
            self.assertEqual(registry["tasks"][-1]["task_id"], request["task_id"])
            self.assertEqual(result["authority_effect"], "NONE_REGISTRATION_ONLY")

    def test_apply_rejects_paths_outside_request_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                derive._request_path("../request.json", Path(tmp))

    def test_apply_rejects_derived_paths_that_escape_through_symlinks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "root"
            outside = Path(tmp) / "outside"
            head = Path(tmp) / "head"
            root.mkdir()
            outside.mkdir()
            head.mkdir()
            (root / "data").mkdir()
            (root / "data/canonical-task-records").symlink_to(outside, target_is_directory=True)
            with self.assertRaises(ValueError):
                derive._install_verified_outputs(head, root, ["data/canonical-task-records/unsafe.json"])
            self.assertEqual(list(outside.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
