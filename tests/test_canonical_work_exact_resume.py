"""Isolated review tests; no native authorization, live runtime or claims."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

MID = "INTR-MAT-3c244a8672c45815167048b1"
TASK = "SITE-SOCIAL-PRESENCE-BOOTSTRAP-REMEDIATION-001"
REQUEST_SHA = "4156f2c452d6c735027fed0d7b58db8077387992f515ca8894df0c8e77fcdae1"
PAYLOAD_SHA = "b8951c2a9f80e3fd8e706632e22c1f81699d5bef28ced74c2f3a2012177d10ff"
CLAIM = {"authority": "WORKERCOORDINATOR", "claim_ref": None, "fence_ref": None, "projection_only": True}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def runner():
    """Load actual runner source with dependency-boundary fixture stubs only."""
    builder = types.ModuleType("build_canonical_work_intr_request")
    builder.resolve_task = lambda **kwargs: (None, None)
    transport = types.ModuleType("serve_hil_intr_materialization_ingress")
    transport.ORIGIN_RELAY = "TVC_RELAY_EGRESS"
    transport.ORIGIN_NODE = "STEGOS_NODE_OUTBOX"
    workers = types.ModuleType("workers")
    relay = types.ModuleType("workers.canonical_work_intr_ingress")
    relay.A4_VERIFIER_PREDICATE = "A4"
    relay.BILATERAL_PREDICATE = "BILATERAL"
    shared = types.ModuleType("workers.universal_intr_profiled_ingress")
    workers.canonical_work_intr_ingress = relay
    workers.universal_intr_profiled_ingress = shared
    modules = {"build_canonical_work_intr_request": builder,
               "serve_hil_intr_materialization_ingress": transport,
               "workers": workers, "workers.canonical_work_intr_ingress": relay,
               "workers.universal_intr_profiled_ingress": shared}
    spec = importlib.util.spec_from_file_location("review_runner", ROOT / "scripts/run_canonical_work_event_bootstrap.py")
    mod = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, modules):
        spec.loader.exec_module(mod)
    return mod


def wrapper():
    spec = importlib.util.spec_from_file_location(
        "review_wrapper", ROOT / "scripts/install_and_run_canonical_work_event_bootstrap.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


exact_runner = runner()
ExactResume = exact_runner.ExactResume
select_original = exact_runner.select_original


class ExactResumeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.runtime = Path(self.temp.name)
        self.path = self.runtime / "original-request.json"
        shutil.copyfile(ROOT / "tests/fixtures/canonical_work_exact_resume/request.json", self.path)
        self.payload = self.runtime / "intr-payloads/canonical-work" / (MID + ".json")
        self.payload.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / "tests/fixtures/canonical_work_exact_resume/payloads" / (MID + ".json"), self.payload)
        self.resume = ExactResume(self.path, MID, REQUEST_SHA, PAYLOAD_SHA)
        self.task = {"task_id": TASK, "correlation_id": TASK,
                     "coordination_state": "PROPOSED", "worker_claim": CLAIM}

    def select(self, **kwargs):
        return select_original(resume=kwargs.get("resume", self.resume),
                               runtime=self.runtime, task=kwargs.get("task", self.task))

    def test_filed_exact_bytes(self):
        path, raw, request = self.select()
        self.assertEqual(path, self.path)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), REQUEST_SHA)
        self.assertEqual(digest(self.payload), PAYLOAD_SHA)
        self.assertEqual(request["materialization_id"], MID)

    def test_raw_request_drift(self):
        self.path.write_bytes(self.path.read_bytes() + b" ")
        with self.assertRaisesRegex(SystemExit, "filed_raw_hash_mismatch"):
            self.select()

    def test_raw_payload_drift(self):
        self.payload.write_bytes(self.payload.read_bytes() + b" ")
        with self.assertRaisesRegex(SystemExit, "filed_raw_hash_mismatch"):
            self.select()

    def test_missing_payload(self):
        self.payload.unlink()
        with self.assertRaisesRegex(SystemExit, "file_missing_or_symlink"):
            self.select()

    def test_cross_task_rejected(self):
        with self.assertRaisesRegex(SystemExit, "task_binding_mismatch"):
            self.select(task={**self.task, "task_id": "OTHER"})

    def test_claim_appeared_rejected(self):
        with self.assertRaisesRegex(SystemExit, "current_claim_binding_mismatch"):
            self.select(task={**self.task, "worker_claim": {**CLAIM, "claim_ref": "OTHER"}})

    def test_state_drift_rejected(self):
        with self.assertRaisesRegex(SystemExit, "current_state_binding_mismatch"):
            self.select(task={**self.task, "coordination_state": "ACTIVE"})

    def test_prior_activity_rejected(self):
        for loc in ("intr-materialization", "receipts/sovereign-network/canonical-work-intr-ingress",
                    "receipts/sovereign-host/canonical-work-intr-materialization"):
            with self.subTest(loc=loc):
                path = self.runtime / loc / (MID + ".json")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("{}")  # Not an authentic receipt: still stops replay.
                with self.assertRaisesRegex(SystemExit, "prior_local_activity_requires_owner_reconciliation"):
                    self.select()
                path.unlink()

    def test_wrong_materialization_rejected(self):
        with self.assertRaisesRegex(SystemExit, "materialization_id_mismatch"):
            self.select(resume=ExactResume(self.path, "INTR-MAT-"+"a"*24, REQUEST_SHA, PAYLOAD_SHA))

    def test_wrong_payload_ref_rejected_even_if_rehashed(self):
        r = json.loads(self.path.read_bytes())
        r["payload_ref"] = "runtime://../escape"
        self.path.write_text(json.dumps(r))
        with self.assertRaisesRegex(SystemExit, "payload_ref_mismatch"):
            self.select(resume=ExactResume(self.path, MID, digest(self.path), PAYLOAD_SHA))

    def test_live_invocation_unbound_does_not_build_or_submit(self):
        mod = runner()
        with patch.object(mod, "run_builder") as build, patch.object(mod, "post_one") as submit:
            rc = mod.run(origin_verifier=None, emission_verifier=None,
                         argv=["--task-id", TASK, "--runtime-root", str(self.runtime)],
                         resume_exact=self.resume)
        self.assertEqual(rc, 2)
        build.assert_not_called()
        submit.assert_not_called()

    def test_runner_exact_byte_forwarding_refusal_no_builder_or_projection(self):
        mod = runner()
        # BOUND is an isolated stub only. Submit is deliberately refused.
        provenance = {"state": "BOUND", "transport_origin": "TVC_RELAY_EGRESS"}
        with patch.object(mod, "resolve_transport_provenance", return_value=provenance), \
             patch.object(mod, "require_shared_route"), \
             patch.object(mod, "validate_target_task", return_value=self.task), \
             patch.object(mod, "run_builder") as build, \
             patch.object(mod, "post_one", side_effect=SystemExit("fixture refusal")) as submit, \
             patch.object(mod, "persist_registry") as persist, \
             patch.object(mod, "invoke_immediate_successor") as next_step:
            with self.assertRaisesRegex(SystemExit, "fixture refusal"):
                mod.run(origin_verifier=None, emission_verifier=None,
                        argv=["--task-id", TASK, "--runtime-root", str(self.runtime)],
                        resume_exact=self.resume)
        build.assert_not_called()
        persist.assert_not_called()
        next_step.assert_not_called()
        self.assertEqual(submit.call_args.kwargs["request_raw"], self.path.read_bytes())

    def test_wrapper_prior_activity_refuses_before_refresh_or_install(self):
        mod = wrapper()
        native = runner()
        queue = self.runtime / "intr-materialization" / (MID + ".json")
        queue.parent.mkdir()
        queue.write_text("{}")
        with patch.object(mod, "load_bootstrap", return_value=native), \
             patch.object(native, "resolve_transport_provenance", return_value={"state": "BOUND"}), \
             patch.object(native, "validate_target_task", return_value=self.task), \
             patch.object(mod, "refresh_registry_projection_from_shard") as refresh, \
             patch.object(mod, "run") as install, patch.object(native, "run") as delegate:
            with self.assertRaisesRegex(SystemExit, "prior_local_activity_requires_owner_reconciliation"):
                mod.run_with_materializer(origin_verifier=None, emission_verifier=None,
                    argv=["--task-id", TASK, "--runtime-root", str(self.runtime)],
                    resume_exact=self.resume)
        refresh.assert_not_called()
        install.assert_not_called()
        delegate.assert_not_called()

    def test_wrapper_forwards_exact_resume_after_checks_without_convergence_on_refusal(self):
        mod = wrapper()
        native = runner()
        evidence = self.runtime / "fixture-evidence.json"
        evidence.write_text("{}")
        with patch.object(mod, "load_bootstrap", return_value=native), \
             patch.object(native, "resolve_transport_provenance", return_value={"state": "BOUND"}), \
             patch.object(native, "validate_target_task", return_value=self.task), \
             patch.object(mod, "refresh_registry_projection_from_shard", return_value={}), \
             patch.object(mod, "collision_preflight", return_value={}) as checkin, \
             patch.object(mod, "sha256", return_value="fixture"), \
             patch.object(mod, "run") as install, \
             patch.object(native, "run", return_value=2) as delegate, \
             patch.object(mod, "run_global_convergence_if_applicable") as convergence:
            rc = mod.run_with_materializer(origin_verifier=None, emission_verifier=None,
                    argv=["--task-id", TASK, "--runtime-root", str(self.runtime),
                          "--tvc-relay-authorization", str(evidence)],
                    resume_exact=self.resume)
        self.assertEqual(rc, 2)
        self.assertIs(delegate.call_args.kwargs["resume_exact"], self.resume)
        checkin.assert_called_once()
        self.assertEqual(install.call_count, 2)
        convergence.assert_not_called()

    def test_wrong_task_stops_before_projection_and_activation_is_not_a_grant(self):
        mod = runner()
        req = json.loads(self.path.read_text())
        ingress = self.runtime / "receipts/sovereign-network/canonical-work-intr-ingress" / (MID + ".json")
        consumed = self.runtime / "receipts/sovereign-host/canonical-work-intr-materialization" / (MID + ".json")
        common = {key: req[key] for key in ("materialization_id", "request_hash", "payload_hash", "operation_id")}
        common.update(credential_authority="TV/TVC", claim_or_fence_minted=False)
        admitted = dict(common, schema=mod.INGRESS_SCHEMA, state="INGRESS_ADMITTED")
        projected = dict(common, schema=mod.CONSUMPTION_SCHEMA, task_id="unrelated", correlation_id=TASK,
                         ingress_receipt_ref=str(ingress), state="INGRESS_BOUND_COORDINATION_PROJECTED",
                         runtime_execution_attempted=False, authority_effect="NONE_COORDINATION_PROJECTION_ONLY")
        for path in (ingress, consumed):
            path.parent.mkdir(parents=True)
        ingress.write_text(json.dumps(admitted))
        consumed.write_text(json.dumps(projected))
        argv = ["--task-id", TASK, "--runtime-root", str(self.runtime)]
        with (patch.object(mod, "resolve_transport_provenance", return_value={"state": "BOUND"}),
              patch.object(mod, "require_shared_route"),
              patch.object(mod, "validate_target_task", return_value=self.task),
              patch.object(mod, "run_builder", return_value=self.path),
              patch.object(mod, "post_one", return_value=admitted),
              patch.object(mod, "persist_registry", return_value=self.path) as persist,
              patch.object(mod, "invoke_immediate_successor",
                           return_value={"result": {"workers_activated": 1}}) as successor):
            with self.assertRaisesRegex(SystemExit, "consumption_binding_mismatch:task_id"):
                mod.run(origin_verifier=None, argv=argv)
            persist.assert_not_called()
            successor.assert_not_called()
            consumed.write_text(json.dumps(dict(projected, task_id=TASK)))
            self.assertEqual(mod.run(origin_verifier=None, argv=argv), 0)
            successor.assert_called_once()
            evidence = json.loads((consumed.parent.parent / "canonical-work-event-bootstrap.latest.json").read_text())
            self.assertIs(evidence["workercoordinator_claim_or_fence_observed"], False)

    def test_bootstrap_keeps_existing_allocator_shard_in_sync(self):
        task = dict(self.task, runtime_refs={}, existing_evidence_refs=[])
        data = self.runtime / "data"
        data.mkdir()
        registry = data / "canonical-task-registry.json"
        shards = data / "canonical-task-records"
        shards.mkdir()
        shard = shards / (TASK + ".json")
        registry.write_text(json.dumps({"generation": 7, "tasks": [task]}))
        before = registry.read_bytes()
        request = json.loads(self.path.read_text())
        keys = ("materialization_id", "request_hash", "payload_hash", "operation_id")
        common = {key: request[key] for key in keys}
        common.update(credential_authority="TV/TVC", claim_or_fence_minted=False)
        ingress = self.runtime / "in.json"
        consumed = self.runtime / "out.json"
        ingress.write_text(json.dumps(dict(common, schema=exact_runner.INGRESS_SCHEMA,
                                          state="INGRESS_ADMITTED", authority_effect="INGRESS_TRANSITION_ONLY",
                                          github_token_runtime_authority="NONE")))
        consumed.write_text(json.dumps(dict(common, schema=exact_runner.CONSUMPTION_SCHEMA,
                                            state="INGRESS_BOUND_COORDINATION_PROJECTED",
                                            task_id=TASK, correlation_id=TASK, ingress_receipt_ref=str(ingress))))

        def persist():
            return exact_runner.persist_registry(task_id=TASK, registry=registry, registry_shards=shards,
                                                 ingress_path=ingress, consumption_path=consumed)

        shard.write_text(json.dumps({"task_id": TASK}))
        self.assertIsNone(exact_runner.allocator_pair(TASK, registry, shards))
        catalog = self.runtime / "tasks"
        catalog.mkdir()
        (catalog / "TASK-2099-0001.json").write_text(json.dumps({
            "canonical_task_record": "data/canonical-task-records/" + TASK + ".json"}))
        shard.write_text(json.dumps(task))
        self.assertEqual(persist(), registry)
        result = json.loads(registry.read_text())
        self.assertEqual(result["generation"], 8)
        self.assertEqual(result["tasks"], [json.loads(shard.read_text())])
        self.assertEqual(result["tasks"][0]["coordination_state"], "INGRESS_ADMITTED")
        self.assertEqual(result["tasks"][0]["worker_claim"], CLAIM)
        registry.write_bytes(before)
        drift = shard.read_bytes()
        with self.assertRaisesRegex(SystemExit, "pre_ingress_shard_diverged"):
            persist()
        self.assertEqual(registry.read_bytes(), before)
        self.assertEqual(shard.read_bytes(), drift)

    def test_held_raw_bytes_are_not_reread(self):
        mod = runner()
        path, raw, req = self.select()
        path.write_bytes(b"drift")
        captured = []
        def refuse(**kwargs):
            captured.append(kwargs["body"])
            raise SystemExit("fixture refusal")
        provenance = {"state": "BOUND", "transport_origin": "TVC_RELAY_EGRESS",
                      "authorization_id": "fixture-not-authority", "origin_organization": "fixture",
                      "origin_attestation": {}, "origin_verifier": None, "emission_verifier": None}
        mod.relay_ingress.ORIGIN_ORGANIZATION_HEADER = "X-Origin"
        mod.relay_ingress.ORIGIN_ATTESTATION_HEADER = "X-Attestation"
        with self.assertRaisesRegex(SystemExit, "fixture refusal"):
            mod.post_one(runtime=self.runtime, request_path=path, request_raw=raw,
                         provenance=provenance, admit=refuse)
        self.assertEqual(captured, [raw])


class ConsumptionBoundaryTests(unittest.TestCase):
    def test_persisted_pair_binds_exact_resume_before_projection(self):
        with tempfile.TemporaryDirectory() as tmp:
            request = json.loads((ROOT / "tests/fixtures/canonical_work_exact_resume/request.json").read_text())
            task = {"task_id": TASK, "correlation_id": TASK}
            ingress = Path(tmp) / "ingress.json"
            consumption = Path(tmp) / "consumption.json"
            fields = ("materialization_id", "request_hash", "payload_hash", "operation_id")
            common = {key: request[key] for key in fields}
            common.update(credential_authority="TV/TVC", claim_or_fence_minted=False)
            admitted = dict(common, schema=exact_runner.INGRESS_SCHEMA, state="INGRESS_ADMITTED")
            projected = dict(common, **task, schema=exact_runner.CONSUMPTION_SCHEMA,
                             state="INGRESS_BOUND_COORDINATION_PROJECTED", ingress_receipt_ref=str(ingress),
                             runtime_execution_attempted=False, authority_effect="NONE_COORDINATION_PROJECTION_ONLY")

            def check(first, second):
                ingress.write_text(json.dumps(first))
                consumption.write_text(json.dumps(second))
                exact_runner.require_bound_consumption(task=task, request=request, ingress_path=ingress,
                                                       consumption_path=consumption)

            check(admitted, projected)
            for key in projected:
                with self.subTest(consumption=key), self.assertRaises(SystemExit):
                    check(admitted, dict(projected, **{key: "different"}))
            for key in admitted:
                with self.subTest(ingress=key), self.assertRaises(SystemExit):
                    check(dict(admitted, **{key: "different"}), projected)

    def test_concurrent_publication_keeps_one_complete_receipt(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        import runpy
        carrier = types.ModuleType("heartbeat_runtime.intr_carrier_profile")
        carrier.validate_carrier_binding = None
        with patch.dict(sys.modules, {carrier.__name__: carrier}):
            publish = runpy.run_path(str(ROOT / "scripts/consume_canonical_work_intr_materialization_request.py"))["publish_receipt"]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "receipt.json"
            barrier = Barrier(8)

            def writer(i):
                barrier.wait(timeout=10)
                try:
                    publish(path, json.dumps({"id": i}))
                    return i
                except ValueError as exc:
                    if str(exc) != "write_once_collision":
                        raise
                    return None

            with ThreadPoolExecutor(max_workers=8) as pool:
                winners = [i for i in pool.map(writer, range(8)) if i is not None]
            self.assertEqual(winners, [json.loads(path.read_text())["id"]])
            publish(path, path.read_text())
            self.assertEqual(list(Path(tmp).iterdir()), [path])
            latest = Path(tmp) / "latest.json"
            publish(latest, path.read_text(), latest=True)
            publish(latest, '{"id": 10}', latest=True)
            self.assertEqual(json.loads(latest.read_text()), {"id": 10})
            self.assertEqual(json.loads(path.read_text()), {"id": winners[0]})


if __name__ == "__main__":
    unittest.main()
