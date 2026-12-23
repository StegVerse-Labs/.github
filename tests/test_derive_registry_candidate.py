"""Exercise the real CLI against pinned temporary predecessors, without touching its files."""
import copy
import hashlib
import shutil
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts/derive_registry_candidate.py"
REGISTRY = ROOT / "data/canonical-task-registry.json"
REQUEST = ROOT / "control/canonical-task-registration-requests/lane-reseat-v1-1-review-001.json"


# Original G428 legacy cohort. Later registrations cannot change membership.
COHORT = {
    "anchor-chain-assessment-001.json": "f02858c63c325c33b62bcd251630cf1df10e284f049889405f993b668b59a39c",
    "anchor-service-001.json": "472d65b567738b883835562474c3b265d7c08dc48be25942de9a9098d81e8737",
    "cc-a-carriage-three-positions-001.json": "b2f3b772a223d4e2ac7e8b86f29d2526315dc7317d423c6bd21c7f9a5de08d3d",
    "conversions-determinations-2026-12-10-001.json": "8f7adba20f6320a07ebf8dc9bd0435d5e3f9050a508c039f79aac552ef071dc0",
    "d9p1-cleared-lane-list-001.json": "a32edce7c40792579e4eff55369875752719547f077d97384e322eb4586aa934",
    "filing2-spec-review-001.json": "81eec7d00d93104ff31c975285ed5c83d5c66ba266c88434025940259b506564",
    "fleet-census-and-workspace-offload-001.json": "1464e69b310d8391146760f7735072524c611a22640a40a9b6174aee39532042",
    "hil-receiver-census-001.json": "d31bf46df7e8c7e7fbaff7cceec6a05c8242d4615993a482ff631e28150b0c21",
    "hub-output-privacy-verify-001.json": "9b7dce26ea4fd8037463836d4c80f95c1e0c3f6435b3f9f34083b998a2e459ea",
    "intake-filings-review-001.json": "b69b251d201c032fc3e0e25d027277e045e6832b361f626e3e2d4da05d6355ab",
    "lane-artwork-background-and-avatar-001-gen02.json": "fae039197d96cf3f764fdd60dd0d9f0ea2d44b57ecf447e69fc8bbb163358467",
    "lane-artwork-background-and-avatar-001.json": "9ad9ac603985dc9485cf66991e69e078ddce818b718cc863964a35f1ffb2b309",
    "lane-grade-strategy-001.json": "38c59b77f28fd90ffac58e89b7977b038a9183ca3dcadf03d5cd19018a5ba8b6",
    "lane-selection-weights-001.json": "ba94b2bd7a5ab3c1d437307b80ed8aad861cbfdbde573c0074e9c25e44dd539a",
    "lane-session-amendment-07-001.json": "3fb999ee3f64cf93ebd873de7cc495a16450d614b10dd30b2501a76024f1132b",
    "lane-wallets-usdc-usdt-001.json": "5551181240375fb7302d240102b342d12f59f3ce44913e0331fd549ee1d725d6",
    "m12-demonstration-001.json": "bd1c1e5d31e31297bdbfe5ce1198542cd46099a7c4cae34b14b4744639dcdb73",
    "mailed-spend-instrument-001.json": "5221a43954d0b70bbf2f64a908c63bb651a7086832601464937179005c580c94",
    "native-viewership-001.json": "2323c86aeac2d38501f63959078daa7e93671041da00a83b2b736dacac8d0268",
    "nonce-recurrence-tripwire-001.json": "7b082c6f0fc8f6eea77737e4b8a9b7173db423905bc49fd1456fd87eea16ed54",
    "pairing-rollover-workflow-placement-001.json": "bc4624825ccd8c6476c316988e203008fed4c4643d0ccf663fc5e2a0c8634305",
    "pat004-determination-001.json": "ad8e69d6ebfc1286200dc93297173222e1ec0e98da7cd25cf56a7c0a252e55fe",
    "pat004-review-round-002.json": "32391e1fdad8f8879397c7adf51ce2ba15168944cca78007581996f29a04fd63",
    "realestatekv-subdomain-and-record-001.json": "3dbc03910a43815217bd0504bac0cf5e9e5be8dacfda6b5714f36526a69a8a46",
    "registry-transition-001.json": "799e66213182b5cca0de08b06a18423003b0cd6a9d44bb54dc537fa489ded488",
    "return-to-lanes-001.json": "0664fedf4f04be4741b6f85afe32744625263db8b9b690a6874f10a7f26a956b",
    "revenue-first-external-crossing-001.json": "190e970f56bf972ea5d84931325ce004f01c4d25aa5fa3e61b3f823c085a690e",
    "revenue-paths-lane-builds-001.json": "956ecc7923af5e8fe4971b35d17a72017d66a4efa698656e720613a5debba8b4",
    "steggate-tester-restore-001.json": "04488f419c0f60322e921bb6ba885bbaa6a102435672d60c3c69df5ef0b6e136",
    "stegneuro-boundary-definitions-001.json": "04ca759f88860de7f0a96f49bdc119f6e101f0f0f4cb674e3315a606c9649159",
    "stripe-payment-links-eos-door-001.json": "38257fc39169a5490775164af5c3ea65173a4f2a63290d297d0af03ad74e4cc0",
    "sv011-gb1-local-model-standing-001.json": "507c33206270848a0b27ee0d8a364d5d261dd9d6a1ad1f70a4895599d83d537b",
    "sv011-gb2-source-generation-activation-001.json": "c2e0f82dca91ccec14dee630b75e16cc188b54ddd0a7a80fa887240d0e7569ab",
    "ws2-second-read-prerequisites-001.json": "60d2906460352291aaacae784f3ee3b478cd4cc038ea1dd2ff03450e4290c648"
}


