"""The NEW_IDENTITY authoring template plans ALLOW once filled, and each recurring defect is refused."""
from __future__ import annotations

import copy
import importlib.util
import json
import re
import shlex
import subprocess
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


PLACEHOLDER = "replace"  # every value the author must change contains this, in either case


def placeholders(value, path: str = "$") -> list[str]:
    """Paths of string values that still carry the template's placeholder marker."""
    if isinstance(value, dict):
        return [p for key, item in value.items() for p in placeholders(item, f"{path}.{key}")]
    if isinstance(value, list):
        return [p for i, item in enumerate(value) for p in placeholders(item, f"{path}[{i}]")]
    return [path] if isinstance(value, str) and PLACEHOLDER in value.lower() else []


def readme_preflight(text: str) -> list[str]:
    """Run the README's own preflight command on a request's bytes; the paths it prints."""
    readme = (ROOT / "control/canonical-task-registration-requests/README.md").read_text(encoding="utf-8")
    command = re.search(r"`(jq -r 'paths\(.*?) <request>\.json`", readme).group(1)
    done = subprocess.run(shlex.split(command), input=text, capture_output=True, text=True, check=True)
    return [f"$.{line}" for line in done.stdout.splitlines()]


def authored() -> dict:
    """The template after every README step, by hand and by machine: no placeholder left, digest last."""
    request = filled()
    task_id = "EXAMPLE-AUTHORING-GUIDE-001"
    request["request_id"] = task_id.lower()
    request["task_id"] = task_id
    request["issue"] = "StegVerse-Labs/.github#3620"
    request["record"]["source_refs"] = ["StegVerse-Labs/.github#3620"]
    request["vector"]["evidence_refs"] = ["https://github.com/StegVerse-Labs/.github/pull/3620"]
    for field in ("task_id", "correlation_id", "root_correlation_id"):
        request["record"][field] = task_id
    scope = {
        "goal": "Keep a NEW_IDENTITY authoring guide in the request folder that plans ALLOW when followed.",
        "targets": {
            "organizations": ["StegVerse-Labs"],
            "repositories": ["StegVerse-Labs/.github"],
            "components": ["canonical-task-registration-requests"],
        },
        "expected_evidence_predicates": ["AUTHORING_GUIDE_TEST_PASSES_AT_MAIN"],
    }
    for field, value in scope.items():
        request["record"][field] = copy.deepcopy(value)
        request["sealed_scope"]["scope"][field] = copy.deepcopy(value)
    request["sealed_scope"]["scope"]["finish_point"] = {
        "acceptance_test": "tests/test_registration_request_template.py passes at main",
        "predicate": "AUTHORING_GUIDE_TEST_PASSES_AT_MAIN",
        "verifier_entrypoint": "tests/test_registration_request_template.py",
        "lowest_supported_mode": "E0",
    }
    for metric in request["vector"]["metric_evidence"]:
        request["vector"]["metric_evidence"][metric] = "Read from the request folder at the observed generation."
    request["vector"]["observed_at"] = "2026-12-23T09:00:00Z"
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

    def test_fully_authored_request_plans_allow(self) -> None:
        request = authored()
        self.assertEqual(placeholders(request), [])
        receipt = plan(request)
        self.assertEqual(receipt["disposition"], "ALLOW", receipt.get("detail"))

    def test_readme_preflight_finds_every_placeholder_in_the_template(self) -> None:
        text = TEMPLATE.read_text(encoding="utf-8")
        inventory = [re.sub(r"\[(\d+)\]", r".\1", path) for path in placeholders(json.loads(text))]
        self.assertEqual(sorted(readme_preflight(text)), sorted(inventory))
        self.assertEqual(len(inventory), 37)

    def test_the_template_carries_no_real_reference_to_inherit(self) -> None:
        """A real issue or URL in the template would pass the preflight and follow every copy."""
        found = []

        def walk(value, path: str) -> None:
            if isinstance(value, dict):
                for key, item in value.items():
                    walk(item, f"{path}.{key}")
            elif isinstance(value, list):
                for i, item in enumerate(value):
                    walk(item, f"{path}[{i}]")
            elif isinstance(value, str) and re.search(r"#\d|https?://|(?:issues|pull|commit)/\w", value):
                found.append(path)

        template = json.loads(TEMPLATE.read_text(encoding="utf-8"))
        walk(template, "$")
        self.assertEqual(found, [])
        marked = placeholders(template)
        for path in ("$.issue", "$.record.source_refs[0]", "$.vector.evidence_refs[0]"):
            self.assertIn(path, marked)

    def test_readme_preflight_finds_an_escaped_placeholder_and_passes_a_clean_request(self) -> None:
        clean = json.dumps(authored())
        self.assertEqual(readme_preflight(clean), [])
        escaped = clean.replace('"lowest_supported_mode": "E0"', '"lowest_supported_mode": "\\u0052EPLACE"')
        self.assertNotIn("REPLACE", escaped)
        self.assertEqual(readme_preflight(escaped), ["$.sealed_scope.scope.finish_point.lowest_supported_mode"])

    def test_plan_does_not_refuse_a_residual_placeholder(self) -> None:
        """Boundary, not endorsement: placeholder refusal is the authoring preflight's job, not plan's.

        Whether the governed validator should refuse placeholders is the schema owner's decision.
        Until it is made, this test records that a valid seal over placeholder text still plans ALLOW,
        so the README's preflight step is the only check that catches it.
        """
        request = authored()
        request["sealed_scope"]["scope"]["finish_point"]["predicate"] = "REPLACE_FINISH_PREDICATE"
        request["vector"]["observed_at"] = "REPLACE: ISO 8601 UTC time the metrics were observed"
        request["sealed_scope"]["scope_digest"] = SEAL.digest(request["sealed_scope"]["scope"])
        self.assertEqual(len(placeholders(request)), 2)
        self.assertEqual(plan(request)["disposition"], "ALLOW")

    def test_each_recurring_defect_is_refused_for_its_own_reason(self) -> None:
        good = authored()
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
