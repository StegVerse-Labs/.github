#!/usr/bin/env python3
"""Bounded F08 source export; no network, execution, signing, credentials or authority."""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import stat
import sys
import zipfile
from pathlib import Path, PurePosixPath

SCHEMA = "stegverse.f08.source-custody-export/v1"
TASK = "OFFLOAD-F08-MACHINE-ECONOMY-ENDPOINT"
REQUIRED = {"endpoint.py", "public_proxy.py", "x402_specimen.py", "install.sh"}
SUFFIXES = {".py", ".sh", ".toml", ".txt", ".md", ".yaml", ".yml"}
DENY_PART = re.compile(r"(^\.|receipt|secret|credential|(?:^|[_-])key(?:[_.-]|$)|token|wallet|signer|relayer|payer|config|env|state|vault|skap)", re.I)
SECRET_PATTERNS = [
    re.compile(rb"-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----"),
    re.compile(rb"\b(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{30,}|sk-(?:proj-)?[A-Za-z0-9_-]{20,}|AKIA[A-Z0-9]{16})\b"),
    re.compile(rb"(?i)(?:private[_ -]?key|api[_ -]?key|access[_ -]?token|client[_ -]?secret|password|mnemonic|bearer[_ -]?token)\s*[=:]\s*['\"][^'\"]{12,}['\"]"),
    re.compile(rb"(?i)authorization\s*[:=]\s*['\"]bearer\s+[^'\"]{12,}['\"]"),
]
MAX_FILE = 2 * 1024 * 1024
MAX_TOTAL = 16 * 1024 * 1024
MAX_FILES = 64

class SafetyError(ValueError):
    pass

def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=True) + "\n").encode()

def digest(data):
    return hashlib.sha256(data).hexdigest()

def path_ok(name):
    if not isinstance(name, str) or not name or "\\" in name or "\x00" in name:
        raise SafetyError("invalid path")
    p = PurePosixPath(name)
    if p.is_absolute() or p.as_posix() != name or ".." in p.parts or "." in p.parts:
        raise SafetyError("noncanonical path")
    if any(DENY_PART.search(x) for x in p.parts) or p.suffix.lower() not in SUFFIXES:
        raise SafetyError("excluded path")
    return p

def examine(data):
    if len(data) > MAX_FILE:
        raise SafetyError("source file too large")
    try:
        data.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        raise SafetyError("non-UTF-8 source")
    if b"\0" in data or any(p.search(data) for p in SECRET_PATTERNS):
        raise SafetyError("potential secret; custody review required")

