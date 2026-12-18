"""Stage one verified registration in a fresh tree outside the checkout."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

import canonical_task_registration_transition as engine
import scope_seal_request_conformance as seals

ROOT = Path(__file__).resolve().parents[1]


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate field: {key}")
        result[key] = value
    return result


def stage(source, output, repair=False):
    output = output.resolve()
    if ROOT in output.parents or output == ROOT or output.exists():
        raise ValueError("use a new directory outside the checkout")
    raw = source.read_bytes()
    request = json.loads(raw, object_pairs_hook=unique)
    effective = raw
    changes = []
    if repair:
        if not seals.needs_seal_repair(request) or not seals.digest_holds(request):
            raise ValueError("expected a known legacy seal with matching scope digest")
        fixed, changes = seals.repair(request)
        effective = json.dumps(fixed, indent=2, ensure_ascii=False).encode() + b"\n"

    report = {"source_sha256": engine.sha(raw), "repairs": changes, "authority": "NONE"}
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        work = Path(tmp)
        manifest = work / "request.json"
        manifest.write_bytes(effective)
        tree = work / "candidate"
        for mode in ("plan", "apply", "verify"):
            receipt = engine.run(mode, manifest, ROOT, tree)
            if receipt["disposition"] != "ALLOW":
                return receipt
            report[mode] = receipt
            if receipt["derived_files"] != report["plan"]["derived_files"]:
                raise ValueError("derivation changed between phases")
        for path, digest in report["plan"]["derived_files"].items():
            if engine.sha((tree / path).read_bytes()) != digest:
                raise ValueError(f"readback mismatch: {path}")

        report["disposition"] = "ALLOW"
        evidence = work / "receipt.json"
        evidence.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        # Exclusive creation prevents replacement of another operator's output.
        output.mkdir()
        manifest.rename(output / manifest.name)
        tree.rename(output / tree.name)
        evidence.rename(output / evidence.name)  # publish success last
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--repair-legacy", action="store_true",
                        help="apply bounded scope-seal conformance to the staged copy only")
    args = parser.parse_args()
    try:
        result = stage(args.request, args.out, args.repair_legacy)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        result = {"disposition": "FAIL_CLOSED", "detail": str(exc)}
    ok = result["disposition"] == "ALLOW"
    print(json.dumps(result, sort_keys=True), file=sys.stdout if ok else sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