def dump(obj):
    return (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode()


class CandidateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "out"
        self.src = self.root / "input.json"
        self.request = json.loads(REQUEST.read_bytes())

    def fixture(self, generation):
        # Reconstruct append-only historical inputs and fail on any pin drift.
        root = self.root / "fixture"
        for directory in ("scripts", "schemas", "data", REQUEST.parent.relative_to(ROOT)):
            (root / directory).mkdir(parents=True, exist_ok=True)
        for name in ("canonical_task_registration_transition", "check_registry_collision_checkin",
                     "cosv", "derive_registry_candidate", "evaluate_task_registry_collision_checkin",
                     "goal_scope_seal", "registration_parent_existence", "scope_seal_request_conformance",
                     "task_registry_checkin_event_history", "validate_task_registration_substrate_resolution"):
            shutil.copyfile(CLI.parent / (name + ".py"), root / "scripts" / (name + ".py"))
        for path in ("schemas/canonical-task-record.schema.json",
                     "schemas/canonical-task-registration-request.schema.json",
                     "data/task-registry-global-invariants.json",
                     "data/task-registry-general-checkin-caller-policy.json"):
            shutil.copyfile(ROOT / path, root / path)
        count, pin = {
            427: (224, "796c02d236065cc9c18a693eec5bd76e5b644ef1e55ba0976e4d45db4985c4a9"),
            428: (225, "234ed70831d6545495a21811a18ed138ae81f9ae09183363c5399ba814abb795"),
        }[generation]
        registry = json.loads(REGISTRY.read_bytes())
        registry.update(generation=generation, tasks=registry["tasks"][:count])
        raw = dump(registry)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), pin)
        (root / REGISTRY.relative_to(ROOT)).write_bytes(raw)
        self.cli = root / CLI.relative_to(ROOT)
        return root / REQUEST.parent.relative_to(ROOT)

    def run_cli(self, raw, *options, success=False):
        self.src.write_bytes(raw)
        before = REGISTRY.read_bytes()
        p = subprocess.run([sys.executable, "-B", str(getattr(self, "cli", CLI)), "--request", str(self.src),
                            "--out", str(self.out), *options], capture_output=True)
        self.assertEqual(self.src.read_bytes(), raw)
        self.assertEqual(REGISTRY.read_bytes(), before)
        self.assertEqual(p.returncode, 0 if success else 1, p.stderr)
        result = json.loads(p.stdout if success else p.stderr)
        self.assertEqual(result["disposition"], "ALLOW" if success else "FAIL_CLOSED")
        return result

    def test_g428(self):
        sys.path.insert(0, str(CLI.parent))
        try:
            import derive_registry_candidate as tool
        finally:
            sys.path.pop(0)
        specimen = REQUEST.with_name("suite-gen-automation-and-failed-actions-001.json")
        self.assertEqual(tool.check_digest(json.loads(specimen.read_bytes())),
                         "sha256:0ce8d80a8145f6a8bc902ee378ebe0ea2f5beb43190706a8c5da18de0b686d95")
        folder = self.fixture(428)
        for name, pin in COHORT.items():
            raw = REQUEST.with_name(name).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), pin, name)
            (folder / name).write_bytes(raw)
        before = {p: p.read_bytes() for p in folder.glob("*.json")}
        original = REGISTRY.read_bytes()
        rows = json.loads(subprocess.check_output(
            [sys.executable, "-B", str(self.cli), "--dry-run", "--legacy-only"]))["rows"]
        self.assertEqual(len(rows), 34)
        self.assertEqual({r["derived_row"]["task_id"] for r in rows if r["outcome"] == "ALLOW"}, {
            "ANCHOR-CHAIN-ASSESSMENT-001", "CONVERSIONS-DETERMINATIONS-2026-12-10-001",
            "FILING2-SPEC-REVIEW-001", "LANE-SESSION-AMENDMENT-07-001", "M12-DEMONSTRATION-001",
            "PAIRING-ROLLOVER-WORKFLOW-PLACEMENT-001", "STEGNEURO-BOUNDARY-DEFINITIONS-001",
            "STRIPE-PAYMENT-LINKS-EOS-DOOR-001"})
        self.assertEqual(sum(r["outcome"] == "ALLOW" for r in rows), 8)
        self.assertEqual(before, {p: p.read_bytes() for p in folder.glob("*.json")})
        self.assertEqual(original, REGISTRY.read_bytes())

    def test_legacy_only_reports_nested_seal(self):
        folder = self.fixture(428)
        base = json.loads(REQUEST.with_name("anchor-service-001.json").read_bytes())
        seal = base.pop("sealed_scope")
        nested = copy.deepcopy(base)
        nested.update(task_id="NESTED-SEAL-SPECIMEN-001")
        nested["record"]["sealed_scope"] = copy.deepcopy(seal)
        both = copy.deepcopy(nested)
        both.update(task_id="BOTH-SEAL-SPECIMEN-001", sealed_scope=copy.deepcopy(seal))
        broken = copy.deepcopy(nested)
        broken["task_id"] = "NESTED-BROKEN-SPECIMEN-001"
        broken["record"]["sealed_scope"]["scope_digest"] = "broken"
        unsealed = copy.deepcopy(base)
        unsealed["task_id"] = "UNSEALED-SPECIMEN-001"
        for name, obj in (("a-nested.json", nested), ("b-both.json", both),
                          ("c-broken.json", broken), ("d-unsealed.json", unsealed)):
            (folder / name).write_bytes(dump(obj))
        before = {p: p.read_bytes() for p in folder.glob("*.json")}
        original = REGISTRY.read_bytes()
        rows = {r["request"]: r for r in json.loads(subprocess.check_output(
            [sys.executable, "-B", str(self.cli), "--dry-run", "--legacy-only"]))["rows"]}
        self.assertEqual(set(rows), {"a-nested.json", "b-both.json", "c-broken.json"})
        self.assertEqual(rows["a-nested.json"]["outcome"], "SEAL_LOCATION_NOT_IN_REPAIR_DOMAIN:NESTED")
        self.assertEqual(rows["b-both.json"]["outcome"], "SEAL_LOCATION_NOT_IN_REPAIR_DOMAIN:BOTH")
        self.assertTrue(rows["a-nested.json"]["nested_scope_digest_recomputes"])
        self.assertFalse(rows["c-broken.json"]["nested_scope_digest_recomputes"])
        for row in rows.values():
            self.assertEqual(row["repairs"], [])
            self.assertNotIn("derived_row", row)
        self.assertEqual(before, {p: p.read_bytes() for p in folder.glob("*.json")})
        self.assertEqual(original, REGISTRY.read_bytes())

    def test_legacy_only_reports_malformed_root_seal(self):
        folder = self.fixture(428)
        base = json.loads(REQUEST.with_name("anchor-service-001.json").read_bytes())
        seal = base["sealed_scope"]
        shapes = {"false": False, "list": [], "string": "seal", "zero": 0,
                  "schema-list": dict(seal, schema=[]), "schema-dict": dict(seal, schema={}),
                  "schema-int": dict(seal, schema=1)}
        for label, value in shapes.items():
            obj = copy.deepcopy(base)
            obj.update(task_id=f"MALFORMED-{label.upper()}-001", sealed_scope=value)
            (folder / f"m-{label}.json").write_bytes(dump(obj))
        both = copy.deepcopy(base)
        both.update(task_id="BOTH-MALFORMED-ROOT-001", sealed_scope=0)
        both["record"]["sealed_scope"] = copy.deepcopy(seal)
        (folder / "n-both.json").write_bytes(dump(both))
        registered = copy.deepcopy(base)
        fixture_registry = json.loads((folder.parents[1] / "data/canonical-task-registry.json").read_bytes())
        registered.update(task_id=fixture_registry["tasks"][0]["task_id"], sealed_scope=0)
        registered["record"]["sealed_scope"] = copy.deepcopy(seal)
        (folder / "o-registered.json").write_bytes(dump(registered))
        before = {p: p.read_bytes() for p in folder.glob("*.json")}
        original = REGISTRY.read_bytes()
        rows = {r["request"]: r for r in json.loads(subprocess.check_output(
            [sys.executable, "-B", str(self.cli), "--dry-run", "--legacy-only"]))["rows"]}
        self.assertEqual(set(rows), {f"m-{label}.json" for label in shapes} | {"n-both.json"})
        for label in shapes:
            row = rows[f"m-{label}.json"]
            self.assertEqual(row["outcome"], "SEAL_MALFORMED_NOT_IN_REPAIR_DOMAIN", label)
            self.assertEqual(row["repairs"], [])
            self.assertNotIn("derived_row", row)
        self.assertEqual(rows["n-both.json"]["outcome"], "SEAL_LOCATION_NOT_IN_REPAIR_DOMAIN:BOTH")
        self.assertTrue(rows["n-both.json"]["nested_scope_digest_recomputes"])
        self.assertEqual(before, {p: p.read_bytes() for p in folder.glob("*.json")})
        self.assertEqual(original, REGISTRY.read_bytes())

    def test_duplicate(self):
        self.run_cli(b'{"a":1,"a":2}')
        self.assertFalse(self.out.exists())

    def test_output_reuse(self):
        self.out.mkdir()
        self.run_cli(REQUEST.read_bytes())
        self.assertEqual(list(self.out.iterdir()), [])

    def test_bad_digest_and_unknown_schema(self):
        for key, value in (("scope_digest", "broken"), ("schema", "unknown")):
            obj = copy.deepcopy(self.request)
            obj["sealed_scope"]["schema"] = "stegverse.dualscope-seal/v1"
            obj["sealed_scope"][key] = value
            self.run_cli(json.dumps(obj).encode(), "--repair-legacy")
            self.assertFalse(self.out.exists())

    def test_stale(self):
        self.request["observed_registry_generation"] = 1
        args = ["--repair-legacy"] if self.request["sealed_scope"]["schema"] != "stegverse.goal-scope-seal/v1" else []
        result = self.run_cli(json.dumps(self.request).encode(), *args)
        self.assertEqual(result["failure_code"], "REGISTRY_GENERATION_NOT_OBSERVED_TIP")
        self.assertFalse(self.out.exists())

    def test_replay(self):
        self.fixture(427)
        # Undo the five mechanical #3573 edits, then check the original blob.
        r = self.request
        r["record"].update(parent_task_id=r["task_id"], authority_model="NONE_REGISTRATION_ONLY",
                           completion={"predicate": "LANE_RESEAT_V1_1_REVIEW_DISCHARGED_OR_NONALLOW"},
                           worker_claim=None)
        r["sealed_scope"]["schema"] = "stegverse.dual-scope-seal/v1"
        raw = dump(r)
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "a6cdccc34edcda06c7c2ef2fd5f9669a293c77db4923254c5e76e2c5d8114505")
        self.run_cli(raw)
        self.assertFalse(self.out.exists())
        result = self.run_cli(raw, "--repair-legacy", success=True)
        self.assertEqual(result, json.loads((self.out / "receipt.json").read_bytes()))
        files = result["verify"]["derived_files"]
        self.assertEqual(len(files), 5)
        self.assertEqual(files["data/canonical-task-registry.json"],
                         "sha256:234ed70831d6545495a21811a18ed138ae81f9ae09183363c5399ba814abb795")
        self.out = self.root / "second"
        again = self.run_cli((self.root / "out/request.json").read_bytes(), success=True)
        self.assertEqual(files, again["verify"]["derived_files"])


if __name__ == "__main__":
    unittest.main()
