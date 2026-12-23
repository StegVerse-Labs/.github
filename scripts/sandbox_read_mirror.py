#!/usr/bin/env python3
"""Sandbox (Knowledge Chamber) read mirror.

The chamber's public reads (GET /sandbox/docket, GET /sandbox/matter/<id>) are
served from one host. A lane whose network cannot reach that host cannot read
the docket, although spec section 5 makes the docket the first read of every
entry. This mirror carries those public reads into the repository, byte for
byte, so any lane that can read GitHub can read the chamber.

* ``fetch``  GETs the docket and every matter it lists, and writes each response
             body verbatim under ``data/sandbox-mirror/``. It also writes a
             manifest naming each file's size and SHA-256, the source URL, and
             the host's own Date header as the observation time. The mirror reads
             no clock of its own.
* ``verify`` recomputes every file against the manifest and checks that the
             docket's matter list equals the mirrored matter set. It needs no
             network access.

No workflow runs this. A lane whose network reaches the chamber runs ``fetch`` then
``verify`` at an entry that needs a current read, and commits ``data/sandbox-mirror/``.
Standard ST-002 keeps repositories to two workflows, so none is added for it.

The mirror is a read copy, never the chamber. It confers no write, no position
and no determination, and the chamber chain stays authoritative. A mirrored
state is exactly as current as its manifest's ``observed_at``. Six-field form on
every failure.

Shape is checked, not assumed. A docket row and a matter body must each carry a
non-empty string ``matter_id`` (unique in the docket), a non-empty string
``state`` and a position count that is a non-negative integer (never a bool; a
body may carry the positions list itself). Every malformed row is reported in one
six-field failure. The state vocabulary is not enforced: states outside
``KNOWN_STATES`` are reported, not refused, until the chamber operator confirms
the public schema. ``observed_at`` is the host's Date header as manifest
metadata. ``verify`` checks its presence, format and agreement with the docket's
own ``response_date`` and with ``snapshot_closed_at``, and grades it
UNAUTHENTICATED, because no body digest covers it.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# The chamber's public reads, observed 200 on 2026-12-23. The lane registry still names
# https://8374.stegverse.org/sandbox, which answers 404. Pass --base if the door moves again.
DEFAULT_BASE = "https://stegverse.me/node/sandbox"
DEFAULT_OUT = ROOT / "data" / "sandbox-mirror"
MANIFEST = "MIRROR_MANIFEST.json"
SCHEMA = "stegverse.sandbox-read-mirror/v1"
ENTRYPOINT = "scripts/sandbox_read_mirror.py"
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


def _safe_name(matter_id: object) -> str:
    if (not isinstance(matter_id, str) or not matter_id or matter_id.startswith(".")
            or any(c in matter_id for c in "/\\\x00")):
        raise MirrorFailure("MATTER_ID_UNSAFE", f"matter id {matter_id!r} is a safe file name",
                            "refuse the id; report it to the chamber operator")
    return matter_id + ".json"


def _get(url: str, timeout: float = 30.0) -> tuple[bytes, str | None]:
    req = urllib.request.Request(url, headers={"User-Agent": "stegverse-sandbox-read-mirror/1"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read(), resp.headers.get("Date")
    except Exception as exc:  # network failure is a six-field outcome, never a partial mirror
        raise MirrorFailure("SANDBOX_READ_UNREACHABLE", f"GET {url} returns 200",
                            f"reach the host from a surface that can ({type(exc).__name__}: {exc})") from exc


def _count(positions: object, allow_list: bool) -> int | None:
    """A position count: a non-negative int that is not a bool, or (for a body) the list itself."""
    if allow_list and isinstance(positions, list):
        return len(positions)
    if isinstance(positions, int) and not isinstance(positions, bool) and positions >= 0:
        return positions
    return None


def _row_shape(row: object, where: str, allow_list: bool) -> tuple[list[str], tuple | None]:
    """Shape defects of one docket row or matter body, and (matter_id, state, count) if it has none."""
    if not isinstance(row, dict):
        return [f"{where} is an object (got {type(row).__name__})"], None
    errs = []
    mid, state = row.get("matter_id"), row.get("state")
    if not isinstance(mid, str) or not mid:
        errs.append(f"{where}.matter_id is a non-empty string (got {mid!r})")
    if not isinstance(state, str) or not state:
        errs.append(f"{where}.state is a non-empty string (got {state!r})")
    count = _count(row.get("positions"), allow_list)
    if count is None:
        want = "a positions list or a non-negative integer" if allow_list else "a non-negative integer"
        errs.append(f"{where}.positions is {want}, not a bool (got {row.get('positions')!r})")
    return errs, (None if errs else (mid, state, count))


def parse_docket(docket_bytes: bytes) -> dict:
    """matter_id -> (state, position count), after the whole docket's shape is checked."""
    try:
        docket = json.loads(docket_bytes)
    except Exception as exc:
        raise MirrorFailure("DOCKET_NOT_PARSEABLE", "docket body is JSON",
                            f"read the docket at the source ({type(exc).__name__}: {exc})") from exc
    rows = docket.get("matters") if isinstance(docket, dict) else None
    if not isinstance(rows, list):
        raise MirrorFailure("DOCKET_NOT_PARSEABLE", "docket body is an object with a matters list",
                            "read the docket shape at the source")
    errs, index = [], {}
    for i, row in enumerate(rows):
        row_errs, ok = _row_shape(row, f"matters[{i}]", allow_list=False)
        errs += row_errs
        if ok:
            mid, state, count = ok
            if mid in index:
                errs.append(f"matters[{i}].matter_id {mid!r} is unique in the docket")
            index[mid] = (state, count)
    if errs:
        raise MirrorFailure("DOCKET_SHAPE_MALFORMED", "; ".join(errs),
                            "report every listed row to the chamber operator; mirror nothing until the "
                            "docket's shape holds")
    return index


