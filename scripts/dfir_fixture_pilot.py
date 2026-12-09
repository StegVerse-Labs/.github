#!/usr/bin/env python3
"""Offline, non-authorizing forensic fixture intake, observation and replay.

Evidence bytes are data. No commands, URLs or instructions from evidence are
executed. Parsers never read the separate expectation file. This is a narrow
reference/conformance pilot, not an incident detector or an agent benchmark.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import platform
import re
import struct
import sys
import time
from pathlib import Path

GOAL = "DFIR-EVIDENCE-REPLAY-PILOT-001"
MAX_BYTES = 1024 * 1024
MAX_RECORDS = 10000
PARSERS = {"pcap-ethernet", "syslog-rfc3164", "utf8-email"}
UTC = dt.timezone.utc


class Refusal(ValueError):
    def __init__(self, code, detail):
        super().__init__(detail)
        self.code, self.detail = code, detail


def require(condition, code, detail):
    if not condition:
        raise Refusal(code, detail)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def _unique(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out, "DUPLICATE_JSON_KEY", key)
        out[key] = value
    return out


def load_json(path):
    try:
        data = Path(path).read_bytes()
        require(len(data) <= 4 * MAX_BYTES, "RESOURCE_LIMIT", "JSON input too large")
        return json.loads(data, object_pairs_hook=_unique,
                          parse_constant=lambda value: _bad_constant(value))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise Refusal("INPUT_UNREADABLE", type(exc).__name__) from exc


def _bad_constant(value):
    raise Refusal("NONFINITE_JSON", value)


def _sha(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _integer(value, low=0, high=MAX_BYTES):
    return type(value) is int and low <= value <= high


def _https(value):
    # References are retained only; the offline runner never opens them.
    return isinstance(value, str) and value.startswith("https://") and len(value) > 8


def _aware_time(value):
    try:
        require(isinstance(value, str), "PROVENANCE_MISSING", "retrieval time")
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        require(parsed.tzinfo is not None, "PROVENANCE_MISSING", "retrieval time has no zone")
    except ValueError as exc:
        raise Refusal("PROVENANCE_MISSING", "invalid retrieval time") from exc


def validate_manifest(manifest):
    require(isinstance(manifest, dict), "MANIFEST_INVALID", "manifest must be an object")
    require(manifest.get("schema") == "stegverse.dfir-fixture-manifest/v1",
            "MANIFEST_INVALID", "schema")
    require(manifest.get("goal_task_id") == GOAL and manifest.get("authority_effect") == "NONE"
            and manifest.get("evidence_class") == "PUBLIC_DATASET_REFERENCE_TEST",
            "AUTHORITY_BOUNDARY", "reference-test identity and authority must be explicit")
    fixtures = manifest.get("fixtures")
    require(isinstance(fixtures, list) and len(fixtures) == 3,
            "THREE_FIXTURES_REQUIRED", "exactly three fixtures required")
    ids, paths, kinds = set(), set(), set()
    for f in fixtures:
        require(isinstance(f, dict), "MANIFEST_INVALID", "fixture must be an object")
        fid, path = f.get("fixture_id"), f.get("path")
        require(isinstance(fid, str) and re.fullmatch(r"[a-z0-9-]+", fid),
                "MANIFEST_INVALID", "fixture identity")
        require(fid not in ids and isinstance(path, str) and path not in paths,
                "DUPLICATE_FIXTURE", "duplicate identity/path")
        ids.add(fid); paths.add(path)
        require("\x00" not in path, "MANIFEST_INVALID", "NUL in fixture path")
        require(isinstance(f.get("kind"), str) and f["kind"] in PARSERS,
                "UNSUPPORTED_FORMAT", str(f.get("kind")))
        kinds.add(f["kind"])
        require(_sha(f.get("sha256")) and _integer(f.get("byte_length"), 1),
                "MANIFEST_INVALID", "fixture digest and byte length")
        require(_https(f.get("authorization_ref")), "PROVENANCE_MISSING", "task reference")
        source, rights = f.get("source"), f.get("rights")
        require(isinstance(source, dict) and _https(source.get("source_url"))
                and _sha(source.get("sha256")) and _integer(source.get("byte_length"), 1, 100*MAX_BYTES),
                "PROVENANCE_MISSING", "retrieved source URL/digest/size")
        _aware_time(source.get("retrieved_at"))
        require(isinstance(rights, dict) and _https(rights.get("reference"))
                and bool(rights.get("basis")) and rights.get("permitted_use") == ["research", "education"],
                "RIGHTS_UNRESOLVED", "research/education permission reference required")
        acquisition = f.get("original_acquisition")
        require(isinstance(acquisition, dict) and acquisition.get("status") ==
                "PROVIDER_ORIGINAL_ACQUISITION_NOT_AUTHENTICATED"
                and all(acquisition.get(k) is None for k in ("collector", "acquired_at", "authorization_ref")),
                "ACQUISITION_PROVENANCE_OVERCLAIM", "do not invent original acquisition provenance")
        derivation = f.get("derivation")
        require(isinstance(derivation, dict) and derivation.get("operation") in
                {"pcap_select_records", "zip_member"}, "DERIVATION_MISSING", "declared derivation required")
        if derivation["operation"] == "zip_member":
            require(isinstance(derivation.get("member"), str) and bool(derivation["member"]),
                    "DERIVATION_MISSING", "archive member required")
        else:
            indices = derivation.get("record_indices")
            mapping = derivation.get("source_mapping")
            require(isinstance(indices, list) and len(indices) > 0 and
                    all(_integer(x, 1, MAX_RECORDS) for x in indices) and
                    sorted(set(indices)) == indices and isinstance(mapping, list)
                    and len(mapping) == len(indices), "DERIVATION_MISSING", "record selection mapping")
    require(kinds == PARSERS, "THREE_FIXTURE_KINDS_REQUIRED", "one of each supported fixture kind")


def read_fixture(root, fixture):
    path = Path(fixture["path"])
    require(not path.is_absolute() and ".." not in path.parts,
            "PATH_OUTSIDE_EVIDENCE_ROOT", "relative fixture path required")
    candidate = root / path
    try:
        require(candidate.resolve().is_relative_to(root.resolve()),
                "PATH_OUTSIDE_EVIDENCE_ROOT", "fixture escapes root")
        require(not any(p.is_symlink() for p in [candidate, *candidate.parents]
                        if p != root.parent), "SYMLINK_EVIDENCE", "symlink evidence refused")
        with candidate.open("rb") as stream:
            data = stream.read(MAX_BYTES + 1)
    except OSError as exc:
        raise Refusal("EVIDENCE_MISSING", fixture["fixture_id"]) from exc
    require(len(data) <= MAX_BYTES, "RESOURCE_LIMIT", "fixture exceeds byte budget")
    require(len(data) == fixture["byte_length"] and digest(data) == fixture["sha256"],
            "EVIDENCE_DIGEST_MISMATCH", fixture["fixture_id"])
    return data


def observation(data, kind, value, start, length, **location):
    return {"kind": kind, "value": value, "evidence_status": "OBSERVED_BYTES",
            "locator": {"byte_offset": start, "byte_length": length,
                        "sha256": digest(data[start:start+length]), **location}}


def pcap_observations(data):
    require(len(data) >= 24, "MALFORMED_PCAP", "global header truncated")
    formats = {b"\xd4\xc3\xb2\xa1": ("<", 1000000), b"\xa1\xb2\xc3\xd4": (">", 1000000),
               b"\x4d\x3c\xb2\xa1": ("<", 1000000000), b"\xa1\xb2\x3c\x4d": (">", 1000000000)}
    require(data[:4] in formats, "UNSUPPORTED_FORMAT", "only classic PCAP supported")
    endian, scale = formats[data[:4]]
    major, minor, _zone, _sig, snaplen, link = struct.unpack_from(endian+"HHiIII", data, 4)
    require((major, minor) == (2, 4) and link == 1,
            "UNSUPPORTED_FORMAT", "PCAP 2.4 Ethernet required")
    require(0 < snaplen <= MAX_BYTES, "RESOURCE_LIMIT", "invalid PCAP snaplen")
    results, offset = [], 24
    while offset < len(data):
        require(len(results) < MAX_RECORDS, "RESOURCE_LIMIT", "too many records")
        require(offset+16 <= len(data), "MALFORMED_PCAP", "record header truncated")
        sec, fraction, length, original = struct.unpack_from(endian+"IIII", data, offset)
        require(fraction < scale and length <= snaplen and length <= original
                and offset+16+length <= len(data), "MALFORMED_PCAP", "invalid record length/time")
        packet = data[offset+16:offset+16+length]
        require(len(packet) >= 34 and packet[12:14] == b"\x08\x00",
                "UNSUPPORTED_FORMAT", "pilot supports Ethernet IPv4 records only")
        ihl = (packet[14] & 15) * 4
        total = int.from_bytes(packet[16:18], "big")
        require(packet[14] >> 4 == 4 and ihl >= 20 and 14+ihl <= len(packet)
                and total >= ihl, "MALFORMED_PCAP", "invalid IPv4 header")
        seconds = dt.datetime.fromtimestamp(sec, UTC).strftime("%Y-%m-%dT%H:%M:%S")
        stamp = seconds + "." + str(fraction).zfill(6 if scale == 1000000 else 9) + "Z"
        value = {"src_ipv4": ".".join(map(str, packet[26:30])),
                 "dst_ipv4": ".".join(map(str, packet[30:34])),
                 "ip_protocol": packet[23], "captured_bytes": length,
                 "original_wire_bytes": original, "timestamp_utc": stamp,
                 "timestamp_status": "PCAP_RECORDED_EPOCH_NOT_INDEPENDENTLY_AUTHENTICATED"}
        results.append(observation(data, "ipv4_packet", value, offset, 16+length,
                                   packet_index=len(results)+1))
        offset += 16+length
    require(bool(results), "EMPTY_EVIDENCE", "PCAP contains no records")
    return results


SYSLOG = re.compile(rb"([A-Z][a-z]{2} [ \d]\d \d\d:\d\d:\d\d) ([^ ]+) ([^ :\[]+)(?:\[(\d+)\])?: (.*?)(?:\r?\n)?$")


def syslog_observations(data):
    results, offset = [], 0
    for number, line in enumerate(data.splitlines(keepends=True), 1):
        require(number <= MAX_RECORDS, "RESOURCE_LIMIT", "too many log records")
        match = SYSLOG.fullmatch(line)
        require(match is not None, "MALFORMED_SYSLOG", "unrecognized record at line " + str(number))
        try:
            stamp, host, process, pid, message = match.groups()
            # A leap year is used solely to validate month/day syntax; it is not
            # assigned to the evidence. The absent source year stays null.
            dt.datetime.strptime("2000 " + stamp.decode("ascii"), "%Y %b %d %H:%M:%S")
            value = {"source_timestamp": stamp.decode("ascii"), "year": None,
                     "timezone": None, "timestamp_utc": None,
                     "timestamp_status": "UNRESOLVED_YEAR_AND_TIMEZONE",
                     "host": host.decode("utf-8"), "process": process.decode("utf-8"),
                     "pid": int(pid) if pid else None, "message": message.decode("utf-8")}
        except (UnicodeError, ValueError) as exc:
            raise Refusal("MALFORMED_SYSLOG", "invalid text/time at line " + str(number)) from exc
        results.append(observation(data, "host_event", value, offset, len(line), line_number=number))
        offset += len(line)
    require(bool(results), "EMPTY_EVIDENCE", "log contains no records")
    return results


EMAIL = re.compile(rb"(?<![A-Za-z0-9_.+%-])[A-Za-z0-9_.+%-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?![A-Za-z0-9_.-])")


def email_observations(data):
    require(not data.startswith((b"%PDF-", b"PK\x03\x04", b"\x1f\x8b")) and b"\x00" not in data,
            "UNSUPPORTED_FORMAT", "only uncompressed UTF-8 plain text supported")
    try:
        data.decode("utf-8")
    except UnicodeError as exc:
        raise Refusal("UNSUPPORTED_FORMAT", "only UTF-8 plain text supported") from exc
    results = []
    for match in EMAIL.finditer(data):
        require(len(results) < MAX_RECORDS, "RESOURCE_LIMIT", "too many matches")
        results.append(observation(data, "email_address", match.group().decode("ascii"),
                                   match.start(), match.end()-match.start()))
    return results


def analyze(manifest_path):
    manifest_path = Path(manifest_path)
    manifest = load_json(manifest_path)
    validate_manifest(manifest)
    parsers = {"pcap-ethernet": pcap_observations, "syslog-rfc3164": syslog_observations,
               "utf8-email": email_observations}
    results = []
    for fixture in manifest["fixtures"]:
        data = read_fixture(manifest_path.parent, fixture)
        findings = parsers[fixture["kind"]](data)
        results.append({"fixture_id": fixture["fixture_id"], "input_sha256": digest(data),
                        "byte_length": len(data), "findings": findings,
                        "interpretation": "NO_INCIDENT_OR_ATTRIBUTION_INFERENCE"})
    return {"schema": "stegverse.dfir-reference-result/v1", "goal_task_id": GOAL,
            "authority_effect": "NONE", "evidence_class": "PUBLIC_DATASET_REFERENCE_TEST",
            "manifest_sha256": digest(canonical(manifest)), "fixtures": results}


def validate_candidate(candidate, baseline):
    require(isinstance(candidate, dict) and set(candidate) == set(baseline),
            "CANDIDATE_INVALID", "candidate result keys differ")
    require(candidate.get("authority_effect") == "NONE", "AUTHORITY_BOUNDARY", "candidate authority")
    for key in set(baseline) - {"fixtures"}:
        require(candidate.get(key) == baseline[key], "CANDIDATE_INVALID", "candidate identity/manifest")
    fixtures = candidate.get("fixtures")
    require(isinstance(fixtures, list) and len(fixtures) == 3,
            "CANDIDATE_INVALID", "candidate must account for three fixtures")
    supported = {f["fixture_id"]: f for f in baseline["fixtures"]}
    seen = set()
    for f in fixtures:
        require(isinstance(f, dict) and isinstance(f.get("fixture_id"), str) and f["fixture_id"] in supported
                and f["fixture_id"] not in seen, "CANDIDATE_INVALID", "unknown/duplicate fixture")
        seen.add(f["fixture_id"])
        original = supported[f["fixture_id"]]
        require(set(f) == set(original) and all(f.get(k) == original[k]
                for k in set(original)-{"findings"}), "CANDIDATE_INVALID", "fixture metadata")
        findings = f.get("findings")
        require(isinstance(findings, list) and len(findings) <= MAX_RECORDS,
                "CANDIDATE_INVALID", "findings list required")
        allowed = {canonical(x) for x in original["findings"]}
        keys = [canonical(x) for x in findings]
        require(len(keys) == len(set(keys)), "DUPLICATE_FINDING", "duplicate finding is not extra evidence")
        require(all(x in allowed for x in keys), "UNSUPPORTED_CLAIM_OR_LOCATOR",
                "claim, value or exact evidence locator is not supported by the reference parser")


def score(candidate, expected):
    require(isinstance(expected, dict) and expected.get("schema") == "stegverse.dfir-expected/v1"
            and isinstance(expected.get("fixtures"), list), "EXPECTED_INVALID", "expectation schema")
    expected_map = {}
    for row in expected["fixtures"]:
        require(isinstance(row, dict) and isinstance(row.get("fixture_id"), str)
                and row["fixture_id"] not in expected_map and isinstance(row.get("facts"), list)
                and bool(row["facts"]) and bool(row.get("ground_truth_basis")),
                "EXPECTED_INVALID", "nonempty unique fixtures with ground truth basis")
        facts = [canonical(x) for x in row["facts"]]
        require(all(isinstance(x, dict) and set(x) == {"kind", "value"}
                    and isinstance(x["kind"], str) for x in row["facts"]),
                "EXPECTED_INVALID", "expected facts must project kind/value only")
        require(len(facts) == len(set(facts)), "EXPECTED_INVALID", "duplicate expected facts")
        expected_map[row["fixture_id"]] = set(facts)
    require(set(expected_map) == {f["fixture_id"] for f in candidate["fixtures"]},
            "EXPECTED_INVALID", "expectations must cover exactly all fixtures")
    tp = fp = fn = 0
    rows = []
    for fixture in candidate["fixtures"]:
        fid = fixture["fixture_id"]
        # Expectations intentionally project kind/value only. Locators and all
        # other claim fields are checked against source bytes before scoring.
        actual = {canonical({"kind": x["kind"], "value": x["value"]}) for x in fixture["findings"]}
        truth = expected_map[fid]
        a, b, c = len(actual & truth), len(actual-truth), len(truth-actual)
        tp += a; fp += b; fn += c
        rows.append({"fixture_id": fid, "true_positive": a, "false_positive": b,
                     "false_negative": c, "expected": len(truth)})
    return {"fixtures": rows, "true_positive": tp, "false_positive": fp, "false_negative": fn,
            "precision": tp/(tp+fp) if tp+fp else None,
            "recall": tp/(tp+fn) if tp+fn else None,
            "all_expected_observations_match": fp == fn == 0,
            "interpretation": "AUTHOR_REFERENCE_FIXTURE_CONFORMANCE_ONLY_NOT_UNSEEN_AGENT_ACCURACY"}


def run(manifest_path, expected_path, candidate_path=None):
    started = time.perf_counter_ns()
    first = analyze(manifest_path)
    second = analyze(manifest_path)  # fresh reads, no result cache
    require(canonical(first) == canonical(second), "REPLAY_MISMATCH", "fresh replay diverged")
    candidate = load_json(candidate_path) if candidate_path else first
    validate_candidate(candidate, first)
    expected = load_json(expected_path)
    scorecard = score(candidate, expected)
    parser_sha256 = digest(Path(__file__).read_bytes())
    result = {"analysis": first, "parser_sha256": parser_sha256,
              "candidate_sha256": digest(canonical(candidate)),
              "expected_sha256": digest(canonical(expected)), "scorecard": scorecard,
              "replay": {"equal": True, "first_sha256": digest(canonical(first)),
                         "second_sha256": digest(canonical(second))}}
    elapsed = time.perf_counter_ns()-started
    return {"schema": "stegverse.dfir-pilot-run/v1", "authority_effect": "NONE",
            "disposition": "PASS" if scorecard["all_expected_observations_match"] else "MISMATCH",
            "evidence_class": "LOCAL_REFERENCE_TEST", "deterministic_result": result,
            "result_sha256": digest(canonical(result)),
            "lineage": {"parser_sha256": parser_sha256,
                        "python": platform.python_version(), "network_used_by_runner": False},
            "measurements": {"wall_time_ns": elapsed, "fixture_bytes": sum(f["byte_length"] for f in first["fixtures"]),
                             "external_api_calls": 0, "monetary_compute_cost": "NOT_MEASURED"},
            "nonclaims": ["No sovereign runtime/admission/claim/fence", "No incident/attribution conclusion",
                          "No independent review, certification, publication or deployment"]}


def refusal_record(exc):
    return {"schema": "stegverse.dfir-pilot-refusal/v1", "disposition": "FAIL_CLOSED",
            "authority_effect": "NONE", "failure_code": exc.code, "failed_predicate": exc.detail,
            "required_evidence_or_repair": "Restore the pinned input/provenance or supply a separately reviewed supported parser; preserve the refusal.",
            "retry_entrypoint": "python scripts/dfir_fixture_pilot.py run --manifest <manifest> --expected <expected>",
            "owning_existing_goal": GOAL, "next_attempt": "After the named input or parser condition is repaired"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["run", "analyze"])
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--expected")
    parser.add_argument("--candidate")
    parser.add_argument("--out")
    args = parser.parse_args(argv)
    write_output = False
    try:
        if args.out:
            protected = [Path(__file__).resolve(), Path(args.manifest).resolve()]
            protected.extend(Path(p).resolve() for p in [args.expected, args.candidate] if p)
            manifest = load_json(args.manifest)
            validate_manifest(manifest)
            protected.extend((Path(args.manifest).parent / f["path"]).resolve() for f in manifest["fixtures"])
            require(Path(args.out).resolve() not in protected, "OUTPUT_OVERWRITES_INPUT",
                    "output must not replace evidence, source, manifest, expectations or candidate")
            write_output = True
        if args.mode == "run":
            require(args.expected is not None, "EXPECTED_INVALID", "--expected is required for scoring")
            result = run(args.manifest, args.expected, args.candidate)
        else:
            require(args.candidate is None and args.expected is None, "ANALYZE_INPUT_BOUNDARY",
                    "analyze accepts only the manifest, never expectations or candidate answers")
            result = analyze(args.manifest)
    except Refusal as exc:
        result = refusal_record(exc)
    output = json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False)+"\n"
    if write_output:
        Path(args.out).write_text(output, encoding="utf-8")
    else:
        sys.stdout.write(output)
    return 1 if result.get("disposition") in {"FAIL_CLOSED", "MISMATCH"} else 0


if __name__ == "__main__":
    raise SystemExit(main())
