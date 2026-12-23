"""Stage one verified registration in a fresh tree outside the checkout."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

import canonical_task_registration_transition as engine
import scope_seal_request_conformance as seals
import goal_scope_seal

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

    parsed = json.loads(effective)
    check_digest(parsed)
    if parsed.get("sealed_scope") and parsed["sealed_scope"]["schema"] != contract():
        raise ValueError("REGISTRATION_REQUEST_SCHEMA_INVALID")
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


def check_digest(request):
    seal = request.get("sealed_scope")
    if seal is None:
        return None
    digest = goal_scope_seal.digest(seal["scope"])
    if digest != seal["scope_digest"]:
        raise ValueError("GOAL_SCOPE_DIGEST_MISMATCH")
    return digest


def contract():
    schema = json.loads((ROOT / engine.REQUEST_SCHEMA_PATH).read_bytes())
    return schema["properties"]["sealed_scope"]["properties"]["schema"]["const"]


def inspect_request(request, tip, row):
    row["digest"] = check_digest(request)
    legacy = seals.needs_seal_repair(request)
    row["legacy"] = legacy
    if legacy:
        request, row["repairs"] = seals.repair(request)
    if request.get("sealed_scope") and request["sealed_scope"]["schema"] != contract():
        raise ValueError("REGISTRATION_REQUEST_SCHEMA_INVALID")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "request.json"
        path.write_bytes(engine.dump(request))
        result = engine.run("plan", path, ROOT)
        if legacy and result.get("failed_predicate") == seals.STALE_GENERATION:
            row["before_probe"] = seals.STALE_GENERATION
            request["observed_registry_generation"] = tip
            path.write_bytes(engine.dump(request))
            result = engine.run("plan", path, ROOT)
        if result["disposition"] != "ALLOW":
            row["outcome"] = result["failed_predicate"]
            return
        outputs, _ = engine.derive(ROOT, request)
        if result["derived_files"] != {p: engine.sha(data) for p, data in outputs.items()}:
            raise ValueError("DERIVATION_CHANGED")
        registry = json.loads(outputs[engine.REGISTRY])
        row["derived_row"] = next(t for t in registry["tasks"] if t["task_id"] == request["task_id"])
        row["outcome"] = "ALLOW"


def location_row(row, request, location):
    """Never planned, repaired or staged; the nested digest is recomputed for information."""
    nested = request["record"]["sealed_scope"]
    row.update(seal_location=location, repairs=[], legacy=False,
               nested_scope_digest_recomputes=isinstance(nested, dict) and seals.digest_holds({"sealed_scope": nested}),
               outcome=f"SEAL_LOCATION_NOT_IN_REPAIR_DOMAIN:{location}")
    return row


def survey(legacy_only=False):
    original = (ROOT / engine.REGISTRY).read_bytes()
    registry = json.loads(original)
    registered = {t["task_id"] for t in registry["tasks"]}
    rows = []
    for path in sorted(seals.REQUESTS.glob("*.json")):
        row = {"request": path.name}
        try:
            request = json.loads(path.read_bytes(), object_pairs_hook=unique)
            if request.get("task_id") in registered:
                continue
            location = seals.seal_location(request)
            if legacy_only and location in seals.LOCATION_STATUS:
                # Report only: a seal outside the root is out of the repair domain.
                rows.append(location_row(row, request, location))
                continue
            if legacy_only and seals.seal_status(request) == "MALFORMED":
                # Report only: a root seal present in a wrong shape is never read as absent.
                row.update(seal_status="MALFORMED", repairs=[], legacy=False,
                           outcome="SEAL_MALFORMED_NOT_IN_REPAIR_DOMAIN")
                rows.append(row)
                continue
            if legacy_only and not seals.needs_seal_repair(request):
                continue
            inspect_request(request, registry["generation"], row)
        except (KeyError, ValueError, AttributeError, TypeError) as exc:
            row["error_class"] = type(exc).__name__
            row["outcome"] = str(exc) if isinstance(exc, ValueError) and str(exc).isupper() else "REGISTRATION_REQUEST_SCHEMA_INVALID"
        rows.append(row)
    if (ROOT / engine.REGISTRY).read_bytes() != original:
        raise ValueError("REGISTRY_CHANGED_DURING_SURVEY")
    return {"generation": registry["generation"], "registry_sha256": engine.sha(original),
            "authority": "NONE", "dry_run": True, "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--repair-legacy", action="store_true",
                        help="apply bounded scope-seal conformance to the staged copy only")
    parser.add_argument("--dry-run", action="store_true", help="survey pending requests independently")
    parser.add_argument("--legacy-only", action="store_true", help="restrict survey to #3577 cohort; nested and malformed seals are listed report-only")
    args = parser.parse_args()
    if args.legacy_only and not args.dry_run:
        parser.error("--legacy-only requires --dry-run")
    if args.dry_run:
        if args.request or args.out or args.repair_legacy:
            parser.error("--dry-run is a separate mode")
        print(json.dumps(survey(args.legacy_only), sort_keys=True))
        return 0
    if not args.request or not args.out:
        parser.error("staging requires --request and --out")
    try:
        result = stage(args.request, args.out, args.repair_legacy)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        result = {"disposition": "FAIL_CLOSED", "detail": str(exc)}
    ok = result["disposition"] == "ALLOW"
    print(json.dumps(result, sort_keys=True), file=sys.stdout if ok else sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
