#!/usr/bin/env python3
"""Stage a governed registration and expose its registry delta for lane readback."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import canonical_task_registration_transition as engine
import derive_registry_candidate as candidate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--repair-legacy", action="store_true")
    args = parser.parse_args()
    try:
        before_bytes = (ROOT / engine.REGISTRY).read_bytes()
        before = json.loads(before_bytes)
        report = candidate.stage(args.request, args.out, args.repair_legacy)
        if report["disposition"] != "ALLOW":
            print(json.dumps(report, sort_keys=True), file=sys.stderr)
            return 1
        evidence = report["verify"]["evidence"]
        after_bytes = (args.out / "candidate" / engine.REGISTRY).read_bytes()
        after = json.loads(after_bytes)
        if ((ROOT / engine.REGISTRY).read_bytes() != before_bytes
                or evidence["predecessor_registry_sha256"] != engine.sha(before_bytes)
                or after["generation"] != before["generation"] + 1
                or after["tasks"][:-1] != before["tasks"]
                or len(after["tasks"]) != len(before["tasks"]) + 1
                or {k: v for k, v in after.items() if k not in ("generation", "tasks")}
                != {k: v for k, v in before.items() if k not in ("generation", "tasks")}
                or after["tasks"][-1]["task_id"] != evidence["task_id"]):
            raise ValueError("REGISTRY_DELTA_READBACK_MISMATCH")
        delta = {
            "schema": "stegverse.canonical-registry-delta/v1",
            "authority_effect": "NONE_REGISTRATION_ONLY",
            "predecessor_generation": before["generation"],
            "predecessor_registry_sha256": engine.sha(before_bytes),
            "successor_generation": after["generation"],
            "successor_registry_sha256": engine.sha(after_bytes),
            "row": after["tasks"][-1],
            "derived_files": report["verify"]["derived_files"],
        }
        with (args.out / "delta.json").open("x", encoding="utf-8") as file:
            json.dump(delta, file, indent=2, sort_keys=True, ensure_ascii=False)
            file.write("\n")
        print(json.dumps(delta, sort_keys=True, ensure_ascii=False))
        return 0
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(json.dumps({"disposition": "FAIL_CLOSED", "detail": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
