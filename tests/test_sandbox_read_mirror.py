"""Sandbox read mirror: verbatim bodies, manifest hashes, matter set equal to the docket. No network."""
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


def fake_get(matters):
    docket = json.dumps({"matters": [{"matter_id": k, "state": "OPEN"} for k in matters]}).encode()

    def get(url, timeout=30.0):
        if url == f"{BASE}/docket":
            return docket, "Thu, 17 Dec 2026 22:40:00 GMT"
        mid = url.rsplit("/", 1)[1]
        return matters[mid], None
    return get


class SandboxReadMirrorTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_fetch_writes_verbatim_bodies_and_verify_matches(self):
        bodies = {"A-001": b'{"matter_id":"A-001","positions":[]}', "B-002": b'{"x": 1}\n'}
        man = m.fetch(BASE, self.out, get=fake_get(bodies))
        self.assertEqual(man["matter_count"], 2)
        self.assertEqual(man["observed_at"], "Thu, 17 Dec 2026 22:40:00 GMT")
        self.assertEqual((self.out / "matters/B-002.json").read_bytes(), bodies["B-002"])
        self.assertEqual(m.verify(self.out)["disposition"], "MATCH")

    def test_edited_body_is_refused(self):
        m.fetch(BASE, self.out, get=fake_get({"A-001": b"{}"}))
        (self.out / "matters/A-001.json").write_bytes(b'{"edited":true}')
        with self.assertRaises(m.MirrorFailure) as cm:
            m.verify(self.out)
        self.assertEqual(cm.exception.fields["failure_code"], "MIRROR_FILE_DIVERGES")

    def test_stale_matter_is_removed_on_refetch(self):
        m.fetch(BASE, self.out, get=fake_get({"A-001": b"{}", "OLD-001": b"{}"}))
        m.fetch(BASE, self.out, get=fake_get({"A-001": b"{}"}))
        self.assertFalse((self.out / "matters/OLD-001.json").exists())
        self.assertEqual(m.verify(self.out)["matter_count"], 1)

    def test_extra_file_on_disk_is_refused(self):
        m.fetch(BASE, self.out, get=fake_get({"A-001": b"{}"}))
        (self.out / "matters/STRAY-001.json").write_bytes(b"{}")
        with self.assertRaises(m.MirrorFailure) as cm:
            m.verify(self.out)
        self.assertEqual(cm.exception.fields["failure_code"], "MIRROR_MATTER_SET_DIVERGES")

    def test_unsafe_matter_id_is_refused(self):
        with self.assertRaises(m.MirrorFailure) as cm:
            m.fetch(BASE, self.out, get=fake_get({"../x": b"{}"}))
        self.assertEqual(cm.exception.fields["failure_code"], "MATTER_ID_UNSAFE")

    def test_failure_carries_six_fields(self):
        with self.assertRaises(m.MirrorFailure) as cm:
            m.verify(self.out)
        self.assertEqual(set(cm.exception.fields), {"failure_code", "failed_predicate",
                                                    "required_evidence_or_repair", "retry_entrypoint",
                                                    "owning_existing_goal", "next_attempt"})


if __name__ == "__main__":
    unittest.main()
