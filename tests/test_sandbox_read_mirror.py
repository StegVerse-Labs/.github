"""Sandbox read mirror: verbatim bodies, manifest hashes, payload agreement, one snapshot. No network."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("sandbox_read_mirror", ROOT / "scripts/sandbox_read_mirror.py")
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)

BASE = "https://chamber.test/sandbox"
DATE = "Thu, 17 Dec 2026 22:40:00 GMT"


def matter(mid, state="OPEN", n=1):
    return json.dumps({"matter_id": mid, "state": state,
                       "positions": [{"seq": i} for i in range(n)]}).encode()


def fake_get(listed, bodies=None, docket_after=None):
    """listed: {id: (state, n)}; bodies overrides a matter's body; docket_after is the closing docket."""
    def docket_of(entries):
        return json.dumps({"matters": [{"matter_id": k, "state": s, "positions": n}
                                       for k, (s, n) in entries.items()]}).encode()
    first = docket_of(listed)
    reads = {"docket": 0}

    def get(url, timeout=30.0):
        if url == f"{BASE}/docket":
            reads["docket"] += 1
            if reads["docket"] > 1 and docket_after is not None:
                return docket_of(docket_after), DATE
            return first, DATE
        mid = url.rsplit("/", 1)[1]
        if bodies and mid in bodies:
            return bodies[mid], DATE
        s, n = listed[mid]
        return matter(mid, s, n), DATE
    return get


class SandboxReadMirrorTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def code(self, fn, *a, **k):
        with self.assertRaises(m.MirrorFailure) as cm:
            fn(*a, **k)
        return cm.exception.fields["failure_code"]

    def test_fetch_writes_verbatim_bodies_and_verify_matches(self):
        man = m.fetch(BASE, self.out, get=fake_get({"A-001": ("OPEN", 2), "B-002": ("DETERMINED", 1)}))
        self.assertEqual(man["matter_count"], 2)
        self.assertEqual(man["observed_at"], DATE)
        self.assertEqual(man["files"]["matters/B-002.json"]["response_date"], DATE)
        self.assertIn("Not chamber currency", man["grade"])
        self.assertEqual((self.out / "matters/B-002.json").read_bytes(), matter("B-002", "DETERMINED", 1))
        self.assertEqual(m.verify(self.out)["disposition"], "MATCH")

    def test_wrong_matter_id_is_refused(self):
        get = fake_get({"A-001": ("OPEN", 1)}, bodies={"A-001": matter("B-002")})
        self.assertEqual(self.code(m.fetch, BASE, self.out, get=get), "MATTER_BODY_WRONG_ID")

    def test_non_matter_200_is_refused(self):
        get = fake_get({"A-001": ("OPEN", 1)}, bodies={"A-001": b'{"error":"internal"}'})
        self.assertEqual(self.code(m.fetch, BASE, self.out, get=get), "MATTER_BODY_NOT_A_MATTER")
        get = fake_get({"A-001": ("OPEN", 1)}, bodies={"A-001": b"<html>502</html>"})
        self.assertEqual(self.code(m.fetch, BASE, self.out, get=get), "MATTER_BODY_NOT_A_MATTER")

    def test_state_or_position_drift_against_docket_is_refused(self):
        get = fake_get({"A-001": ("OPEN", 1)}, bodies={"A-001": matter("A-001", "DETERMINED", 1)})
        self.assertEqual(self.code(m.fetch, BASE, self.out, get=get), "MATTER_DOCKET_DRIFT")
        get = fake_get({"A-001": ("OPEN", 1)}, bodies={"A-001": matter("A-001", "OPEN", 2)})
        self.assertEqual(self.code(m.fetch, BASE, self.out, get=get), "MATTER_DOCKET_DRIFT")

    def test_docket_change_during_fetch_is_a_mixed_snapshot(self):
        get = fake_get({"A-001": ("OPEN", 1)}, docket_after={"A-001": ("OPEN", 2)})
        self.assertEqual(self.code(m.fetch, BASE, self.out, get=get), "MIXED_SNAPSHOT")
        self.assertFalse((self.out / "MIRROR_MANIFEST.json").exists())

    def test_edited_body_is_refused(self):
        m.fetch(BASE, self.out, get=fake_get({"A-001": ("OPEN", 1)}))
        (self.out / "matters/A-001.json").write_bytes(b'{"edited":true}')
        self.assertEqual(self.code(m.verify, self.out), "MIRROR_FILE_DIVERGES")

    def test_stale_matter_is_removed_on_refetch(self):
        m.fetch(BASE, self.out, get=fake_get({"A-001": ("OPEN", 1), "OLD-001": ("OPEN", 1)}))
        m.fetch(BASE, self.out, get=fake_get({"A-001": ("OPEN", 1)}))
        self.assertFalse((self.out / "matters/OLD-001.json").exists())
        self.assertEqual(m.verify(self.out)["matter_count"], 1)

    def test_extra_file_on_disk_is_refused(self):
        m.fetch(BASE, self.out, get=fake_get({"A-001": ("OPEN", 1)}))
        (self.out / "matters/STRAY-001.json").write_bytes(b"{}")
        self.assertEqual(self.code(m.verify, self.out), "MIRROR_MATTER_SET_DIVERGES")

    def test_unsafe_matter_id_is_refused_before_any_matter_read(self):
        self.assertEqual(self.code(m.fetch, BASE, self.out, get=fake_get({"../x": ("OPEN", 1)})),
                         "MATTER_ID_UNSAFE")

    def test_docket_dropped_from_manifest_is_refused(self):
        m.fetch(BASE, self.out, get=fake_get({"A-001": ("OPEN", 1)}))
        mp = self.out / "MIRROR_MANIFEST.json"
        man = json.loads(mp.read_text())
        del man["files"]["docket.json"]
        mp.write_text(json.dumps(man))
        d = json.loads((self.out / "docket.json").read_bytes())
        d["opened_by"] = "edited"  # ids, state and counts unchanged
        (self.out / "docket.json").write_text(json.dumps(d))
        self.assertEqual(self.code(m.verify, self.out), "MIRROR_DOCKET_NOT_COVERED")

    def test_malformed_manifest_is_six_field(self):
        m.fetch(BASE, self.out, get=fake_get({"A-001": ("OPEN", 1)}))
        (self.out / "MIRROR_MANIFEST.json").write_text("{bad")
        self.assertEqual(self.code(m.verify, self.out), "MIRROR_MANIFEST_MALFORMED")
        (self.out / "MIRROR_MANIFEST.json").write_text(json.dumps({"schema": "other", "files": {}}))
        self.assertEqual(self.code(m.verify, self.out), "MIRROR_MANIFEST_MALFORMED")

    def test_manifest_with_extra_key_is_refused(self):
        m.fetch(BASE, self.out, get=fake_get({"A-001": ("OPEN", 1)}))
        mp = self.out / "MIRROR_MANIFEST.json"
        man = json.loads(mp.read_text())
        man["files"]["notes.txt"] = {"bytes": 0, "sha256": "0" * 64}
        mp.write_text(json.dumps(man))
        self.assertEqual(self.code(m.verify, self.out), "MIRROR_MANIFEST_COVERAGE")

    # SANDBOX_MIRROR_DOCKET_SHAPE_UNBOUND (CHATGPT-R514, #3574): shape is checked, not assumed.

    def raw_get(self, docket_rows, body=None, date=DATE):
        docket = json.dumps({"matters": docket_rows}).encode()

        def get(url, timeout=30.0):
            if url == f"{BASE}/docket":
                return docket, date
            return (body if body is not None else matter(url.rsplit("/", 1)[1])), date
        return get

    def test_id_only_docket_row_and_body_do_not_agree_by_absence(self):
        get = self.raw_get([{"matter_id": "A-001"}], body=b'{"matter_id":"A-001"}')
        with self.assertRaises(m.MirrorFailure) as cm:
            m.fetch(BASE, self.out, get=get)
        f = cm.exception.fields
        self.assertEqual(f["failure_code"], "DOCKET_SHAPE_MALFORMED")
        self.assertIn("matters[0].state", f["failed_predicate"])
        self.assertIn("matters[0].positions", f["failed_predicate"])
        self.assertFalse((self.out / "MIRROR_MANIFEST.json").exists())
        listed = ("OPEN", 1)  # a well-formed docket entry still refuses an id-only body
        self.assertEqual(self.code(m.check_matter_body, "A-001", b'{"matter_id":"A-001"}', listed),
                         "MATTER_BODY_SHAPE_MALFORMED")

    def test_bool_position_count_is_refused(self):
        get = self.raw_get([{"matter_id": "A-001", "state": "OPEN", "positions": True}])
        self.assertEqual(self.code(m.fetch, BASE, self.out, get=get), "DOCKET_SHAPE_MALFORMED")
        body = json.dumps({"matter_id": "A-001", "state": "OPEN", "positions": True}).encode()
        self.assertEqual(self.code(m.check_matter_body, "A-001", body, ("OPEN", 1)),
                         "MATTER_BODY_SHAPE_MALFORMED")
        get = self.raw_get([{"matter_id": "A-001", "state": "OPEN", "positions": -1}])
        self.assertEqual(self.code(m.fetch, BASE, self.out, get=get), "DOCKET_SHAPE_MALFORMED")

    def test_non_string_and_duplicate_ids_are_six_field_not_type_errors(self):
        for rows in ([{"matter_id": 7, "state": "OPEN", "positions": 1}],
                     [{"matter_id": ["A"], "state": "OPEN", "positions": 1}],
                     [{"matter_id": "", "state": "OPEN", "positions": 1}],
                     [{"matter_id": "A-001", "state": "OPEN", "positions": 1}] * 2,
                     ["A-001"]):
            self.assertEqual(self.code(m.fetch, BASE, self.out, get=self.raw_get(rows)),
                             "DOCKET_SHAPE_MALFORMED", rows)
        self.assertEqual(self.code(m._safe_name, 7), "MATTER_ID_UNSAFE")
        self.assertEqual(self.code(m._safe_name, ["A"]), "MATTER_ID_UNSAFE")
        self.assertEqual(self.code(m._safe_name, "a\\b"), "MATTER_ID_UNSAFE")

    def test_every_malformed_row_is_reported_in_one_failure(self):
        rows = [{"matter_id": "A-001", "state": "OPEN", "positions": 1},
                {"matter_id": 7, "state": "OPEN", "positions": 1},
                {"matter_id": "C-003", "state": None, "positions": False}]
        with self.assertRaises(m.MirrorFailure) as cm:
            m.fetch(BASE, self.out, get=self.raw_get(rows))
        pred = cm.exception.fields["failed_predicate"]
        for part in ("matters[1].matter_id", "matters[2].state", "matters[2].positions"):
            self.assertIn(part, pred)
        self.assertNotIn("matters[0]", pred)

    def test_unknown_state_is_reported_not_refused(self):
        man = m.fetch(BASE, self.out, get=fake_get({"A-001": ("STAYED", 1), "B-002": ("OPEN", 0)}))
        self.assertEqual(man["unknown_states"], ["STAYED"])
        self.assertEqual(m.verify(self.out)["unknown_states"], ["STAYED"])

    def test_missing_date_header_refuses_fetch(self):
        for date in (None, "yesterday"):
            get = self.raw_get([{"matter_id": "A-001", "state": "OPEN", "positions": 1}], date=date)
            self.assertEqual(self.code(m.fetch, BASE, self.out, get=get), "OBSERVED_AT_ABSENT")

    def test_observation_metadata_is_checked_and_graded_unauthenticated(self):
        m.fetch(BASE, self.out, get=fake_get({"A-001": ("OPEN", 1)}))
        res = m.verify(self.out)
        self.assertEqual(res["observed_at"], DATE)
        self.assertTrue(res["observed_at_grade"].startswith("UNAUTHENTICATED"))
        mp = self.out / "MIRROR_MANIFEST.json"
        good = mp.read_text()
        for key, value in (("observed_at", None), ("observed_at", "Fri, 18 Dec 2026 00:00:00 GMT"),
                           ("observed_at", "not a date"), ("snapshot_closed_at", None),
                           ("snapshot_closed_at", "Wed, 16 Dec 2026 00:00:00 GMT"),
                           ("matter_count", 2), ("matter_count", True)):
            man = json.loads(good)
            man[key] = value
            mp.write_text(json.dumps(man))
            self.assertEqual(self.code(m.verify, self.out), "MIRROR_OBSERVATION_MALFORMED", (key, value))

    # MIRROR_OBSERVATION_TIMEZONE_UNBOUND (ChatGPT, #3574/7993325096): zones are bound, never compared naive.

    def dated_get(self, opening, closing):
        docket = json.dumps({"matters": [{"matter_id": "A-001", "state": "OPEN", "positions": 1}]}).encode()
        reads = {"docket": 0}

        def get(url, timeout=30.0):
            if url == f"{BASE}/docket":
                reads["docket"] += 1
                return docket, (opening if reads["docket"] == 1 else closing)
            return matter("A-001"), opening
        return get

    def test_http_date_accepts_only_explicit_utc(self):
        for ok in (DATE, "Thu, 17 Dec 2026 22:40:00 +0000", "Thu, 17 Dec 2026 22:40:00 UT"):
            d = m._http_date(ok)
            self.assertIsNotNone(d, ok)
            self.assertEqual(d.utcoffset().total_seconds(), 0)
        for bad in ("Thu, 17 Dec 2026 22:40:00 -0000", "Thu, 17 Dec 2026 22:40:00",
                    "Thu, 17 Dec 2026 17:40:00 EST", "Thu, 17 Dec 2026 23:40:00 +0100",
                    "Thu, 17 Dec 99999 22:40:00 GMT", "", "not a date", 0, None):
            self.assertIsNone(m._http_date(bad), bad)

    # The whole string is matched: a valid date with anything added, changed or repeated is refused.
    MALFORMED = ("Thu, 17 Dec 2026 22:40:01 GMT +0100", "Thu, 17 Dec 2026 22:40:01 GMT junk",
                 "Thu, 17 Dec 2026 22:40:01 +00000", "Thu, 17 Dec 2026 22:40:01 +0000 (UTC)",
                 "Thu, 17 Dec 2026 22:40:01 GMT\n", " Thu, 17 Dec 2026 22:40:01 GMT",
                 "Thu, 17 Dec 2026 22:40:01  GMT", "Thu, 7 Dec 2026 22:40:01 GMT",
                 "Fri, 17 Dec 2026 22:40:01 GMT", "17 Dec 2026 22:40:01 GMT",
                 "Thu, 17 Dec 2026 24:40:01 GMT", "Tue, 31 Feb 2026 22:40:01 GMT",
                 "Thu, 17 Dec 2026 22:40:01 gmt", "Thu, 1\u0667 Dec 2026 22:40:01 GMT")

    def test_http_date_matches_the_whole_string(self):
        for zone in ("GMT", "UT", "UTC", "Z", "+0000"):
            self.assertIsNotNone(m._http_date("Thu, 17 Dec 2026 22:40:01 " + zone), zone)
        for bad in self.MALFORMED:
            self.assertIsNone(m._http_date(bad), bad)

    def test_malformed_dates_refuse_fetch_before_write_and_verify(self):
        for bad in self.MALFORMED:
            for opening, closing, code in ((DATE, bad, "SNAPSHOT_CLOSED_AT_INVALID"), (bad, DATE, "OBSERVED_AT_ABSENT")):
                self.assertEqual(self.code(m.fetch, BASE, self.out, get=self.dated_get(opening, closing)), code, bad)
                self.assertFalse((self.out / "MIRROR_MANIFEST.json").exists())
                self.assertFalse((self.out / "docket.json").exists())
        m.fetch(BASE, self.out, get=fake_get({"A-001": ("OPEN", 1)}))
        mp = self.out / "MIRROR_MANIFEST.json"
        good = mp.read_text()
        for bad in self.MALFORMED:
            man = json.loads(good)
            man["snapshot_closed_at"] = bad
            mp.write_text(json.dumps(man))
            self.assertEqual(self.code(m.verify, self.out), "MIRROR_OBSERVATION_MALFORMED", bad)
            man = json.loads(good)
            man["observed_at"] = man["files"]["docket.json"]["response_date"] = bad
            mp.write_text(json.dumps(man))
            self.assertEqual(self.code(m.verify, self.out), "MIRROR_OBSERVATION_MALFORMED", bad)

    def test_mixed_aware_and_naive_closing_date_refuses_fetch_before_write(self):
        naive = "Thu, 17 Dec 2026 22:40:01 -0000"
        for opening, closing, code in ((DATE, naive, "SNAPSHOT_CLOSED_AT_INVALID"),
                                       (naive, DATE, "OBSERVED_AT_ABSENT"),
                                       (DATE, "Thu, 17 Dec 2026 22:40:01", "SNAPSHOT_CLOSED_AT_INVALID"),
                                       (DATE, "garbage", "SNAPSHOT_CLOSED_AT_INVALID"),
                                       (DATE, None, "SNAPSHOT_CLOSED_AT_INVALID"),
                                       (DATE, "Thu, 17 Dec 2026 22:39:59 GMT", "SNAPSHOT_CLOSED_AT_INVALID")):
            self.assertEqual(self.code(m.fetch, BASE, self.out, get=self.dated_get(opening, closing)), code,
                             (opening, closing))
            self.assertFalse((self.out / "MIRROR_MANIFEST.json").exists())
            self.assertFalse((self.out / "docket.json").exists())

    def test_valid_gmt_pair_fetches_and_verifies(self):
        man = m.fetch(BASE, self.out, get=self.dated_get(DATE, "Thu, 17 Dec 2026 22:40:05 GMT"))
        self.assertEqual(man["snapshot_closed_at"], "Thu, 17 Dec 2026 22:40:05 GMT")
        res = m.verify(self.out)
        self.assertEqual(res["disposition"], "MATCH")
        self.assertTrue(res["observed_at_grade"].startswith("UNAUTHENTICATED"))

    def test_mixed_zone_manifest_is_six_field_not_type_error(self):
        m.fetch(BASE, self.out, get=fake_get({"A-001": ("OPEN", 1)}))
        mp = self.out / "MIRROR_MANIFEST.json"
        good = mp.read_text()
        for closed in ("Thu, 17 Dec 2026 22:40:01 -0000", "Thu, 17 Dec 2026 22:40:01",
                       "Thu, 17 Dec 2026 17:40:01 EST"):
            man = json.loads(good)
            man["snapshot_closed_at"] = closed
            mp.write_text(json.dumps(man))
            self.assertEqual(self.code(m.verify, self.out), "MIRROR_OBSERVATION_MALFORMED", closed)
        for observed in ("Thu, 17 Dec 2026 22:40:00 -0000",):  # both orders of the naive/aware pair
            man = json.loads(good)
            man["observed_at"] = observed
            man["files"]["docket.json"]["response_date"] = observed
            mp.write_text(json.dumps(man))
            self.assertEqual(self.code(m.verify, self.out), "MIRROR_OBSERVATION_MALFORMED", observed)

    def test_failure_carries_six_fields(self):
        with self.assertRaises(m.MirrorFailure) as cm:
            m.verify(self.out)
        self.assertEqual(set(cm.exception.fields), {"failure_code", "failed_predicate",
                                                    "required_evidence_or_repair", "retry_entrypoint",
                                                    "owning_existing_goal", "next_attempt"})

    def test_default_base_builds_the_live_public_reads(self):
        """The registry's 8374 door answers 404; the default must build the URLs that answer 200."""
        seen = []
        inner = fake_get({"A-001": ("OPEN", 1)})

        def get(url, *args):
            seen.append(url)
            return inner(url.replace(m.DEFAULT_BASE, BASE))

        m.fetch(m.DEFAULT_BASE, self.out, get=get)
        self.assertEqual(sorted(set(seen)), ["https://stegverse.me/node/sandbox/docket",
                                             "https://stegverse.me/node/sandbox/matter/A-001"])


if __name__ == "__main__":
    unittest.main()
