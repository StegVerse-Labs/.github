"""Exercise the real CLI against a supplied G427 tree, without touching its files."""
import copy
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


class CandidateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "out"
        self.src = self.root / "input.json"
        self.request = json.loads(REQUEST.read_bytes())

    def run_cli(self, raw, *options, success=False):
        self.src.write_bytes(raw)
        before = REGISTRY.read_bytes()
        p = subprocess.run([sys.executable, "-B", str(CLI), "--request", str(self.src),
                            "--out", str(self.out), *options], capture_output=True)
        self.assertEqual(self.src.read_bytes(), raw)
        self.assertEqual(REGISTRY.read_bytes(), before)
        self.assertEqual(p.returncode, 0 if success else 1, p.stderr)
        result = json.loads(p.stdout if success else p.stderr)
        self.assertEqual(result["disposition"], "ALLOW" if success else "FAIL_CLOSED")
        return result

    @unittest.skipUnless(json.loads(REGISTRY.read_bytes())["generation"] == 428,
                         "frozen G428 survey")
    def test_g428(self):
        sys.path.insert(0, str(CLI.parent))
        try:
            import derive_registry_candidate as tool
        finally:
            sys.path.pop(0)
        specimen = REQUEST.with_name("suite-gen-automation-and-failed-actions-001.json")
        self.assertEqual(tool.check_digest(json.loads(specimen.read_bytes())),
                         "sha256:0ce8d80a8145f6a8bc902ee378ebe0ea2f5beb43190706a8c5da18de0b686d95")
        before = {p: p.read_bytes() for p in REQUEST.parent.glob("*.json")}
        original = REGISTRY.read_bytes()
        rows = tool.survey(legacy_only=True)["rows"]
        self.assertEqual(len(rows), 34)
        self.assertEqual({r["derived_row"]["task_id"] for r in rows if r["outcome"] == "ALLOW"}, {
            "ANCHOR-CHAIN-ASSESSMENT-001", "CONVERSIONS-DETERMINATIONS-2026-12-10-001",
            "FILING2-SPEC-REVIEW-001", "LANE-SESSION-AMENDMENT-07-001", "M12-DEMONSTRATION-001",
            "PAIRING-ROLLOVER-WORKFLOW-PLACEMENT-001", "STEGNEURO-BOUNDARY-DEFINITIONS-001",
            "STRIPE-PAYMENT-LINKS-EOS-DOOR-001"})
        self.assertEqual(sum(r["outcome"] == "ALLOW" for r in rows), 8)
        self.assertEqual(before, {p: p.read_bytes() for p in REQUEST.parent.glob("*.json")})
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

    @unittest.skipUnless(json.loads(REGISTRY.read_bytes())["generation"] == 427,
                         "historical replay requires the G427 predecessor (see handoff)")
    def test_replay(self):
        self.run_cli(REQUEST.read_bytes())
        self.assertFalse(self.out.exists())
        result = self.run_cli(REQUEST.read_bytes(), "--repair-legacy", success=True)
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
