"""Pure isolated negative controls; no ledger, receipt issuance, or dispatch."""
import ast
import copy
import importlib.util
import json
import unittest
from pathlib import Path
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/consume_org_claim_allocator_request.py"
spec = importlib.util.spec_from_file_location("consumer", SCRIPT)
consumer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(consumer)
REQUEST = json.loads((ROOT / "control/resident-execution-request.d/org-claim-allocator-workspace-kv-site-001.json").read_text())
TARGET = REQUEST["target_task_id"]
DIGEST = consumer.stable_hash(REQUEST)
# This is a pure boundary-field fixture, never a signed or filed receipt.
BOUNDARY = {"request_sha256": DIGEST, "task_id": TARGET, "fencing_token": 8}

class Binding(unittest.TestCase):
    def test_matching_request(self):
        consumer.require_grant_request_binding(BOUNDARY, DIGEST, TARGET, TARGET)

    def test_mutated_request_id(self):
        changed = copy.deepcopy(REQUEST)
        changed["request_id"] += "-different"
        with self.assertRaisesRegex(consumer.ClaimFailClosed, "PRIOR_GRANT_REQUEST_BINDING_MISMATCH"):
            consumer.require_grant_request_binding(BOUNDARY, consumer.stable_hash(changed), TARGET, TARGET)

    def test_different_target(self):
        with self.assertRaises(consumer.ClaimFailClosed):
            consumer.require_grant_request_binding(BOUNDARY, DIGEST, TARGET, "TASK-2099-9999")

    def test_different_prior_task(self):
        with self.assertRaises(consumer.ClaimFailClosed):
            consumer.require_grant_request_binding(dict(BOUNDARY, task_id="TASK-2099-9999"), DIGEST, TARGET, TARGET)

    def test_missing_or_invalid_digest(self):
        for digest in (None, "", "x" * 64, "0" * 64):
            with self.subTest(digest=digest), self.assertRaises(consumer.ClaimFailClosed):
                consumer.require_grant_request_binding({"task_id": TARGET}, digest, TARGET, TARGET)

    def test_actual_nested_allow_refuses_before_projection(self):
        # Execute the actual nested source function with a mismatched boundary;
        # projection is a spy and must never be reached. No receipt exists.
        tree = ast.parse(SCRIPT.read_text())
        outer = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "consume_request")
        allow = next(n for n in outer.body if isinstance(n, ast.FunctionDef) and n.name == "allow")
        node = ast.Module(body=[allow], type_ignores=[])
        from typing import Mapping, Any
        readback, projection = Mock(), Mock()
        namespace = {"Mapping": Mapping, "Any": Any, "request_hash": DIGEST, "target": TARGET,
                     "require_grant_request_binding": consumer.require_grant_request_binding,
                     "organization_readback": readback, "runtime_claim_projection": projection}
        exec(compile(node, str(SCRIPT), "exec"), namespace)
        with self.assertRaises(consumer.ClaimFailClosed):
            namespace["allow"](TARGET, {"boundary_evidence": dict(BOUNDARY, request_sha256="f"*64)}, None, replayed=True)
        readback.assert_not_called()
        projection.assert_not_called()

    def test_fresh_readback_refuses_mismatched_boundary_before_verifier(self):
        # Spy the existing native readback adapters, no simulated ledger writes.
        from unittest.mock import patch
        store = Mock()
        store.get.return_value = {"boundary_evidence": dict(BOUNDARY, request_sha256="f"*64)}
        ledger = Mock()
        custody = {"organization_store": store, "organization_ledger": ledger}
        attempted = {"transition_class": consumer.GRANTED, "request_sha256": DIGEST,
                     "target_task_id": TARGET, "claim_task_id": TARGET,
                     "organization_receipt_sha256": "a"*64, "organization_receipt_appended": True,
                     "repository_receipt_sha256": "b"*64}
        with patch.object(consumer, "ledger_custody", return_value=custody), patch.object(consumer, "organization_readback") as verify:
            result = consumer.readback(ROOT, "offline-test-fixture", attempted)
        self.assertEqual(result["disposition"], "FAIL_CLOSED")
        self.assertEqual(result["attempts"][0]["organization_readback"], "REFUSED:PRIOR_GRANT_REQUEST_BINDING_MISMATCH")
        verify.assert_not_called()

if __name__ == "__main__":
    unittest.main()
