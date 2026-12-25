"""Scope-seal request conformance: mechanical repairs only, seal content untouched."""
from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path
import tempfile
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



class WriteDomainTest(unittest.TestCase):
    """The write path is bounded: legacy strings only, selected requests only, recognized outcomes only."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.dir = root / "requests"
        self.dir.mkdir()
        self.registry = root / "registry.json"
        self.registry.write_text(json.dumps({"generation": 428, "tasks": []}))

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, name, req):
        path = self.dir / name
        path.write_text(json.dumps(req, indent=2) + "\n")
        return path, path.read_bytes()

    def run_survey(self, selection, outcome):
        return conf.survey(write_selection=frozenset(selection), requests_dir=self.dir,
                           registry=self.registry, plan_fn=lambda _req: outcome)

    def test_future_schema_with_valid_digest_is_reported_never_written(self):
        path, before = self.put("future.json", request("stegverse.goal-scope-seal/v2"))
        rows = self.run_survey({"future.json"}, {"disposition": "ALLOW"})
        self.assertEqual(rows[0]["disposition"], "UNKNOWN_SEAL_SCHEMA_REPORTED_UNCHANGED")
        self.assertEqual(path.read_bytes(), before)

    def test_request_without_a_sealed_scope_is_out_of_domain(self):
        req = request()
        del req["sealed_scope"]
        path, before = self.put("old.json", req)
        self.assertEqual(self.run_survey({"old.json"}, {"disposition": "ALLOW"}),
                         [{"request": "old.json", "disposition": "WRITE_REFUSED_NOT_IN_DOMAIN"}])
        self.assertEqual(path.read_bytes(), before)

    def test_missing_plan_receipt_refuses_write(self):
        path, before = self.put("a.json", request())
        rows = self.run_survey({"a.json"}, {"disposition": "NO_RECEIPT", "failure_code": None})
        self.assertEqual(rows[0]["disposition"], "WRITE_REFUSED_UNCHANGED")
        self.assertEqual(rows[0]["refusal"], "PLAN_OUTCOME_NOT_WRITABLE:NO_RECEIPT")
        self.assertEqual(path.read_bytes(), before)

    def test_authorial_schema_invalid_stays_read_only(self):
        path, before = self.put("a.json", request())
        rows = self.run_survey({"a.json"}, {"disposition": "FAIL_CLOSED",
                                            "failure_code": "REGISTRATION_REQUEST_SCHEMA_INVALID"})
        self.assertEqual(rows[0]["disposition"], "WRITE_REFUSED_UNCHANGED")
        self.assertEqual(path.read_bytes(), before)

    def test_unrecognized_failure_refuses_write(self):
        path, before = self.put("a.json", request())
        rows = self.run_survey({"a.json"}, {"disposition": "FAIL_CLOSED", "failure_code": "SOMETHING_NEW"})
        self.assertEqual(rows[0]["refusal"], "PLAN_OUTCOME_NOT_WRITABLE:SOMETHING_NEW")
        self.assertEqual(path.read_bytes(), before)

    def test_unselected_request_is_never_written(self):
        path, before = self.put("a.json", request())
        rows = self.run_survey(set(), {"disposition": "ALLOW"})
        self.assertNotIn("disposition", rows[0])
        self.assertEqual(path.read_bytes(), before)

    @staticmethod
    def stale_then(at_tip):
        """Plan stub: stale generation unless observed at the tip (428), then `at_tip`."""
        def plan_fn(req):
            if req.get("observed_registry_generation") != 428:
                return {"disposition": "FAIL_CLOSED", "failure_code": "REGISTRY_GENERATION_NOT_OBSERVED_TIP"}
            return at_tip
        return plan_fn

    def stale_request(self, schema="stegverse.dualscope-seal/v1"):
        req = request(schema)
        req["observed_registry_generation"] = 424
        return req

    def test_stale_generation_hiding_a_downstream_failure_refuses_write(self):
        path, before = self.put("a.json", self.stale_request())
        rows = conf.survey(write_selection=frozenset({"a.json"}), requests_dir=self.dir, registry=self.registry,
                           plan_fn=self.stale_then({"disposition": "FAIL_CLOSED",
                                                    "failure_code": "REGISTRATION_PARENT_NOT_REGISTERED"}))
        self.assertEqual(rows[0]["plan_at_tip_probe"]["failure_code"], "REGISTRATION_PARENT_NOT_REGISTERED")
        self.assertEqual(rows[0]["refusal"], "PLAN_OUTCOME_NOT_WRITABLE:REGISTRATION_PARENT_NOT_REGISTERED")
        self.assertEqual(path.read_bytes(), before)

    def test_stale_generation_alone_is_written_without_persisting_the_probe_generation(self):
        path, before = self.put("a.json", self.stale_request())
        rows = conf.survey(write_selection=frozenset({"a.json"}), requests_dir=self.dir, registry=self.registry,
                           plan_fn=self.stale_then({"disposition": "ALLOW"}))
        self.assertEqual(rows[0]["disposition"], "WRITTEN")
        written = json.loads(path.read_bytes())
        self.assertEqual(written["observed_registry_generation"], 424, "probe generation must not persist")
        self.assertEqual(written["sealed_scope"]["schema"], conf.SEAL_SCHEMA)
        self.assertEqual(written["sealed_scope"]["scope_digest"],
                         json.loads(before)["sealed_scope"]["scope_digest"])

    def test_stale_generation_first_refusal_alone_never_admits_a_write(self):
        path, before = self.put("a.json", self.stale_request())
        stale = {"disposition": "FAIL_CLOSED", "failure_code": "REGISTRY_GENERATION_NOT_OBSERVED_TIP"}
        rows = self.run_survey({"a.json"}, stale)  # the probe also returns stale: no ALLOW anywhere
        self.assertEqual(rows[0]["disposition"], "WRITE_REFUSED_UNCHANGED")
        self.assertEqual(path.read_bytes(), before)

    def test_tampered_scope_refuses_write(self):
        req = request()
        req["sealed_scope"]["scope"]["goal"] = "changed"
        path, before = self.put("a.json", req)
        rows = self.run_survey({"a.json"}, {"disposition": "ALLOW"})
        self.assertEqual(rows[0]["refusal"], "SCOPE_DIGEST_DOES_NOT_RECOMPUTE")
        self.assertEqual(path.read_bytes(), before)

    def test_selecting_a_name_outside_the_domain_is_refused(self):
        rows = self.run_survey({"nope.json"}, {"disposition": "ALLOW"})
        self.assertEqual(rows[-1], {"request": "nope.json", "disposition": "WRITE_REFUSED_NOT_IN_DOMAIN"})

    def test_write_without_selection_is_refused_by_cli(self):
        with self.assertRaises(SystemExit):
            conf.main(["--write"])


class SealLocationTest(unittest.TestCase):
    """A seal outside the request root is reported, never repaired or written."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.dir = root / "requests"
        self.dir.mkdir()
        self.registry = root / "registry.json"
        self.registry.write_text(json.dumps({"generation": 430, "tasks": []}))
        self.plans = []

    def tearDown(self):
        self.tmp.cleanup()

    def plan_fn(self, req):
        self.plans.append(req)
        return {"disposition": "ALLOW"}

    @staticmethod
    def nested(both=False):
        req = request()
        seal = req["sealed_scope"] if both else req.pop("sealed_scope")
        req["record"]["sealed_scope"] = copy.deepcopy(seal)
        return req

    def put(self, name, req):
        path = self.dir / name
        path.write_text(json.dumps(req, indent=2) + "\n")
        return path, path.read_bytes()

    def survey(self, selection=()):
        return conf.survey(write_selection=frozenset(selection), requests_dir=self.dir,
                           registry=self.registry, plan_fn=self.plan_fn)

    def test_locations(self):
        self.assertEqual(conf.seal_location(request()), "ROOT")
        self.assertEqual(conf.seal_location(self.nested()), "NESTED")
        self.assertEqual(conf.seal_location(self.nested(both=True)), "BOTH")
        bare = request()
        del bare["sealed_scope"]
        self.assertEqual(conf.seal_location(bare), "NONE")

    def test_nested_only_is_reported_with_its_digest_and_not_planned(self):
        path, before = self.put("n.json", self.nested())
        rows = self.survey()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["seal_status"], "NESTED_SEAL")
        self.assertEqual(rows[0]["nested_seal_schema_filed"], "stegverse.dual-scope-seal/v1")
        self.assertTrue(rows[0]["nested_scope_digest_recomputes"])
        self.assertEqual(rows[0]["disposition"], "NESTED_SEAL_REPORTED_UNCHANGED")
        self.assertEqual(self.plans, [], "a report-only row must not be planned as if repaired")
        self.assertEqual(path.read_bytes(), before)

    def test_nested_only_selected_for_write_is_refused_unchanged(self):
        path, before = self.put("n.json", self.nested())
        rows = self.survey({"n.json"})
        self.assertEqual(rows, [r for r in rows if r["request"] == "n.json"])
        self.assertEqual(rows[0]["disposition"], "WRITE_REFUSED_UNCHANGED")
        self.assertEqual(rows[0]["refusal"], "SEAL_LOCATION_NOT_IN_REPAIR_DOMAIN:NESTED")
        self.assertEqual(path.read_bytes(), before)

    def test_both_locations_are_ambiguous_and_refused(self):
        path, before = self.put("b.json", self.nested(both=True))
        rows = self.survey({"b.json"})
        self.assertEqual(rows[0]["seal_status"], "AMBIGUOUS_SEAL_LOCATION")
        self.assertEqual(rows[0]["refusal"], "SEAL_LOCATION_NOT_IN_REPAIR_DOMAIN:BOTH")
        self.assertEqual(path.read_bytes(), before)

    def test_tampered_nested_digest_is_reported_false(self):
        req = self.nested()
        req["record"]["sealed_scope"]["scope"]["goal"] = "changed"
        self.put("t.json", req)
        self.assertFalse(self.survey()[0]["nested_scope_digest_recomputes"])

    def test_registered_nested_request_is_skipped(self):
        self.registry.write_text(json.dumps({"generation": 430, "tasks": [{"task_id": "X-001"}]}))
        self.put("n.json", self.nested())
        self.assertEqual(self.survey(), [])

    def test_root_legacy_rows_are_unchanged_beside_a_nested_one(self):
        self.put("a.json", request())
        self.put("n.json", self.nested())
        rows = self.survey()
        self.assertEqual([r["seal_status"] for r in rows], ["LEGACY", "NESTED_SEAL"])
        self.assertEqual(rows[0]["repairs"], ["seal_schema", "self_parent", "authority_model", "completion",
                                              "worker_claim"])
        self.assertEqual(len(self.plans), 1)