def read_source(root, name):
    p = path_ok(name)
    cur = root
    for piece in p.parts:
        cur = cur / piece
        if cur.is_symlink():
            raise SafetyError("symlink excluded")
    try:
        fd = os.open(cur, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise SafetyError("unavailable source")
    with os.fdopen(fd, "rb") as f:
        before = os.fstat(f.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size > MAX_FILE:
            raise SafetyError("nonregular or oversized source")
        data = f.read(MAX_FILE + 1)
        after = os.fstat(f.fileno())
        if (before.st_size, before.st_mtime_ns, before.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino):
            raise SafetyError("source changed during read")
    examine(data)
    return data

def export(root, output, files, running_revision, observation_utc):
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise SafetyError("source root unavailable or symlink")
    if not isinstance(files, list) or len(files) != len(set(files)) or len(files) > MAX_FILES or not REQUIRED <= set(files):
        raise SafetyError("explicit allowlist missing required source, excessive or duplicate paths")
    if not isinstance(running_revision, str) or not re.fullmatch(r"[0-9a-fA-F]{40}|[0-9a-fA-F]{64}", running_revision):
        raise SafetyError("immutable running revision hash required")
    try:
        when = dt.datetime.fromisoformat(observation_utc.replace("Z", "+00:00"))
        if when.tzinfo is None or when.utcoffset() != dt.timedelta(0):
            raise ValueError()
    except (ValueError, AttributeError):
        raise SafetyError("UTC observation timestamp required")
    captured = {name: read_source(root, name) for name in sorted(files)}
    if sum(map(len, captured.values())) > MAX_TOTAL:
        raise SafetyError("source bundle too large")
    manifest = {
        "schema": SCHEMA, "task_id": TASK,
        "authority_effect": "NONE_UNSIGNED_SOURCE_CARRIAGE_ONLY",
        "claimed_running_revision": running_revision.lower(),
        "claimed_observation_utc": when.isoformat(),
        "owner_authenticated_receipt_ref": None,
        "owner_review_required_before_publication": True,
        "file_hashes": [{"path": name, "bytes": len(data), "sha256": digest(data)} for name, data in captured.items()],
    }
    if Path(output).exists():
        raise SafetyError("will not overwrite output")
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", canonical(manifest))
        for name, data in captured.items():
            archive.writestr("source/" + name, data)
    return manifest

def verify(path):
    with zipfile.ZipFile(path, "r") as archive:
        rows = archive.infolist()
        names = [row.filename for row in rows]
        if len(names) != len(set(names)) or len(names) > MAX_FILES + 1 or "manifest.json" not in names:
            raise SafetyError("archive membership invalid")
        if sum(row.file_size for row in rows) > MAX_TOTAL + 65536 or any(row.file_size > MAX_FILE for row in rows):
            raise SafetyError("archive exceeds bounds")
        manifest_raw = archive.read("manifest.json")
        manifest = json.loads(manifest_raw)
        if manifest_raw != canonical(manifest):
            raise SafetyError("manifest is not canonical")
        if (manifest.get("schema") != SCHEMA or manifest.get("task_id") != TASK
                or manifest.get("authority_effect") != "NONE_UNSIGNED_SOURCE_CARRIAGE_ONLY"
                or manifest.get("owner_authenticated_receipt_ref") is not None):
            raise SafetyError("invalid manifest or attempted authority assertion")
        revision = manifest.get("claimed_running_revision")
        if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", revision):
            raise SafetyError("invalid claimed source revision")
        try:
            when = dt.datetime.fromisoformat(manifest["claimed_observation_utc"])
            if when.tzinfo is None or when.utcoffset() != dt.timedelta(0):
                raise ValueError()
        except (KeyError, TypeError, ValueError):
            raise SafetyError("invalid claimed observation timestamp")
        files = manifest.get("file_hashes")
        if not isinstance(files, list):
            raise SafetyError("missing manifest entries")
        expected = [item["path"] for item in files]
        if len(expected) != len(set(expected)) or not REQUIRED <= set(expected):
            raise SafetyError("invalid manifest membership")
        if set(names) != {"manifest.json"} | {"source/" + n for n in expected}:
            raise SafetyError("unlisted or missing archive member")
        for item in files:
            path_ok(item["path"])
            data = archive.read("source/" + item["path"])
            examine(data)
            if item["bytes"] != len(data) or item["sha256"] != digest(data):
                raise SafetyError("file digest or size mismatch")
        return {"disposition":"BYTE_MATCH_ONLY", "task_id":TASK, "files_verified":len(files),
                "source_manifest_sha256":digest(canonical(manifest)),
                "endpoint_sha256":next(x["sha256"] for x in files if x["path"] == "endpoint.py"),
                "owner_authentication":"NOT_VERIFIED", "active_source_custody":"NOT_VERIFIED",
                "admission":"NOT_GRANTED", "claim_fence":"NOT_GRANTED", "operation":"NOT_EXECUTED"}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="mode", required=True)
    a = sub.add_parser("export")
    a.add_argument("--root", required=True)
    a.add_argument("--output", required=True)
    a.add_argument("--allowlist", required=True, help="JSON array; explicit reviewed source paths only")
    a.add_argument("--running-revision", required=True, help="owner-observed immutable running revision hash; not authenticated by this tool")
    a.add_argument("--observation-utc", required=True)
    v = sub.add_parser("verify")
    v.add_argument("archive")
    args = p.parse_args()
    try:
        result = export(args.root, args.output, json.loads(Path(args.allowlist).read_text()), args.running_revision, args.observation_utc) if args.mode == "export" else verify(args.archive)
    except (SafetyError, OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile) as e:
        print(json.dumps({"disposition":"NON_ALLOW", "reason":str(e) if isinstance(e, SafetyError) else "invalid or unavailable input"}))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0

if __name__ == "__main__":
    sys.exit(main())
