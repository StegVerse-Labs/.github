#!/usr/bin/env python3
"""Verify a chained sequence of canonical task registrations carried by one change.

The existing verifier (canonical_task_registration_transition.py verify) checks each
touched registration request against the live base alone. That admits exactly one
registration per change: a second request must observe the generation the first one
creates, which the base does not have. This tool closes that gap without changing the
existing verifier. It imports the verifier's own engine and does not edit it.

  * One manifest: delegates unchanged to the existing verify.
  * Several manifests:
      - sort them by observed_registry_generation;
      - require a contiguous chain that starts at the base tip;
      - copy the base;
      - run the engine's own apply for each request, in order, on the copy;
      - require every derived output in the head to equal the copy's final bytes.
    Any refusal is reported in six fields and fails the whole chain.

No network access, no clock read, and no authority is minted (NONE_REGISTRATION_ONLY).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import canonical_task_registration_transition as engine  # noqa: E402

SCHEMA = "stegverse.registration-chain-verify/v1"
REGISTRY_REL = "data/canonical-task-registry.json"
OWNING_GOAL = "STEGVERSE-CANONICAL-WORK-COORDINATION-001"


def _sha(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _refusal(code: str, detail: Any, repair: str, steps: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "schema": SCHEMA,
        "disposition": "FAIL_CLOSED",
        "failure_code": code,
        "failed_predicate": code,
        "detail": detail,
        "required_evidence_or_repair": repair,
        "retry_entrypoint": "python scripts/registration_chain_verify.py --base <live base> --head . <manifests>",
        "owning_existing_goal": OWNING_GOAL,
        "next_attempt": "on the next push to the change carrying the chain",
        "steps": steps,
        "authority_effect": "NONE_REGISTRATION_ONLY",
        "clock_read": False,
        "network_used": False,
    }


def verify_chain(base: Path, head: Path, manifests: list[Path]) -> dict[str, Any]:
    if len(manifests) == 1:
        body = engine.run("verify", manifests[0], base, head)
        return {"schema": SCHEMA, "disposition": body["disposition"], "mode": "single-delegated",
                "steps": [body], "authority_effect": "NONE_REGISTRATION_ONLY",
                "clock_read": False, "network_used": False}

    loaded: list[tuple[int, Path, bytes]] = []
    for path in manifests:
        raw = path.read_bytes()
        try:
            gen = json.loads(raw)["observed_registry_generation"]
        except (json.JSONDecodeError, KeyError, TypeError) as exc:
            return _refusal("REGISTRATION_REQUEST_SCHEMA_INVALID", f"{path}: {exc}",
                            "commit valid registration request JSON", [])
        if not isinstance(gen, int):
            return _refusal("REGISTRATION_REQUEST_SCHEMA_INVALID", f"{path}: observed_registry_generation not int",
                            "commit an integer observed_registry_generation", [])
        loaded.append((gen, path, raw))
    loaded.sort(key=lambda item: item[0])

    tip = json.loads((base / REGISTRY_REL).read_bytes()).get("generation")
    expected = list(range(tip, tip + len(loaded))) if isinstance(tip, int) else None
    observed = [gen for gen, _, _ in loaded]
    if observed != expected:
        return _refusal("REGISTRATION_CHAIN_NOT_CONTIGUOUS",
                        {"base_tip": tip, "observed": observed, "expected": expected},
                        "set each request's observed_registry_generation to its predecessor's resulting tip, "
                        "starting at the live base tip, then re-run apply in that order", [])

    steps: list[dict[str, Any]] = []
    outputs: dict[str, bytes] = {}
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp) / "tree"
        shutil.copytree(base, scratch, ignore=shutil.ignore_patterns(".git"), symlinks=True)
        for gen, path, raw in loaded:
            body = engine.run("apply", path, scratch, scratch)
            steps.append({"request": str(path), "request_sha256": _sha(raw), "observed_generation": gen,
                          "disposition": body["disposition"], "failure_code": body.get("failure_code")})
            if body["disposition"] != "ALLOW":
                return _refusal("REGISTRATION_CHAIN_STEP_REFUSED", body,
                                "repair the refused request so that it applies at its position in the chain", steps)
            # Record every path this step wrote; later steps may rewrite the registry aggregate.
            for rel in _written_paths(body):
                outputs[rel] = b""
        for rel in list(outputs):
            outputs[rel] = (scratch / rel).read_bytes()
        final_generation = json.loads((scratch / REGISTRY_REL).read_bytes()).get("generation")

    missing = sorted(rel for rel in outputs if not (head / rel).exists())
    if missing:
        return _refusal("REGISTRATION_NOT_APPLIED", {"missing": missing},
                        "run apply for each request in chain order on the live base and commit the output unchanged",
                        steps)
    diverged = sorted(rel for rel, data in outputs.items() if (head / rel).read_bytes() != data)
    if diverged:
        return _refusal("REGISTRATION_BYTES_DIVERGE", {"diverged": diverged},
                        "replace hand edits with the chained apply output on the live base", steps)
    return {"schema": SCHEMA, "disposition": "ALLOW", "mode": "chain", "base_tip": tip,
            "final_generation": final_generation, "steps": steps,
            "verified_paths": {rel: _sha(data) for rel, data in sorted(outputs.items())},
            "authority_effect": "NONE_REGISTRATION_ONLY", "clock_read": False, "network_used": False}


def _written_paths(body: dict[str, Any]) -> list[str]:
    """Paths an engine receipt reports as derived, whatever key form the receipt uses."""
    found: list[str] = []
    for key in ("derived_files", "outputs", "derived"):
        value = body.get(key)
        if isinstance(value, dict):
            found.extend(value.keys())
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, str):
                    found.append(item)
                elif isinstance(item, dict) and isinstance(item.get("path"), str):
                    found.append(item["path"])
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", type=Path, required=True, help="predecessor tree (live base)")
    parser.add_argument("--head", type=Path, required=True, help="successor tree carrying the chain")
    parser.add_argument("--receipt-out", type=Path)
    parser.add_argument("manifests", nargs="+", type=Path)
    args = parser.parse_args(argv)
    body = verify_chain(args.base.resolve(), args.head.resolve(), [m.resolve() for m in args.manifests])
    text = json.dumps(body, indent=2, sort_keys=True) + "\n"
    if args.receipt_out:
        args.receipt_out.write_text(text, encoding="utf-8")
    (sys.stdout if body["disposition"] == "ALLOW" else sys.stderr).write(text)
    return 0 if body["disposition"] == "ALLOW" else 1


if __name__ == "__main__":
    raise SystemExit(main())