MALFORMED_ROOTS = (False, [], "bad", 0, {"schema": []}, {"schema": {}}, {"schema": 1})


class MalformedSealTest(SealLocationTest):
    """A present but malformed root seal is reported, never planned, repaired or written."""

    @staticmethod
    def malformed(root, both=False):
        req = request()
        seal = req.pop("sealed_scope")
        req["sealed_scope"] = root
        if both:
            req["record"]["sealed_scope"] = seal
        return req

    def test_classifier_types_before_membership(self):
        for root in MALFORMED_ROOTS:
            with self.subTest(root=root):
                self.assertEqual(conf.seal_status({"sealed_scope": root}), "MALFORMED")
                self.assertFalse(conf.needs_seal_repair({"sealed_scope": root}))
        self.assertEqual(conf.seal_status({"sealed_scope": None}), "NO_SEAL")
        self.assertEqual(conf.seal_status({}), "NO_SEAL")
        self.assertEqual(conf.seal_status({"sealed_scope": {}}), "NO_SEAL")

    def test_root_only_malformed_is_reported_and_refused(self):
        for i, root in enumerate(MALFORMED_ROOTS):
            with self.subTest(root=root):
                name = f"m{i}.json"
                path, before = self.put(name, self.malformed(root))
                row = [r for r in self.survey({name}) if r["request"] == name][0]
                self.assertEqual(row["seal_status"], "MALFORMED")
                self.assertEqual(row["refusal"], "SEAL_MALFORMED_NOT_IN_REPAIR_DOMAIN")
                self.assertEqual(path.read_bytes(), before)
        self.assertEqual(self.plans, [])

    def test_both_with_malformed_root_is_ambiguous_not_a_crash(self):
        for i, root in enumerate(MALFORMED_ROOTS):
            with self.subTest(root=root):
                name = f"b{i}.json"
                path, before = self.put(name, self.malformed(root, both=True))
                row = [r for r in self.survey({name}) if r["request"] == name][0]
                self.assertEqual(row["seal_status"], "AMBIGUOUS_SEAL_LOCATION")
                self.assertTrue(row["root_seal_malformed"])
                self.assertEqual(row["refusal"], "SEAL_LOCATION_NOT_IN_REPAIR_DOMAIN:BOTH")
                self.assertEqual(path.read_bytes(), before)
        self.assertEqual(self.plans, [])

    def test_registered_malformed_is_skipped_and_census_continues(self):
        self.registry.write_text(json.dumps({"generation": 430, "tasks": [{"task_id": "REG-001"}]}))
        reg = self.malformed({"schema": []})
        reg["task_id"] = "REG-001"
        self.put("a-registered.json", reg)
        self.put("b-valid.json", request())
        rows = self.survey()
        self.assertEqual([r["request"] for r in rows], ["b-valid.json"])
        self.assertEqual(rows[0]["seal_status"], "LEGACY")
        self.assertEqual(len(self.plans), 1)


if __name__ == "__main__":
    unittest.main()
