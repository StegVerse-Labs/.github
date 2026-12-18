"""Scope-seal request conformance: mechanical repairs only, seal content untouched."""
from __future__ import annotations

import copy
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("conf", ROOT / "scripts/scope_seal_request_conformance.py")
conf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(conf)


def request(schema="stegverse.dual-scope-seal/v1"):
    scope = {"goal": "g", "targets": ["t"], "expected_evidence_predicates": ["p"], "finish_point": "f"}
    return {
        "task_id": "X-001",
        "sealed_scope": {"schema": schema, "scope": scope, "scope_digest": conf._seal.digest(scope)},
        "record": {"task_id": "X-001", "parent_task_id": "X-001", "root_correlation_id": "X-001",
                   "authority_model": "NONE_REGISTRATION_ONLY", "completion": {"predicate": "DONE"},
                   "worker_claim": None},
    }


class ConformanceTest(unittest.TestCase):
    def test_seal_constant_is_the_checker_constant(self):
        self.assertEqual(conf.SEAL_SCHEMA, conf._seal.SEAL_SCHEMA)
        self.assertEqual(len(conf.SEAL_SCHEMA), 28)
        self.assertEqual([hex(ord(c)) for c in conf.SEAL_SCHEMA.split(".")[1][:4]],
                         ["0x67", "0x6f", "0x61", "0x6c"])

    def test_both_variants_need_repair_and_the_canonical_does_not(self):
        self.assertTrue(conf.needs_seal_repair(request("stegverse.dual-scope-seal/v1")))
        self.assertTrue(conf.needs_seal_repair(request("stegverse.dualscope-seal/v1")))
        self.assertFalse(conf.needs_seal_repair(request(conf.SEAL_SCHEMA)))

    def test_repairs_are_mechanical_and_scope_is_untouched(self):
        original = request()
        repaired, applied = conf.repair(original)
        self.assertEqual(applied, ["seal_schema", "self_parent", "authority_model", "completion", "worker_claim"])
        self.assertEqual(repaired["sealed_scope"]["schema"], conf.SEAL_SCHEMA)
        self.assertEqual(repaired["sealed_scope"]["scope"], original["sealed_scope"]["scope"])
        self.assertEqual(repaired["sealed_scope"]["scope_digest"], original["sealed_scope"]["scope_digest"])
        self.assertTrue(conf.digest_holds(repaired))
        self.assertIsNone(repaired["record"]["parent_task_id"])
        self.assertEqual(repaired["record"]["root_correlation_id"], "X-001")
        self.assertTrue(repaired["record"]["worker_claim"]["projection_only"])
        self.assertEqual(original["record"]["parent_task_id"], "X-001", "input must not be mutated")

    def test_conformant_fields_are_left_alone(self):
        req = request(conf.SEAL_SCHEMA)
        req["record"].update(parent_task_id="PARENT-001", authority_model=dict(conf.AUTHORITY_MODEL),
                             completion=dict(conf.COMPLETION), worker_claim=dict(conf.WORKER_CLAIM))
        repaired, applied = conf.repair(copy.deepcopy(req))
        self.assertEqual(applied, [])
        self.assertEqual(repaired, req)

    def test_tampered_scope_does_not_hold(self):
        req = request()
        req["sealed_scope"]["scope"]["goal"] = "changed"
        repaired, _ = conf.repair(req)
        self.assertFalse(conf.digest_holds(repaired))


if __name__ == "__main__":
    unittest.main()
