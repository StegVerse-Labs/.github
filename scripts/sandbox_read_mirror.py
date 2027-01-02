#!/usr/bin/env python3
"""Sandbox (Knowledge Chamber) docket mirror: the summary only, never a full matter record.

The chamber's docket (GET /sandbox/docket) is served from one host. A lane whose network
cannot reach that host cannot read it, although spec section 5 makes the docket the first
read of every entry. This carries the docket into the repository byte for byte, so any lane
that can read GitHub can see which matters exist, their state and their position count.

**It never requests or stores a matter record.** This repository is public and git keeps
history. CODEX-R047 (#3507/8014829966) reports that the chamber's door returns full records
the public projection withholds, so a copy here could publish one permanently. For the same
reason every stored value is bounded: a field outside ``ROW_FIELDS``, a repeated key, an
over-long or multi-line value, or totals that disagree with the rows refuse the whole fetch.
No refusal quotes a value.

* ``fetch``  GETs the docket twice, refuses if it changed between the two reads, and writes it
             with a manifest naming its size, SHA-256, source URL and the host's own Date
             header as the observation time. It reads no clock of its own.
* ``verify`` recomputes the file against the manifest and refuses any other file in the
             mirror directory. It needs no network access.

No workflow runs this. A lane whose network reaches the chamber runs ``fetch`` then
``verify`` at an entry that needs a current read, and commits ``data/sandbox-mirror/``.

The mirror is a read copy, never the chamber. It confers no write, no position and no
determination. It is exactly as current as its manifest's ``observed_at``, which is graded
UNAUTHENTICATED because no digest covers it. Every failure carries the six fields. States
outside ``KNOWN_STATES`` are reported, not refused.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# The chamber's public reads, observed 200 on 2026-12-23. The lane registry still names
# https://8374.stegverse.org/sandbox, which answers 404. Pass --base if the door moves again.
DEFAULT_BASE = "https://stegverse.me/node/sandbox"
DEFAULT_OUT = ROOT / "data" / "sandbox-mirror"
DOCKET = "docket.json"
MANIFEST = "MIRROR_MANIFEST.json"
SCHEMA = "stegverse.sandbox-docket-mirror/v2"
ENTRYPOINT = "scripts/sandbox_read_mirror.py"
ROW_FIELDS = frozenset({"matter_id", "state", "positions", "opened_by"})
TOP_FIELDS = frozenset({"matters", "open", "determined"})
OPENER_CHARS, OPENER_ITEMS = 200, 8
_MATTER_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
_STATE = re.compile(r"[A-Z][A-Z_]{0,31}")
_FIELD_NAME = re.compile(r"[a-z][a-z_]{0,31}")
KNOWN_STATES = frozenset({"OPEN", "DETERMINED"})  # reported, not enforced, until the operator confirms
OBSERVED_AT_GRADE = ("UNAUTHENTICATED: the host's Date header, carried as manifest metadata; "
                     "no body digest covers it")


class MirrorFailure(Exception):
    def __init__(self, code: str, predicate: str, repair: str):
        super().__init__(code)
        self.fields = {
            "failure_code": code,
            "failed_predicate": predicate,
            "required_evidence_or_repair": repair,
            "retry_entrypoint": f"python {ENTRYPOINT}",
            "owning_existing_goal": "TICKET-001 / LANE-RESEAT-V1-1-REVIEW-001 (build R3)",
            "next_attempt": "on the next lane entry that needs the docket",
        }


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _get(url: str, timeout: float = 30.0) -> tuple[bytes, str | None]:
    req = urllib.request.Request(url, headers={"User-Agent": "stegverse-sandbox-read-mirror/1"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read(), resp.headers.get("Date")
    except Exception as exc:  # network failure is a six-field outcome, never a partial mirror
        raise MirrorFailure("SANDBOX_READ_UNREACHABLE", f"GET {url} returns 200",
                            f"reach the host from a surface that can ({type(exc).__name__}: {exc})") from exc


def _names(keys: set) -> str:
    """Unexpected key names, but only those that look like field names; a key can carry content too."""
    shown = sorted(k for k in keys if _FIELD_NAME.fullmatch(k))
    return f"{shown}" + (f" and {len(keys) - len(shown)} not shown" if len(shown) < len(keys) else "")


def _is_count(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _is_opener(value: object) -> bool:
    """One short line of text, or a non-empty list of them (the live docket uses both)."""
    items = value if isinstance(value, list) else [value]
    return 0 < len(items) <= OPENER_ITEMS and all(
        isinstance(v, str) and 0 < len(v) <= OPENER_CHARS and v.isprintable() for v in items)


def _row_shape(row: object, where: str) -> tuple[list[str], tuple | None]:
    """Defects of one docket row, never quoting a value, and (matter_id, state, count) if it has none."""
    if not isinstance(row, dict):
        return [f"{where} is an object (got {type(row).__name__})"], None
    errs = []
    mid, state, count = row.get("matter_id"), row.get("state"), row.get("positions")
    if not isinstance(mid, str) or not _MATTER_ID.fullmatch(mid):
        errs.append(f"{where}.matter_id is an identifier of 1 to 128 letters, digits, '.', '_' or '-' "
                    f"(got {type(mid).__name__})")
    if not isinstance(state, str) or not _STATE.fullmatch(state):
        errs.append(f"{where}.state is one upper-case word of up to 32 characters (got {type(state).__name__})")
    if not _is_count(count):
        errs.append(f"{where}.positions is a non-negative integer, not a bool or a list "
                    f"(got {type(count).__name__})")
    if not _is_opener(row.get("opened_by")):
        errs.append(f"{where}.opened_by is one line of up to {OPENER_CHARS} characters, or a list of up to "
                    f"{OPENER_ITEMS} (got {type(row.get('opened_by')).__name__})")
    extra = set(row) - ROW_FIELDS
    if extra:
        errs.append(f"{where} carries only {sorted(ROW_FIELDS)} (also has {_names(extra)})")
    return errs, (None if errs else (mid, state, count))


def _unique_keys(pairs: list) -> dict:
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError("an object repeats a key")
    return out


def parse_docket(docket_bytes: bytes) -> dict:
    """matter_id -> (state, position count), after every value that would be stored is checked."""
    try:
        docket = json.loads(docket_bytes, object_pairs_hook=_unique_keys)
    except Exception as exc:
        raise MirrorFailure("DOCKET_NOT_PARSEABLE", "docket body is JSON and no object repeats a key",
                            f"read the docket at the source ({type(exc).__name__})") from exc
    rows = docket.get("matters") if isinstance(docket, dict) else None
    if not isinstance(rows, list):
        raise MirrorFailure("DOCKET_NOT_PARSEABLE", "docket body is an object with a matters list",
                            "read the docket shape at the source")
    errs, index = [], {}
    if set(docket) - TOP_FIELDS:
        errs.append(f"docket carries only {sorted(TOP_FIELDS)} (also has {_names(set(docket) - TOP_FIELDS)})")
    for i, row in enumerate(rows):
        row_errs, ok = _row_shape(row, f"matters[{i}]")
        errs += row_errs
        if ok:
            mid, state, count = ok
            if mid in index:
                errs.append(f"matters[{i}].matter_id is unique in the docket")
            index[mid] = (state, count)
    for field, state in (("open", "OPEN"), ("determined", "DETERMINED")):
        if not _is_count(docket.get(field)):
            errs.append(f"docket.{field} is a non-negative integer (got {type(docket.get(field)).__name__})")
        elif not errs and docket[field] != sum(s == state for s, _ in index.values()):
            errs.append(f"docket.{field} equals the number of rows in state {state}")
    if errs:
        raise MirrorFailure("DOCKET_SHAPE_MALFORMED", "; ".join(errs),
                            "name the field to the chamber operator without quoting its value; mirror "
                            "nothing until the docket's shape holds")
    return index


def unknown_states(index: dict) -> list[str]:
    return sorted({state for state, _ in index.values()} - KNOWN_STATES)


_DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_HTTP_DATE = re.compile(
    r"(?P<wd>" + "|".join(_DAYS) + r"), (?P<d>[0-9]{2}) (?P<mon>" + "|".join(_MONTHS) + r") (?P<y>[0-9]{4}) "
    r"(?P<h>[0-9]{2}):(?P<m>[0-9]{2}):(?P<s>[0-9]{2}) (?:GMT|UTC|UT|Z|\+0000)")


def _http_date(value: object):
    """An HTTP date with an explicit UTC zone, as an aware UTC datetime; otherwise None.

    The whole string must be the fixed-length HTTP form (RFC 9110 section 5.6.7), for example
    ``Thu, 17 Dec 2026 22:40:00 GMT``. ``UT``, ``UTC``, ``Z`` and ``+0000`` are also accepted as the
    zone. Everything else is refused: other zones, ``-0000`` (zone unknown), a missing zone, text
    before or after the date, and a weekday that does not match the date. Two accepted dates are
    always comparable, so no comparison can raise.
    """
    if not isinstance(value, str):
        return None
    match = _HTTP_DATE.fullmatch(value)
    if match is None:
        return None
    try:
        parsed = datetime.datetime(int(match["y"]), _MONTHS.index(match["mon"]) + 1, int(match["d"]),
                                   int(match["h"]), int(match["m"]), int(match["s"]),
                                   tzinfo=datetime.timezone.utc)
    except ValueError:
        return None
    return parsed if _DAYS[parsed.weekday()] == match["wd"] else None


def fetch(base: str, out: Path, get=_get) -> dict:
    url = f"{base}/docket"
    body, observed_at = get(url)
    if _http_date(observed_at) is None:
        raise MirrorFailure("OBSERVED_AT_ABSENT", "the docket response carries a parseable UTC HTTP Date header",
                            "the header is missing or is not an explicit-UTC HTTP date (its value is not repeated here); "
                            "the mirror reads no clock of its own, so it records none")
    index = parse_docket(body)
    closing, closed_at = get(url)
    if closing != body:
        raise MirrorFailure("MIXED_SNAPSHOT", "the docket is byte-identical on two reads",
                            "the chamber moved during the fetch; re-run fetch")
    t0, t1 = _http_date(observed_at), _http_date(closed_at)
    if t1 is None or t1 < t0:  # checked before any mirror file is changed
        raise MirrorFailure("SNAPSHOT_CLOSED_AT_INVALID",
                            "the closing docket response carries a UTC HTTP Date header not earlier than "
                            "the opening one",
                            ("the closing header is missing or is not an explicit-UTC HTTP date"
                             if t1 is None else "the closing header is earlier than the opening one")
                            + " (header values are not repeated here); re-run fetch, and report a "
                            "non-UTC or zone-less Date header to the chamber operator")
    refuse_other_files(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / DOCKET).write_bytes(body)
    manifest = {"schema": SCHEMA, "source_base": base, "observed_at": observed_at,
                "snapshot_closed_at": closed_at, "matter_count": len(index),
                "files": {DOCKET: {"source_url": url, "bytes": len(body), "sha256": sha256(body),
                                   "response_date": observed_at}},
                "observed_at_grade": OBSERVED_AT_GRADE, "unknown_states": unknown_states(index),
                "scope": "Docket summary only. No matter record is requested or stored.",
                "grade": "READ COPY. Not chamber currency and not absence-test proof; no replay anchor "
                         "is exposed by the public reads, so none is bound here.",
                "authority": "NONE (read copy; the chamber chain is authoritative)"}
    (out / MANIFEST).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest


def refuse_other_files(out: Path) -> None:
    other = sorted(str(p.relative_to(out)) for p in out.rglob("*") if p.is_file()
                   and str(p.relative_to(out)) not in {DOCKET, MANIFEST}) if out.exists() else []
    if other:
        raise MirrorFailure("MIRROR_UNEXPECTED_FILE", f"{out.name} holds only {DOCKET} and {MANIFEST}",
                            f"remove {len(other)} other file(s); do not commit them")


def verify(out: Path) -> dict:
    mpath = out / MANIFEST
    if not mpath.exists():
        raise MirrorFailure("MIRROR_MANIFEST_ABSENT", f"{mpath} exists", f"run {ENTRYPOINT} fetch")
    try:
        manifest = json.loads(mpath.read_text())
        files = manifest["files"]
        ok = (manifest.get("schema") == SCHEMA and isinstance(files, dict) and all(
            isinstance(v, dict) and isinstance(v.get("bytes"), int) and isinstance(v.get("sha256"), str)
            and len(v["sha256"]) == 64 and all(c in "0123456789abcdef" for c in v["sha256"])
            for v in files.values()))
    except Exception:
        ok = False
    if not ok:
        raise MirrorFailure("MIRROR_MANIFEST_MALFORMED",
                            f"{mpath} parses with schema {SCHEMA} and well-formed bytes/sha256 per file",
                            f"re-run {ENTRYPOINT} fetch; never hand-edit the manifest")
    if set(files) != {DOCKET}:
        raise MirrorFailure("MIRROR_MANIFEST_COVERAGE", f"the manifest covers {DOCKET} and nothing else",
                            "re-run fetch")
    refuse_other_files(out)
    path, meta = out / DOCKET, files[DOCKET]
    data = path.read_bytes() if path.exists() else None
    if data is None or len(data) != meta["bytes"] or sha256(data) != meta["sha256"]:
        raise MirrorFailure("MIRROR_FILE_DIVERGES", f"{DOCKET} equals its manifest size and SHA-256",
                            "re-run fetch; never hand-edit the mirrored docket")
    index = parse_docket(data)
    observed_at = check_observation(manifest, len(index))
    return {"disposition": "MATCH", "matter_count": len(index), "observed_at": observed_at,
            "observed_at_grade": OBSERVED_AT_GRADE, "unknown_states": unknown_states(index)}


def check_observation(manifest: dict, n: int) -> str:
    """Observation metadata is present, well formed and consistent; it is still graded UNAUTHENTICATED."""
    errs = []
    observed, closed = manifest.get("observed_at"), manifest.get("snapshot_closed_at")
    t0, t1 = _http_date(observed), _http_date(closed)
    if t0 is None:
        errs.append("observed_at is an HTTP date (value not repeated here)")
    if t1 is None:
        errs.append("snapshot_closed_at is an HTTP date (value not repeated here)")
    if t0 is not None and t1 is not None and t1 < t0:
        errs.append("snapshot_closed_at is not earlier than observed_at")
    if manifest["files"]["docket.json"].get("response_date") != observed:
        errs.append("observed_at equals files['docket.json'].response_date")
    count = manifest.get("matter_count")
    if not isinstance(count, int) or isinstance(count, bool) or count != n:
        errs.append(f"matter_count equals the docket's {n} matters (got {count!r})")
    if errs:
        raise MirrorFailure("MIRROR_OBSERVATION_MALFORMED", "; ".join(errs),
                            f"re-run {ENTRYPOINT} fetch; never hand-edit the manifest")
    return observed


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=("fetch", "verify"))
    ap.add_argument("--base", default=DEFAULT_BASE)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    a = ap.parse_args(argv)
    try:
        result = fetch(a.base, a.out) if a.mode == "fetch" else verify(a.out)
        if a.mode == "fetch":
            result = {"disposition": "FETCHED", "matter_count": result["matter_count"],
                      "observed_at": result["observed_at"], "observed_at_grade": OBSERVED_AT_GRADE,
                      "unknown_states": result["unknown_states"]}
        print(json.dumps(result, indent=2))
        return 0
    except MirrorFailure as f:
        print(json.dumps({"disposition": "FAIL_CLOSED", **f.fields}, indent=2))
        return 1


if __name__ == "__main__":
    sys.exit(main())
