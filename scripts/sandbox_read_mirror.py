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

The mirror is a read copy, never the chamber. It confers no write, no position
and no determination, and the chamber chain stays authoritative. A mirrored
state is exactly as current as its manifest's ``observed_at``. Six-field form on
every failure.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BASE = "https://8374.stegverse.org/sandbox"
DEFAULT_OUT = ROOT / "data" / "sandbox-mirror"
MANIFEST = "MIRROR_MANIFEST.json"
SCHEMA = "stegverse.sandbox-read-mirror/v1"
ENTRYPOINT = "scripts/sandbox_read_mirror.py"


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


def _safe_name(matter_id: str) -> str:
    if not matter_id or "/" in matter_id or matter_id.startswith("."):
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


def matter_ids(docket_bytes: bytes) -> list[str]:
    try:
        docket = json.loads(docket_bytes)
        return sorted(m["matter_id"] for m in docket["matters"])
    except Exception as exc:
        raise MirrorFailure("DOCKET_NOT_PARSEABLE", "docket body is JSON with matters[].matter_id",
                            f"read the docket shape at the source ({exc})") from exc


def docket_index(docket_bytes: bytes) -> dict:
    """matter_id -> (state, positions) as the docket lists them."""
    docket = json.loads(docket_bytes)
    return {m["matter_id"]: (m.get("state"), m.get("positions")) for m in docket["matters"]}


def check_matter_body(mid: str, body: bytes, listed: tuple) -> None:
    """A matter body must be that matter, and agree with the docket's state and position count."""
    try:
        obj = json.loads(body)
        got_id, state, positions = obj["matter_id"], obj.get("state"), obj.get("positions")
    except Exception as exc:
        raise MirrorFailure("MATTER_BODY_NOT_A_MATTER", f"GET matter/{mid} returns a matter object",
                            f"the response is not a matter ({type(exc).__name__}); re-read at the source") from exc
    if got_id != mid:
        raise MirrorFailure("MATTER_BODY_WRONG_ID", f"matter/{mid} body carries matter_id {mid!r}",
                            f"body names {got_id!r}; report to the chamber operator")
    count = len(positions) if isinstance(positions, list) else positions
    if (state, count) != tuple(listed):
        raise MirrorFailure("MATTER_DOCKET_DRIFT",
                            f"matter/{mid} state and position count equal the docket's {tuple(listed)}",
                            f"body reads {(state, count)}; the chamber moved between reads, so re-run fetch")


def fetch(base: str, out: Path, get=_get) -> dict:
    docket_bytes, observed_at = get(f"{base}/docket")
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
    return {"disposition": "MATCH", "matter_count": len(ids), "observed_at": manifest.get("observed_at")}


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
                      "observed_at": result["observed_at"]}
        print(json.dumps(result, indent=2))
        return 0
    except MirrorFailure as f:
        print(json.dumps({"disposition": "FAIL_CLOSED", **f.fields}, indent=2))
        return 1


if __name__ == "__main__":
    sys.exit(main())