def matter_ids(docket_bytes: bytes) -> list[str]:
    return sorted(parse_docket(docket_bytes))


def docket_index(docket_bytes: bytes) -> dict:
    """matter_id -> (state, position count) as the docket lists them."""
    return parse_docket(docket_bytes)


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


def check_matter_body(mid: str, body: bytes, listed: tuple) -> None:
    """A matter body must be that matter, and agree with the docket's state and position count."""
    try:
        obj = json.loads(body)
    except Exception as exc:
        raise MirrorFailure("MATTER_BODY_NOT_A_MATTER", f"GET matter/{mid} returns a matter object",
                            f"the response is not JSON ({type(exc).__name__}); re-read at the source") from exc
    if not isinstance(obj, dict) or "matter_id" not in obj:
        raise MirrorFailure("MATTER_BODY_NOT_A_MATTER", f"GET matter/{mid} returns a matter object",
                            "the response carries no matter_id; re-read at the source")
    if obj["matter_id"] != mid:
        raise MirrorFailure("MATTER_BODY_WRONG_ID", f"matter/{mid} body carries matter_id {mid!r}",
                            f"body names {obj['matter_id']!r}; report to the chamber operator")
    errs, ok = _row_shape(obj, f"matter/{mid}", allow_list=True)
    if errs:
        raise MirrorFailure("MATTER_BODY_SHAPE_MALFORMED", "; ".join(errs),
                            "report the body to the chamber operator; re-read at the source")
    _, state, count = ok
    if (state, count) != tuple(listed):
        raise MirrorFailure("MATTER_DOCKET_DRIFT",
                            f"matter/{mid} state and position count equal the docket's {tuple(listed)}",
                            f"body reads {(state, count)}; the chamber moved between reads, so re-run fetch")


