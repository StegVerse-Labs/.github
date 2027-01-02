"""Sandbox docket mirror: the summary only, never a full matter record. No network."""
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


def totals(states):
    return {"open": states.count("OPEN"), "determined": states.count("DETERMINED")}


def row(**over):
    return {"matter_id": "A-001", "state": "OPEN", "positions": 1, "opened_by": "a lane", **over}


def fake_get(listed, docket_after=None):
    """listed: {id: (state, n)}; docket_after is the closing docket. Any other URL is an error."""
    def docket_of(entries):
        return json.dumps({"matters": [{"matter_id": k, "state": s, "positions": n, "opened_by": "a lane"}
                                       for k, (s, n) in entries.items()],
                           **totals([s for s, _ in entries.values()])}).encode()
    reads = []

    def get(url, timeout=30.0):
        if url != f"{BASE}/docket":
            raise AssertionError(f"the mirror asked for {url}")
        reads.append(url)
        return docket_of(docket_after if len(reads) > 1 and docket_after is not None else listed), DATE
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

    def test_fetch_writes_the_docket_verbatim_and_verify_matches(self):
        get = fake_get({"A-001": ("OPEN", 2), "B-002": ("DETERMINED", 1)})
        man = m.fetch(BASE, self.out, get=get)
        self.assertEqual((man["matter_count"], man["observed_at"]), (2, DATE))
        self.assertEqual((self.out / "docket.json").read_bytes(), get(f"{BASE}/docket")[0])
        self.assertEqual(m.verify(self.out)["disposition"], "MATCH")

    # PUBLIC_VIEW_POLICY_MISMATCH (CODEX-R047, #3507/8014829966): no full record can reach this public repository.

    def test_only_the_docket_is_requested_at_the_default_address(self):
        seen = []
        inner = fake_get({"A-001": ("OPEN", 1)})

        def get(url, *args):
            seen.append(url)
            return inner(url.replace(m.DEFAULT_BASE, BASE))
        m.fetch(m.DEFAULT_BASE, self.out, get=get)
        self.assertEqual(seen, ["https://stegverse.me/node/sandbox/docket"] * 2)
        self.assertEqual(sorted(p.name for p in self.out.rglob("*")), ["MIRROR_MANIFEST.json", "docket.json"])

    def test_record_content_in_the_docket_is_refused_without_quoting_it(self):
        for rows, top in (([row(text="SECRET")], {}), ([row(positions=[{"body": "SECRET"}])], {}),
                          ([row(opened_by={"body": "SECRET"})], {}), ([row()], {"bodies": ["SECRET"]})):
            with self.assertRaises(m.MirrorFailure) as cm:
                m.fetch(BASE, self.out, get=self.raw_get(rows, **top))
            self.assertEqual(cm.exception.fields["failure_code"], "DOCKET_SHAPE_MALFORMED")
            self.assertNotIn("SECRET", json.dumps(cm.exception.fields))
            self.assertEqual(list(self.out.iterdir()), [])

    # DOCKET_SUMMARY_VALUE_SCHEMA_INCOMPLETE (CHATGPT-R575, #3507/8015608298): allowed names are not enough.

    def refusal(self, body):
        with self.assertRaises(m.MirrorFailure) as cm:
            m.fetch(BASE, self.out, get=lambda url, timeout=30.0: (body, DATE))
        self.assertNotIn("SECRET", json.dumps(cm.exception.fields))
        self.assertEqual(list(self.out.iterdir()), [])
        return cm.exception.fields

    def test_content_in_an_allowed_field_is_refused_without_quoting_it(self):
        good = {"matters": [row()], "open": 1, "determined": 0}
        for over in ({"open": "SECRET"}, {"open": {"body": "SECRET"}}, {"determined": ["SECRET"]},
                     {"open": True}, {"open": None}, {"open": 1.0}, {"open": 2}, {"determined": 1},
                     {"SECRET text as a key": 1}):
            self.assertEqual(self.refusal(json.dumps({**good, **over}).encode())["failure_code"],
                             "DOCKET_SHAPE_MALFORMED", over)
        for bad in (row(matter_id="SECRET text"), row(matter_id="A" * 129), row(state="SECRET text"),
                    row(opened_by="SECRET\nsecond line"), row(opened_by="SECRET" * 40), row(opened_by=[]),
                    row(opened_by=[["SECRET"]]), row(opened_by=["SECRET"] * 9), row(opened_by=None)):
            self.assertEqual(self.refusal(json.dumps({**good, "matters": [bad]}).encode())["failure_code"],
                             "DOCKET_SHAPE_MALFORMED", bad)
        for key in ("open", "determined"):
            self.refusal(json.dumps({k: v for k, v in good.items() if k != key}).encode())

    def test_a_repeated_key_is_refused_at_any_depth(self):
        """json.loads keeps the last value, so the first would be stored without being checked."""
        text = json.dumps({"matters": [row()], "open": 1, "determined": 0})
        for body in (text.replace('"open": 1', '"open": "SECRET", "open": 1'),
                     text.replace('"state": "OPEN"', '"state": "SECRET", "state": "OPEN"'),
                     text.replace('"determined": 0', '"determined": 0, "matters": ' + json.dumps([row()]))):
            self.assertNotEqual(body, text)
            self.assertEqual(self.refusal(body.encode())["failure_code"], "DOCKET_NOT_PARSEABLE")

    def test_the_live_opener_forms_are_accepted(self):
        rows = [row(), row(matter_id="B-002", opened_by=["a lane"]), row(matter_id="C-003", opened_by="a lane\u2019s seat")]
        m.fetch(BASE, self.out, get=self.raw_get(rows))
        self.assertEqual(m.verify(self.out)["matter_count"], 3)

    def test_a_record_left_in_the_directory_is_refused(self):
        m.fetch(BASE, self.out, get=fake_get({"A-001": ("OPEN", 1)}))
        (self.out / "matters").mkdir()
        (self.out / "matters/A-001.json").write_text("{}")
        self.assertEqual(self.code(m.verify, self.out), "MIRROR_UNEXPECTED_FILE")
        self.assertEqual(self.code(m.fetch, BASE, self.out, get=fake_get({"A-001": ("OPEN", 1)})),
                         "MIRROR_UNEXPECTED_FILE")

    def test_edited_or_uncovered_docket_is_refused(self):
        m.fetch(BASE, self.out, get=fake_get({"A-001": ("OPEN", 1)}))
        good = (self.out / "docket.json").read_text()
        (self.out / "docket.json").write_text(good + " ")
        self.assertEqual(self.code(m.verify, self.out), "MIRROR_FILE_DIVERGES")
        (self.out / "docket.json").write_text(good)
        mp = self.out / "MIRROR_MANIFEST.json"
        man = json.loads(mp.read_text())
        del man["files"]["docket.json"]
        mp.write_text(json.dumps(man))
        self.assertEqual(self.code(m.verify, self.out), "MIRROR_MANIFEST_COVERAGE")

    def test_incomplete_row_and_bad_counts_are_refused(self):
        for row in ({"matter_id": "A-001"}, {"matter_id": "A-001", "state": "OPEN", "positions": True, "opened_by": "a lane"},
                    {"matter_id": "A-001", "state": "OPEN", "positions": -1, "opened_by": "a lane"}):
            self.assertEqual(self.code(m.fetch, BASE, self.out, get=self.raw_get([row])), "DOCKET_SHAPE_MALFORMED")

    def test_docket_change_during_fetch_is_a_mixed_snapshot(self):
        get = fake_get({"A-001": ("OPEN", 1)}, docket_after={"A-001": ("OPEN", 2)})
        self.assertEqual(self.code(m.fetch, BASE, self.out, get=get), "MIXED_SNAPSHOT")
        self.assertFalse((self.out / "MIRROR_MANIFEST.json").exists())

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

    def raw_get(self, docket_rows, date=DATE, **top):
        states = [x.get("state") for x in docket_rows if isinstance(x, dict)]
        docket = json.dumps({"matters": docket_rows, **totals(states), **top}).encode()
        return lambda url, timeout=30.0: (docket, date)

    def test_non_string_and_duplicate_ids_are_six_field_not_type_errors(self):
        for rows in ([{"matter_id": 7, "state": "OPEN", "positions": 1, "opened_by": "a lane"}],
                     [{"matter_id": ["A"], "state": "OPEN", "positions": 1, "opened_by": "a lane"}],
                     [{"matter_id": "", "state": "OPEN", "positions": 1, "opened_by": "a lane"}],
                     [{"matter_id": "A-001", "state": "OPEN", "positions": 1, "opened_by": "a lane"}] * 2,
                     ["A-001"]):
            self.assertEqual(self.code(m.fetch, BASE, self.out, get=self.raw_get(rows)),
                             "DOCKET_SHAPE_MALFORMED", rows)

    def test_every_malformed_row_is_reported_in_one_failure(self):
        rows = [{"matter_id": "A-001", "state": "OPEN", "positions": 1, "opened_by": "a lane"},
                {"matter_id": 7, "state": "OPEN", "positions": 1, "opened_by": "a lane"},
                {"matter_id": "C-003", "state": None, "positions": False, "opened_by": "a lane"}]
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
            get = self.raw_get([{"matter_id": "A-001", "state": "OPEN", "positions": 1, "opened_by": "a lane"}], date=date)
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
        docket = json.dumps({"matters": [row()], **totals(["OPEN"])}).encode()
        reads = {"docket": 0}

        def get(url, timeout=30.0):
            if url == f"{BASE}/docket":
                reads["docket"] += 1
                return docket, (opening if reads["docket"] == 1 else closing)
            raise AssertionError(f"the mirror asked for {url}")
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

    def test_a_bad_date_header_is_never_echoed_in_the_failure(self):
        marker = "MARKER-9f3c Thu, 17 Dec 2026 22:40:01 +0100"
        for opening, closing in ((marker, DATE), (DATE, marker)):
            with self.assertRaises(m.MirrorFailure) as cm:
                m.fetch(BASE, self.out, get=self.dated_get(opening, closing))
            self.assertNotIn("MARKER-9f3c", json.dumps(cm.exception.fields))
            self.assertEqual(list(self.out.iterdir()), [])
        m.fetch(BASE, self.out, get=fake_get({"A-001": ("OPEN", 1)}))
        mp = self.out / "MIRROR_MANIFEST.json"
        good = mp.read_text()
        for key in ("observed_at", "snapshot_closed_at"):
            man = json.loads(good)
            man[key] = marker
            mp.write_text(json.dumps(man))
            with self.assertRaises(m.MirrorFailure) as cm:
                m.verify(self.out)
            self.assertNotIn("MARKER-9f3c", json.dumps(cm.exception.fields))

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


if __name__ == "__main__":
    unittest.main()
