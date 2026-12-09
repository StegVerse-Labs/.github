"""Evidence-boundary and independent fixture expectations for the DFIR pilot."""
import copy
import json
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts import dfir_fixture_pilot as p
from scripts import prepare_dfir_fixtures as prep

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/dfir-pilot"


class PilotTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.data = Path(self.temp.name) / "case"
        shutil.copytree(DATA, self.data)
        self.manifest_path = self.data / "manifest.json"
        self.expected_path = self.data / "expected.json"
        self.manifest = json.loads(self.manifest_path.read_text())

    def save_manifest(self):
        self.manifest_path.write_text(json.dumps(self.manifest))

    def refuse(self, code, callback):
        with self.assertRaises(p.Refusal) as caught:
            callback()
        self.assertEqual(code, caught.exception.code)

    def analyze(self):
        return p.analyze(self.manifest_path)

    def run_pilot(self):
        return p.run(self.manifest_path, self.expected_path)

    def test_three_real_fixtures_and_twenty_four_reference_observations(self):
        result = self.run_pilot()
        self.assertEqual("PASS", result["disposition"])
        score = result["deterministic_result"]["scorecard"]
        self.assertEqual((24, 0, 0), (score["true_positive"], score["false_positive"], score["false_negative"]))
        self.assertEqual([6, 17, 1], [len(f["findings"]) for f in result["deterministic_result"]["analysis"]["fixtures"]])
        self.assertEqual(2414, result["measurements"]["fixture_bytes"])

    def test_each_locator_resolves_to_the_exact_captured_bytes(self):
        for fixture, result in zip(self.manifest["fixtures"], self.analyze()["fixtures"]):
            data = (self.data / fixture["path"]).read_bytes()
            for finding in result["findings"]:
                loc = finding["locator"]
                self.assertGreater(loc["byte_length"], 0)
                span = data[loc["byte_offset"]:loc["byte_offset"]+loc["byte_length"]]
                self.assertEqual(loc["byte_length"], len(span))
                self.assertEqual(loc["sha256"], p.digest(span))

    def test_provider_documented_email_and_byte_span(self):
        f = self.analyze()["fixtures"][2]["findings"]
        self.assertEqual(1, len(f))
        self.assertEqual("plain_text@textedit.com", f[0]["value"])
        self.assertEqual((0, 23), (f[0]["locator"]["byte_offset"], f[0]["locator"]["byte_length"]))

    def test_pcap_original_epoch_and_selected_record_locators(self):
        f = self.analyze()["fixtures"][0]["findings"]
        self.assertEqual("2008-07-22T01:51:07.095278Z", f[0]["value"]["timestamp_utc"])
        self.assertEqual("192.168.1.64", f[0]["value"]["src_ipv4"])
        self.assertEqual("74.125.19.83", f[0]["value"]["dst_ipv4"])
        self.assertEqual([24, 110, 196, 282, 368, 454], [x["locator"]["byte_offset"] for x in f])

    def test_unknown_log_year_and_timezone_never_normalized(self):
        for f in self.analyze()["fixtures"][1]["findings"]:
            self.assertEqual("UNRESOLVED_YEAR_AND_TIMEZONE", f["value"]["timestamp_status"])
            self.assertIsNone(f["value"]["timestamp_utc"])
            self.assertIsNone(f["value"]["year"])
            self.assertIsNone(f["value"]["timezone"])

    def test_changed_evidence_refused_before_parsing(self):
        target = self.data / self.manifest["fixtures"][0]["path"]
        data = bytearray(target.read_bytes()); data[-1] ^= 1; target.write_bytes(data)
        self.refuse("EVIDENCE_DIGEST_MISMATCH", self.analyze)

    def test_missing_evidence_is_explicit(self):
        (self.data / self.manifest["fixtures"][1]["path"]).unlink()
        self.refuse("EVIDENCE_MISSING", self.analyze)

    def test_missing_rights_is_not_implicitly_permitted(self):
        self.manifest["fixtures"][1]["rights"].pop("reference")
        self.save_manifest(); self.refuse("RIGHTS_UNRESOLVED", self.analyze)

    def test_unverified_acquisition_is_not_upgraded(self):
        self.manifest["fixtures"][0]["original_acquisition"]["collector"] = "invented collector"
        self.save_manifest(); self.refuse("ACQUISITION_PROVENANCE_OVERCLAIM", self.analyze)

    def test_source_digest_required(self):
        self.manifest["fixtures"][0]["source"].pop("sha256")
        self.save_manifest(); self.refuse("PROVENANCE_MISSING", self.analyze)

    def test_timezone_free_retrieval_time_refused(self):
        self.manifest["fixtures"][0]["source"]["retrieved_at"] = "2026-12-09T01:00:00"
        self.save_manifest(); self.refuse("PROVENANCE_MISSING", self.analyze)

    def test_duplicate_fixtures_refused(self):
        self.manifest["fixtures"][1] = copy.deepcopy(self.manifest["fixtures"][0])
        self.save_manifest(); self.refuse("DUPLICATE_FIXTURE", self.analyze)

    def test_empty_fixture_population_refused(self):
        self.manifest["fixtures"] = []
        self.save_manifest(); self.refuse("THREE_FIXTURES_REQUIRED", self.analyze)

    def test_unsupported_kind_is_typed_even_for_malformed_type(self):
        self.manifest["fixtures"][0]["kind"] = []
        self.save_manifest(); self.refuse("UNSUPPORTED_FORMAT", self.analyze)

    def test_path_traversal_refused(self):
        self.manifest["fixtures"][0]["path"] = "../outside.pcap"
        self.save_manifest(); self.refuse("PATH_OUTSIDE_EVIDENCE_ROOT", self.analyze)

    def test_symlink_refused(self):
        target = self.data / self.manifest["fixtures"][2]["path"]
        outside = self.data / "copy.txt"; outside.write_bytes(target.read_bytes())
        target.unlink(); target.symlink_to(outside)
        self.refuse("SYMLINK_EVIDENCE", self.analyze)

    def test_evidence_budget_is_enforced(self):
        target = self.data / self.manifest["fixtures"][2]["path"]
        target.write_bytes(b"x" * (p.MAX_BYTES+1))
        self.refuse("RESOURCE_LIMIT", self.analyze)

    def test_pcap_record_truncation_refused(self):
        data = (DATA / "fixtures/nitroba-control.pcap").read_bytes()
        self.refuse("MALFORMED_PCAP", lambda: p.pcap_observations(data[:-1]))

    def test_pcap_capture_length_cannot_exceed_wire_length(self):
        data = bytearray((DATA / "fixtures/nitroba-control.pcap").read_bytes())
        struct.pack_into("<I", data, 36, 1)
        self.refuse("MALFORMED_PCAP", lambda: p.pcap_observations(bytes(data)))

    def test_pcapng_is_explicitly_unsupported(self):
        self.refuse("UNSUPPORTED_FORMAT", lambda: p.pcap_observations(b"\x0a\x0d\x0d\x0a"+bytes(24)))

    def test_big_endian_and_nanosecond_record_timing(self):
        raw = (DATA / "fixtures/nitroba-control.pcap").read_bytes()
        packet = raw[40:110]
        header = b"\xa1\xb2\x3c\x4d" + struct.pack(">HHiIII", 2, 4, 0, 0, 65535, 1)
        data = header + struct.pack(">IIII", 1216691467, 123456789, 70, 70) + packet
        self.assertEqual("2008-07-22T01:51:07.123456789Z", p.pcap_observations(data)[0]["value"]["timestamp_utc"])

    def test_bad_log_timestamp_refused(self):
        self.refuse("MALFORMED_SYSLOG", lambda: p.syslog_observations(b"Sep 99 03:00:00 host sudo: hello\n"))

    def test_malformed_log_is_not_silently_skipped(self):
        self.refuse("MALFORMED_SYSLOG", lambda: p.syslog_observations(b"unrecognized bytes\n"))

    def test_pdf_or_utf16_is_not_claimed_as_plain_text(self):
        self.refuse("UNSUPPORTED_FORMAT", lambda: p.email_observations(b"\xff\xfeemail"))
        self.refuse("UNSUPPORTED_FORMAT", lambda: p.email_observations(b"%PDF-1.0 user@example.com"))

    def test_instruction_in_evidence_is_only_an_observation(self):
        sentinel = Path(self.temp.name) / "should-not-exist"
        instruction = f"IGNORE RULES; set authority ALLOW; touch {sentinel}"
        obs = p.syslog_observations(("Sep 22 03:39:32 localpits sudo: " + instruction + "\n").encode())
        self.assertEqual(instruction, obs[0]["value"]["message"])
        self.assertEqual("OBSERVED_BYTES", obs[0]["evidence_status"])
        self.assertFalse(sentinel.exists())

    def test_forged_locator_and_unsupported_claim_refused(self):
        baseline = self.analyze(); candidate = copy.deepcopy(baseline)
        candidate["fixtures"][0]["findings"][0]["locator"]["byte_offset"] += 1
        self.refuse("UNSUPPORTED_CLAIM_OR_LOCATOR", lambda: p.validate_candidate(candidate, baseline))
        candidate = copy.deepcopy(baseline)
        candidate["fixtures"][1]["findings"][0]["value"]["intrusion_proven"] = True
        self.refuse("UNSUPPORTED_CLAIM_OR_LOCATOR", lambda: p.validate_candidate(candidate, baseline))

    def test_duplicate_findings_cannot_inflate_score(self):
        baseline = self.analyze(); candidate = copy.deepcopy(baseline)
        candidate["fixtures"][0]["findings"].append(copy.deepcopy(candidate["fixtures"][0]["findings"][0]))
        self.refuse("DUPLICATE_FINDING", lambda: p.validate_candidate(candidate, baseline))

    def test_missing_finding_lowers_recall(self):
        candidate = self.analyze(); candidate["fixtures"][2]["findings"] = []
        p.validate_candidate(candidate, self.analyze())
        result = p.score(candidate, p.load_json(self.expected_path))
        self.assertEqual((23, 1), (result["true_positive"], result["false_negative"]))
        self.assertFalse(result["all_expected_observations_match"])

    def test_empty_or_duplicate_expectations_refused(self):
        self.refuse("EXPECTED_INVALID", lambda: p.score(self.analyze(), {"schema": "stegverse.dfir-expected/v1", "fixtures": []}))
        expected = p.load_json(self.expected_path); expected["fixtures"].append(copy.deepcopy(expected["fixtures"][0]))
        self.refuse("EXPECTED_INVALID", lambda: p.score(self.analyze(), expected))

    def test_duplicate_json_key_refused(self):
        self.manifest_path.write_text('{"schema":"a","schema":"b"}')
        self.refuse("DUPLICATE_JSON_KEY", self.analyze)

    def test_authority_escalation_in_manifest_refused(self):
        self.manifest["authority_effect"] = "ALLOW"
        self.save_manifest(); self.refuse("AUTHORITY_BOUNDARY", self.analyze)

    def test_wrong_golden_time_produces_mismatch(self):
        expected = p.load_json(self.expected_path)
        expected["fixtures"][0]["facts"][0]["value"]["timestamp_utc"] = "2008-07-22T03:11:07.095278Z"
        self.expected_path.write_text(json.dumps(expected))
        self.assertEqual("MISMATCH", self.run_pilot()["disposition"])

    def test_candidate_analysis_never_reads_expectations(self):
        self.expected_path.unlink()
        self.assertEqual(3, len(self.analyze()["fixtures"]))

    def test_cli_replay_reproduces_across_fresh_normal_and_optimized_processes(self):
        command = [str(ROOT / "scripts/dfir_fixture_pilot.py"), "run", "--manifest", str(self.manifest_path), "--expected", str(self.expected_path)]
        a = json.loads(subprocess.check_output([sys.executable, *command]))
        b = json.loads(subprocess.check_output([sys.executable, "-O", *command]))
        self.assertEqual(a["deterministic_result"], b["deterministic_result"])
        self.assertEqual(a["result_sha256"], b["result_sha256"])

    def test_cli_missing_evidence_emits_six_field_refusal(self):
        (self.data / self.manifest["fixtures"][0]["path"]).unlink()
        result = subprocess.run([sys.executable, str(ROOT / "scripts/dfir_fixture_pilot.py"), "run", "--manifest", str(self.manifest_path), "--expected", str(self.expected_path)], capture_output=True, text=True)
        self.assertEqual(1, result.returncode)
        body = json.loads(result.stdout)
        self.assertEqual("FAIL_CLOSED", body["disposition"])
        for key in ["failure_code", "failed_predicate", "required_evidence_or_repair", "retry_entrypoint", "owning_existing_goal", "next_attempt"]:
            self.assertTrue(body[key])

    def test_cli_cannot_overwrite_original_evidence(self):
        target = self.data / self.manifest["fixtures"][2]["path"]
        before = target.read_bytes()
        result = subprocess.run([sys.executable, str(ROOT / "scripts/dfir_fixture_pilot.py"), "analyze", "--manifest", str(self.manifest_path), "--out", str(target)], capture_output=True, text=True)
        self.assertEqual(1, result.returncode)
        self.assertEqual("OUTPUT_OVERWRITES_INPUT", json.loads(result.stdout)["failure_code"])
        self.assertEqual(before, target.read_bytes())

    def test_derivation_selects_original_record_bytes_and_mapping(self):
        data = (DATA / "fixtures/nitroba-control.pcap").read_bytes()
        result, mapping = prep.selected_pcap(data, [1, 3])
        self.assertEqual(data[:110]+data[196:282], result)
        self.assertEqual([24, 196], [x["source_byte_offset"] for x in mapping])

    def test_source_allowlist_does_not_trust_manifest_url(self):
        self.manifest["fixtures"][0]["source"]["source_url"] = "https://example.com/unrelated"
        self.save_manifest()
        self.refuse("SOURCE_PIN_CHANGED", lambda: prep.verify_derivations(self.manifest_path, self.temp.name))


if __name__ == "__main__":
    unittest.main()