def fetch(base: str, out: Path, get=_get) -> dict:
    docket_bytes, observed_at = get(f"{base}/docket")
    if _http_date(observed_at) is None:
        raise MirrorFailure("OBSERVED_AT_ABSENT", "the docket response carries a parseable UTC HTTP Date header",
                            f"got {observed_at!r}; the mirror reads no clock of its own, so it records none")
    ids = matter_ids(docket_bytes)
    for mid in ids:  # refuse an unsafe id before any matter is fetched
        _safe_name(mid)
    listed = docket_index(docket_bytes)
    bodies = {"docket.json": (docket_bytes, f"{base}/docket", observed_at)}
    for mid in ids:
        url = f"{base}/matter/{urllib.parse.quote(mid, safe='')}"
        body, date = get(url)
        check_matter_body(mid, body, listed[mid])
        bodies[f"matters/{_safe_name(mid)}"] = (body, url, date)
    # One snapshot or none: the docket is re-read after the matters, and any change refuses the mirror.
    closing, closed_at = get(f"{base}/docket")
    if closing != docket_bytes:
        raise MirrorFailure("MIXED_SNAPSHOT", "the docket is byte-identical before and after the matter reads",
                            "the chamber moved during the fetch; re-run fetch")
    t0, t1 = _http_date(observed_at), _http_date(closed_at)
    if t1 is None or t1 < t0:  # checked before any mirror file is changed
        raise MirrorFailure("SNAPSHOT_CLOSED_AT_INVALID",
                            "the closing docket response carries a UTC HTTP Date header not earlier than "
                            "the opening one",
                            f"opening {observed_at!r}, closing {closed_at!r}; re-run fetch, and report a "
                            "non-UTC or zone-less Date header to the chamber operator")
    (out / "matters").mkdir(parents=True, exist_ok=True)
    for old in (out / "matters").glob("*.json"):  # the mirror equals the docket, nothing stale
        if f"matters/{old.name}" not in bodies:
            old.unlink()
    files = {}
    for rel, (body, url, date) in sorted(bodies.items()):
        (out / rel).write_bytes(body)
        files[rel] = {"source_url": url, "bytes": len(body), "sha256": sha256(body), "response_date": date}
    manifest = {"schema": SCHEMA, "source_base": base, "observed_at": observed_at,
                "snapshot_closed_at": closed_at, "matter_count": len(ids), "files": files,
                "observed_at_grade": OBSERVED_AT_GRADE, "unknown_states": unknown_states(listed),
                "snapshot": "docket re-read byte-identical after all matter reads; every matter body "
                            "agrees with its docket entry (matter_id, state, position count)",
                "grade": "READ COPY. Not chamber currency and not absence-test proof; no replay anchor "
                         "is exposed by the public reads, so none is bound here.",
                "authority": "NONE (read copy; the chamber chain is authoritative)"}
    (out / MANIFEST).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest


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
    dpath = out / "docket.json"
    if "docket.json" not in files or not dpath.exists():
        raise MirrorFailure("MIRROR_DOCKET_NOT_COVERED", "the manifest covers docket.json and the file exists",
                            "re-run fetch")
    expected = {"docket.json"} | {f"matters/{_safe_name(i)}" for i in matter_ids(dpath.read_bytes())}
    if set(files) != expected:
        raise MirrorFailure("MIRROR_MANIFEST_COVERAGE",
                            "manifest file keys equal docket.json plus one entry per docketed matter",
                            "re-run fetch")
    for rel, meta in files.items():
        p = out / rel
        data = p.read_bytes() if p.exists() else None
        if data is None or len(data) != meta["bytes"] or sha256(data) != meta["sha256"]:
            raise MirrorFailure("MIRROR_FILE_DIVERGES", f"{rel} equals its manifest size and SHA-256",
                                "re-run fetch; never hand-edit a mirrored body")
    docket_bytes = (out / "docket.json").read_bytes()
    ids = matter_ids(docket_bytes)
    mirrored = sorted(Path(r).stem for r in manifest["files"] if r.startswith("matters/"))
    on_disk = sorted(p.stem for p in (out / "matters").glob("*.json"))
    if ids != mirrored or ids != on_disk:
        raise MirrorFailure("MIRROR_MATTER_SET_DIVERGES", "mirrored matters equal the docket's matter list",
                            "re-run fetch")
    listed = docket_index(docket_bytes)
    for mid in ids:  # payload agreement, not only byte agreement
        check_matter_body(mid, (out / "matters" / _safe_name(mid)).read_bytes(), listed[mid])
    observed_at = check_observation(manifest, len(ids))
    return {"disposition": "MATCH", "matter_count": len(ids), "observed_at": observed_at,
            "observed_at_grade": OBSERVED_AT_GRADE, "unknown_states": unknown_states(listed)}


def check_observation(manifest: dict, n: int) -> str:
    """Observation metadata is present, well formed and consistent; it is still graded UNAUTHENTICATED."""
    errs = []
    observed, closed = manifest.get("observed_at"), manifest.get("snapshot_closed_at")
    t0, t1 = _http_date(observed), _http_date(closed)
    if t0 is None:
        errs.append(f"observed_at is an HTTP date (got {observed!r})")
    if t1 is None:
        errs.append(f"snapshot_closed_at is an HTTP date (got {closed!r})")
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
