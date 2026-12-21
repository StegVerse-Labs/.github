"""Append-only receipt construction and query-time folding for 8374."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

SCHEMA = "stegverse.machine-economy-8374.receipt/v1"
GENESIS = "GENESIS"
_DIGEST_LENGTH = 64
_OUTCOMES = {"ALLOW", "NON_ALLOW"}
_REASON_CODES = {
    "INVALID_DISPOSITION",
    "INVALID_REQUEST",
    "NON_ALLOW_UNSPECIFIED",
    "NOT_YET_AUTHORIZED",
    "POLICY_DECLINED",
}


class ReceiptError(ValueError):
    """Raised when a receipt record is malformed or does not replay."""


def _canonical_json(value: Any) -> bytes:
    try:
        return json.dumps(
            value,
            ensure_ascii=False,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ReceiptError("value is not canonical JSON") from exc


def _sha256(value: Any) -> str:
    return hashlib.sha256(_canonical_json(value)).hexdigest()


def _receipt_hash(receipt: dict[str, Any]) -> str:
    unsigned = {key: value for key, value in receipt.items() if key != "receipt_sha256"}
    return _sha256(unsigned)


def _load_receipts(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    receipts: list[dict[str, Any]] = []
    try:
        with path.open(encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, 1):
                if not line.strip():
                    raise ReceiptError(f"blank record at line {line_number}")
                receipt = json.loads(line)
                if not isinstance(receipt, dict):
                    raise ReceiptError(f"record at line {line_number} is not an object")
                receipts.append(receipt)
    except (OSError, json.JSONDecodeError) as exc:
        raise ReceiptError("receipt record cannot be read") from exc
    return receipts


def verify_receipts(receipts: list[dict[str, Any]]) -> None:
    """Verify sequence, linkage, schema, and hashes without asserting authority."""
    previous_hash = GENESIS
    for sequence, receipt in enumerate(receipts, 1):
        if set(receipt) != {
            "schema",
            "sequence",
            "previous_sha256",
            "crossing",
            "receipt_sha256",
        }:
            raise ReceiptError(f"unexpected receipt fields at sequence {sequence}")
        if receipt.get("schema") != SCHEMA:
            raise ReceiptError(f"unsupported schema at sequence {sequence}")
        if type(receipt.get("sequence")) is not int or receipt["sequence"] != sequence:
            raise ReceiptError(f"unexpected sequence at sequence {sequence}")
        if receipt.get("previous_sha256") != previous_hash:
            raise ReceiptError(f"broken receipt link at sequence {sequence}")
        crossing = receipt.get("crossing")
        if not isinstance(crossing, dict):
            raise ReceiptError(f"missing crossing at sequence {sequence}")
        if set(crossing) != {"request_sha256", "disposition", "reason_code"}:
            raise ReceiptError(f"unexpected crossing fields at sequence {sequence}")
        if crossing.get("disposition") not in _OUTCOMES:
            raise ReceiptError(f"invalid disposition at sequence {sequence}")
        if not isinstance(crossing.get("request_sha256"), str) or not re.fullmatch(
            f"[0-9a-f]{{{_DIGEST_LENGTH}}}", crossing["request_sha256"]
        ):
            raise ReceiptError(f"invalid request digest at sequence {sequence}")
        reason_code = crossing["reason_code"]
        if crossing["disposition"] == "ALLOW":
            if reason_code is not None:
                raise ReceiptError(f"unexpected reason code at sequence {sequence}")
        elif not isinstance(reason_code, str) or reason_code not in _REASON_CODES:
            raise ReceiptError(f"invalid reason code at sequence {sequence}")
        if not isinstance(receipt.get("receipt_sha256"), str) or not re.fullmatch(
            f"[0-9a-f]{{{_DIGEST_LENGTH}}}", receipt["receipt_sha256"]
        ):
            raise ReceiptError(f"invalid receipt digest at sequence {sequence}")
        if _receipt_hash(receipt) != receipt.get("receipt_sha256"):
            raise ReceiptError(f"receipt hash mismatch at sequence {sequence}")
        previous_hash = receipt["receipt_sha256"]


def append_crossing(
    path: str | Path,
    request: Any,
    disposition: str,
    reason_code: str | None = None,
) -> dict[str, Any]:
    """Append a submitted crossing receipt to the repository record.

    This records an asserted outcome; it does not authorize, settle, or sign a
    crossing. Invalid ingress is recorded as NON_ALLOW rather than dropped.
    """
    record_path = Path(path)
    receipts = _load_receipts(record_path)
    verify_receipts(receipts)

    valid_request = (
        isinstance(request, dict)
        and set(request) == {"request_sha256"}
        and isinstance(request["request_sha256"], str)
        and re.fullmatch(f"[0-9a-f]{{{_DIGEST_LENGTH}}}", request["request_sha256"])
        is not None
    )
    if valid_request:
        request_digest = request["request_sha256"]
    else:
        request_digest = _sha256({"invalid_request": True})

    if not isinstance(disposition, str) or disposition not in _OUTCOMES:
        disposition = "NON_ALLOW"
        reason_code = "INVALID_DISPOSITION"
    elif not valid_request:
        disposition = "NON_ALLOW"
        reason_code = "INVALID_REQUEST"
    elif disposition == "ALLOW":
        reason_code = None
    elif not isinstance(reason_code, str) or reason_code not in _REASON_CODES:
        reason_code = "NON_ALLOW_UNSPECIFIED"

    receipt: dict[str, Any] = {
        "schema": SCHEMA,
        "sequence": len(receipts) + 1,
        "previous_sha256": receipts[-1]["receipt_sha256"] if receipts else GENESIS,
        "crossing": {
            "request_sha256": request_digest,
            "disposition": disposition,
            "reason_code": reason_code,
        },
    }
    receipt["receipt_sha256"] = _receipt_hash(receipt)

    record_path.parent.mkdir(parents=True, exist_ok=True)
    with record_path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(_canonical_json(receipt).decode("utf-8") + "\n")
    return receipt


def fold_receipts(path: str | Path) -> dict[str, Any]:
    """Read and replay the record at call time; no cached or clock-based state."""
    receipts = _load_receipts(Path(path))
    verify_receipts(receipts)
    counts = {"ALLOW": 0, "NON_ALLOW": 0}
    for receipt in receipts:
        counts[receipt["crossing"]["disposition"]] += 1
    return {
        "receipt_count": len(receipts),
        "last_receipt_sha256": receipts[-1]["receipt_sha256"] if receipts else GENESIS,
        "disposition_counts": counts,
    }
