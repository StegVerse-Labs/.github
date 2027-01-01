"""Tests for scripts/registry_added_rows_verify.py, on the chain verifier's own fixtures."""
from __future__ import annotations

import contextlib
import io
import json
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import canonical_task_registration_transition as crt  # noqa: E402
import registration_chain_verify as rcv  # noqa: E402
import registry_added_rows_verify as rows  # noqa: E402
from tests import test_registration_chain_verify as fixtures  # noqa: E402


class AddedRows(unittest.TestCase):
    setUp = fixtures.Chain.setUp

    def head_with(self, *requests: dict) -> Path:
        head = self.tmp / "head"
        shutil.copytree(self.base, head)
        paths = []
        for request in requests:
            path = head / rows.REQUESTS_REL / (request["task_id"].lower() + ".json")
            fixtures.write(path, dict(request, observed_registry_generation=41))
            paths.append(path)
        if len(paths) == 1:
            self.assertEqual(crt.run("apply", paths[0], head, head)["disposition"], "ALLOW")
        else:
            self.assertEqual(rcv.write_batch(self.base, head, paths)["disposition"], "ALLOW")
        return head

    def edit_last_row(self, head: Path, **changes) -> None:
        registry = json.loads((head / crt.REGISTRY).read_bytes())
        row = registry["tasks"][-1]
        row.update(changes)
        (head / crt.REGISTRY).write_bytes(crt.dump(registry))
        (head / crt.RECORDS / (row["task_id"] + ".json")).write_bytes(crt.dump(row))

    def refused(self, head: Path, code: str) -> dict:
        body = rows.verify_added_rows(self.base, head)
        self.assertEqual((body["disposition"], body.get("failure_code")), ("FAIL_CLOSED", code), body)
        for field in ("failed_predicate", "required_evidence_or_repair", "retry_entrypoint",
                      "owning_existing_goal", "next_attempt"):
            self.assertTrue(body.get(field), field)
        return body

    def test_no_added_row_is_allowed(self):
        self.assertEqual(rows.verify_added_rows(self.base, self.base)["disposition"], "ALLOW")

    def test_one_and_several_derived_rows_are_allowed(self):
        for requests in ((self.a,), (self.a, self.b)):
            shutil.rmtree(self.tmp / "head", ignore_errors=True)
            body = rows.verify_added_rows(self.base, self.head_with(*requests))
            self.assertEqual(body["disposition"], "ALLOW", body)
            self.assertEqual(body["added_task_ids"], [r["task_id"] for r in requests])

    def test_a_consistent_hand_edit_outside_the_sealed_scope_is_refused(self):
        for requests in ((self.a,), (self.a, self.b)):
            shutil.rmtree(self.tmp / "head", ignore_errors=True)
            head = self.head_with(*requests)
            self.edit_last_row(head, source_refs=["not in the request"])
            self.refused(head, "REGISTRATION_BYTES_DIVERGE")

    def test_a_row_with_no_request_is_refused(self):
        head = self.head_with(self.a)
        shutil.rmtree(head / rows.REQUESTS_REL)
        body = self.refused(head, "REGISTRY_ROW_WITHOUT_CURRENT_REQUEST")
        self.assertIn(self.a["task_id"], body["detail"])

    def test_a_request_that_predates_the_base_tip_is_refused(self):
        head = self.head_with(self.a)
        path = next((head / rows.REQUESTS_REL).glob("*.json"))
        fixtures.write(path, dict(self.a, observed_registry_generation=40))
        self.refused(head, "REGISTRY_ROW_WITHOUT_CURRENT_REQUEST")

    def test_an_older_request_beside_the_current_one_does_not_block(self):
        head = self.head_with(self.a)
        fixtures.write(head / rows.REQUESTS_REL / "earlier.json", dict(self.a, observed_registry_generation=12))
        self.assertEqual(rows.verify_added_rows(self.base, head)["disposition"], "ALLOW")

    def test_a_duplicated_or_unnamed_row_is_refused(self):
        for row, code in (({"task_id": "EXISTING-001"}, "REGISTRY_ROW_DUPLICATED"), ({}, "REGISTRY_ROW_WITHOUT_TASK_ID")):
            shutil.rmtree(self.tmp / "head", ignore_errors=True)
            head = self.head_with(self.a)
            registry = json.loads((head / crt.REGISTRY).read_bytes())
            registry["tasks"].append(row)
            (head / crt.REGISTRY).write_bytes(crt.dump(registry))
            self.refused(head, code)

    def refused_with_receipt(self, head: Path, code: str) -> None:
        """Through the command line: a refusal exits 1 and still leaves its receipt."""
        receipt = head / "added-rows.json"
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(rows.main(["--base", str(self.base), "--head", str(head), "--receipt-out", str(receipt)]), 1)
        body = json.loads(receipt.read_text(encoding="utf-8"))
        self.assertEqual(body["failure_code"], code)
        for field in ("failed_predicate", "required_evidence_or_repair", "retry_entrypoint",
                      "owning_existing_goal", "next_attempt"):
            self.assertTrue(body[field], field)

    def test_a_task_id_that_is_not_a_string_is_refused_with_a_receipt(self):
        for task_id in ([], ["A"], {}, {"id": "A"}, None, 7, True):
            with self.subTest(task_id=task_id):
                shutil.rmtree(self.tmp / "head", ignore_errors=True)
                head = self.tmp / "head"
                shutil.copytree(self.base, head)
                path = head / crt.REGISTRY
                registry = json.loads(path.read_bytes())
                registry["tasks"].append({"task_id": task_id})
                path.write_text(json.dumps(registry), encoding="utf-8")
                self.refused_with_receipt(head, "REGISTRY_ROW_WITHOUT_TASK_ID")

    def test_a_registry_that_cannot_be_read_is_refused_with_a_receipt(self):
        for text in ("{", "[]", "{}", '{"tasks": {}}', '{"tasks": null}'):
            with self.subTest(text=text):
                shutil.rmtree(self.tmp / "head", ignore_errors=True)
                head = self.tmp / "head"
                shutil.copytree(self.base, head)
                (head / crt.REGISTRY).write_text(text, encoding="utf-8")
                self.refused_with_receipt(head, "REGISTRY_UNREADABLE")


if __name__ == "__main__":
    unittest.main()
