import json

import pytest

from machine_economy_8374 import ReceiptError, append_crossing, fold_receipts


def test_append_and_fold_receipts_at_query_time(tmp_path):
    record = tmp_path / "receipts.jsonl"

    first = append_crossing(record, {"request_sha256": "a" * 64}, "ALLOW")
    second = append_crossing(
        record, {"request_sha256": "b" * 64}, "NON_ALLOW", "POLICY_DECLINED"
    )

    assert second["previous_sha256"] == first["receipt_sha256"]
    assert fold_receipts(record) == {
        "receipt_count": 2,
        "last_receipt_sha256": second["receipt_sha256"],
        "disposition_counts": {"ALLOW": 1, "NON_ALLOW": 1},
    }


def test_invalid_ingress_is_retained_as_non_allow(tmp_path):
    record = tmp_path / "receipts.jsonl"

    receipt = append_crossing(record, {"private": "not retained"}, "ALLOW")

    assert receipt["crossing"]["disposition"] == "NON_ALLOW"
    assert receipt["crossing"]["reason_code"] == "INVALID_REQUEST"
    assert "private" not in record.read_text(encoding="utf-8")
    assert fold_receipts(record)["receipt_count"] == 1


def test_free_form_reason_is_not_written_to_the_record(tmp_path):
    record = tmp_path / "receipts.jsonl"

    receipt = append_crossing(
        record, {"request_sha256": "d" * 64}, "NON_ALLOW", "free form"
    )

    assert receipt["crossing"]["reason_code"] == "NON_ALLOW_UNSPECIFIED"
    assert "free form" not in record.read_text(encoding="utf-8")


def test_fold_rejects_tampered_receipt(tmp_path):
    record = tmp_path / "receipts.jsonl"
    append_crossing(record, {"request_sha256": "c" * 64}, "ALLOW")
    receipt = json.loads(record.read_text(encoding="utf-8"))
    receipt["crossing"]["disposition"] = "NON_ALLOW"
    receipt["crossing"]["reason_code"] = "POLICY_DECLINED"
    record.write_text(json.dumps(receipt) + "\n", encoding="utf-8")

    with pytest.raises(ReceiptError, match="hash mismatch"):
        fold_receipts(record)
