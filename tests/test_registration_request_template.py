"""The NEW_IDENTITY authoring template plans ALLOW once filled, and each recurring defect is refused."""
from __future__ import annotations

import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "tests/fixtures/canonical_task_registration/new-identity-template/request.template.json"


def _module(name: str):
    spec = importlib.util.spec_from_file_location(f"{name}_for_template_test", ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TRANSITION = _module("canonical_task_registration_transition")
SEAL = _module("goal_scope_seal")


def filled() -> dict:
    """The template after the README steps that a machine can do: live generation, then the digest."""
    request = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    request["observed_registry_generation"] = json.loads(
        (ROOT / "data/canonical-task-registry.json").read_text(encoding="utf-8"))["generation"]
    request["sealed_scope"]["scope_digest"] = SEAL.digest(request["sealed_scope"]["scope"])
    return request


def plan(request: dict) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "request.json"
        path.write_text(json.dumps(request), encoding="utf-8")
        return TRANSITION.run("plan", path, ROOT)


def seal_nested(r): r["record"]["sealed_scope"] = r.pop("sealed_scope")
def seal_legacy_schema(r): r["sealed_scope"]["schema"] = "stegverse.dual-scope-seal/v1"
def digest_misnamed(r): r["sealed_scope"]["digest"] = r["sealed_scope"].pop("scope_digest")
def finish_point_missing(r): del r["sealed_scope"]["scope"]["finish_point"]
def finish_point_string(r): r["sealed_scope"]["scope"]["finish_point"] = "done when done"
def observed_at_missing(r): del r["vector"]["observed_at"]
def interlock_missing(r): del r["record"]["authority_model"]["interlock_intr_required_for_governed_ingress_egress"]
def blocker_shape(r): r["record"]["blockers"] = [{"predicate": "P", "detail": "d"}]


DEFECTS = (
    (seal_nested, "CANONICAL_RECORD_SCHEMA_INVALID", "sealed_scope"),
    (seal_legacy_schema, "REGISTRATION_REQUEST_SCHEMA_INVALID", "goal-scope-seal/v1"),
    (digest_misnamed, "REGISTRATION_REQUEST_SCHEMA_INVALID", "required scope_digest"),
    (finish_point_missing, "REGISTRATION_REQUEST_SCHEMA_INVALID", "required finish_point"),
    (finish_point_string, "REGISTRATION_REQUEST_SCHEMA_INVALID", "finish_point"),
    (observed_at_missing, "REGISTRATION_REQUEST_SCHEMA_INVALID", "required observed_at"),
    (interlock_missing, "CANONICAL_RECORD_SCHEMA_INVALID", "interlock_intr_required"),
    (blocker_shape, "CANONICAL_RECORD_SCHEMA_INVALID", "required blocker_id"),
)


class RegistrationRequestTemplateTests(unittest.TestCase):
    def test_filled_template_plans_allow_at_the_live_tip(self) -> None:
        receipt = plan(filled())
        self.assertEqual(receipt["disposition"], "ALLOW", receipt.get("detail"))

    def test_unfilled_template_is_refused(self) -> None:
        self.assertEqual(plan(json.loads(TEMPLATE.read_text(encoding="utf-8")))["disposition"], "FAIL_CLOSED")

    def test_record_and_sealed_scope_agree_in_the_template(self) -> None:
        request = json.loads(TEMPLATE.read_text(encoding="utf-8"))
        for field in SEAL.RECORD_SCOPE_FIELDS:
            self.assertEqual(request["record"][field], request["sealed_scope"]["scope"][field], field)

    def test_each_recurring_defect_is_refused_for_its_own_reason(self) -> None:
        good = filled()
        for mutate, code, reason in DEFECTS:
            with self.subTest(mutate.__name__):
                request = copy.deepcopy(good)
                mutate(request)
                receipt = plan(request)
                self.assertEqual(receipt["disposition"], "FAIL_CLOSED")
                self.assertEqual(receipt["failure_code"], code, receipt.get("detail"))
                self.assertIn(reason, receipt["detail"])


if __name__ == "__main__":
    unittest.main()
