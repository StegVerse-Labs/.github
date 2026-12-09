#!/usr/bin/env python3
"""Reproduce the three committed fixture derivations from pinned source files.

Offline by default. --download retrieves only the exact allowlisted provider
objects into a caller-selected cache and checks their full digests first.
Never runs archive contents or extracts paths supplied by an archive.
"""
import argparse
import json
import struct
import urllib.request
import zipfile
from pathlib import Path

try:
    from . import dfir_fixture_pilot as pilot
except ImportError:
    import dfir_fixture_pilot as pilot

ALLOWLIST = {
    "nitroba.pcap": ("https://digitalcorpora.s3.amazonaws.com/corpora/scenarios/2008-nitroba/nitroba.pcap",
                     "2b77a9eaefc1d6af163d1ba793c96dbccacb04e6befdf1a0b01f8c67553ec2fb", 56180821),
    "internaldns_logs.zip": ("https://digitalcorpora.s3.amazonaws.com/corpora/scenarios/2020-linux-threat-analysis/Stage2/internaldns_logs.zip",
                             "63a0f1928b15e52f178db52c33e2aaaf7f75046a62149e01a0ead42262bf4c49", 1741837),
    "nps-2010-emails.zip": ("https://digitalcorpora.s3.amazonaws.com/corpora/drives/nps-2010-emails/nps-2010-emails.zip",
                           "94d84f69f39eb418be16085426a1719e01f696568c37e7523f4254f5ece2807d", 475856),
}


def selected_pcap(source, indices):
    pilot.require(source[:4] == b"\xd4\xc3\xb2\xa1" and len(source) >= 24,
                  "SOURCE_FORMAT_CHANGED", "expected little-endian microsecond PCAP")
    offset, index, records, mapping = 24, 0, [], []
    while index < max(indices):
        pilot.require(offset+16 <= len(source), "SOURCE_FORMAT_CHANGED", "record header")
        length = struct.unpack_from("<I", source, offset+8)[0]
        pilot.require(offset+16+length <= len(source), "SOURCE_FORMAT_CHANGED", "record length")
        index += 1
        if index in indices:
            records.append(source[offset:offset+16+length])
            mapping.append({"fixture_record": len(records), "source_record": index,
                            "source_byte_offset": offset, "source_record_byte_length": 16+length})
        offset += 16+length
    return source[:24]+b"".join(records), mapping


def verify_derivations(manifest_path, source_dir, download=False):
    path, cache = Path(manifest_path), Path(source_dir)
    manifest = pilot.load_json(path)
    pilot.validate_manifest(manifest)
    results = []
    for fixture in manifest["fixtures"]:
        source = fixture["source"]
        name = source.get("file")
        pilot.require(isinstance(name, str) and name in ALLOWLIST, "SOURCE_NOT_ALLOWLISTED", str(name))
        url, expected, size = ALLOWLIST[name]
        pilot.require((source["source_url"], source["sha256"], source["byte_length"]) ==
                      (url, expected, size), "SOURCE_PIN_CHANGED", name)
        original = cache / name
        if download and not original.exists():
            cache.mkdir(parents=True, exist_ok=True)
            # Buffer is bounded by the declared source object's exact size.
            with urllib.request.urlopen(url, timeout=30) as response:
                pilot.require(response.geturl() == url, "SOURCE_REDIRECT_REFUSED", name)
                data = response.read(size+1)
            pilot.require(len(data) == size and pilot.digest(data) == expected,
                          "SOURCE_DIGEST_MISMATCH", name)
            with original.open("xb") as out:
                out.write(data)
        pilot.require(original.exists() and not original.is_symlink(), "SOURCE_MISSING", name)
        pilot.require(original.stat().st_size == size, "SOURCE_DIGEST_MISMATCH", name)
        data = original.read_bytes()
        pilot.require(pilot.digest(data) == expected, "SOURCE_DIGEST_MISMATCH", name)
        derivation = fixture["derivation"]
        if derivation["operation"] == "pcap_select_records":
            derived, mapping = selected_pcap(data, derivation["record_indices"])
            pilot.require(mapping == derivation["source_mapping"], "DERIVATION_MAPPING_MISMATCH", name)
        else:
            with zipfile.ZipFile(original) as archive:
                info = archive.getinfo(derivation["member"])
                pilot.require(0 < info.file_size <= pilot.MAX_BYTES,
                              "RESOURCE_LIMIT", "archive member exceeds fixture budget")
                derived = archive.read(info)
        committed = pilot.read_fixture(path.parent, fixture)
        pilot.require(derived == committed, "DERIVATION_MISMATCH", fixture["fixture_id"])
        results.append({"fixture_id": fixture["fixture_id"], "source_sha256": expected,
                        "source_bytes": size, "derived_sha256": pilot.digest(derived),
                        "derived_bytes": len(derived), "byte_equal_to_committed_fixture": True})
    return {"schema": "stegverse.dfir-fixture-derivation/v1", "authority_effect": "NONE",
            "disposition": "PASS", "download_requested": download, "fixtures": results,
            "source_authentication_boundary": "TLS_AND_RETRIEVED_DIGEST;ONLY_NITROBA_HAS_SEPARATELY_PUBLISHED_SHA256"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", required=True)
    p.add_argument("--source-dir", required=True)
    p.add_argument("--download", action="store_true")
    args = p.parse_args()
    try:
        result = verify_derivations(args.manifest, args.source_dir, args.download)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        result = pilot.refusal_record(exc if isinstance(exc, pilot.Refusal) else
                                      pilot.Refusal("SOURCE_DERIVATION_FAILED", type(exc).__name__))
    print(json.dumps(result, indent=2)+"\n", end="")
    return int(result["disposition"] != "PASS")


if __name__ == "__main__":
    raise SystemExit(main())
