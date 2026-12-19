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

    def test_failure_carries_six_fields(self):
        with self.assertRaises(m.MirrorFailure) as cm:
            m.verify(self.out)
        self.assertEqual(set(cm.exception.fields), {"failure_code", "failed_predicate",
                                                    "required_evidence_or_repair", "retry_entrypoint",
                                                    "owning_existing_goal", "next_attempt"})


if __name__ == "__main__":
    unittest.main()
