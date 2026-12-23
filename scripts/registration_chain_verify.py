#!/usr/bin/env python3
"""Verify several canonical task registrations carried by one change.

The existing verifier (canonical_task_registration_transition.py verify) checks each
touched registration request against the live base alone. That admits exactly one
registration per change: a second request must observe the generation the first one
creates, which the base does not have. This tool closes that gap without changing the
existing verifier. It imports the verifier's own engine and does not edit it.

  * One manifest: delegates unchanged to the existing verify.
  * Several manifests that all observe the base tip (batch form):
      - copy the base and run the engine's own apply for each request on the copy, a parent
        before its children and otherwise in file-name order, holding the copy at the base tip between requests, so each request is
        checked against the base plus the rows before it;
      - the registry then moves one generation, to base tip + 1, with one appended row per
        request. This is the form scripts/check_registry_generation_fence.py admits;
      - require every derived output in the head to equal the copy's final bytes.
    ``--write`` produces those bytes in the head instead of checking them.
  * Several manifests that observe consecutive generations (chain form). The generation fence
    refuses this in one pull request; it verifies a sequence before it is landed step by step:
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


def _load(manifests: list[Path]) -> tuple[list[tuple[int, Path, bytes]], dict[str, Any] | None]:
    loaded: list[tuple[int, Path, bytes]] = []
    for path in manifests:
        raw = path.read_bytes()
        try:
            gen = json.loads(raw)["observed_registry_generation"]
        except (json.JSONDecodeError, KeyError, TypeError) as exc:
            return [], _refusal("REGISTRATION_REQUEST_SCHEMA_INVALID", f"{path}: {exc}",
                            "commit valid registration request JSON", [])
        if not isinstance(gen, int) or isinstance(gen, bool):
            return [], _refusal("REGISTRATION_REQUEST_SCHEMA_INVALID", f"{path}: observed_registry_generation not int",
                            "commit an integer observed_registry_generation", [])
        loaded.append((gen, path, raw))
    loaded.sort(key=lambda item: (item[0], item[1].name))
    return loaded, None


def _parents_first(loaded: list[tuple[int, Path, bytes]]) -> list[tuple[int, Path, bytes]]:
    """File-name order, with each request moved after any parent or root that is in the same batch.

    A cycle has no valid order. Its requests keep file-name order, and the engine then refuses the
    first of them with REGISTRATION_PARENT_NOT_REGISTERED.
    """
    def ids(raw: bytes) -> tuple[Any, set[Any]]:
        request = json.loads(raw)
        record = request.get("record") if isinstance(request.get("record"), dict) else {}
        task_id = request.get("task_id")
        refs = (record.get("parent_task_id"), record.get("root_correlation_id"))
        return task_id, {ref for ref in refs if isinstance(ref, str) and ref != task_id}

    waiting = [(item, *ids(item[2])) for item in loaded]
    ordered: list[tuple[int, Path, bytes]] = []
    while waiting:
        pending = {task_id for _, task_id, _ in waiting if isinstance(task_id, str)}
        ready = next((entry for entry in waiting if not entry[2] & pending), None)
        if ready is None:
            return ordered + [item for item, _, _ in waiting]
        waiting.remove(ready)
        ordered.append(ready[0])
    return ordered


def verify_chain(base: Path, head: Path, manifests: list[Path]) -> dict[str, Any]:
    if len(manifests) == 1:
        body = engine.run("verify", manifests[0], base, head)
        return {"schema": SCHEMA, "disposition": body["disposition"], "mode": "single-delegated",
                "steps": [body], "authority_effect": "NONE_REGISTRATION_ONLY",
                "clock_read": False, "network_used": False}

    loaded, refusal = _load(manifests)
    if refusal:
        return refusal

    tip = json.loads((base / REGISTRY_REL).read_bytes()).get("generation")
    expected = list(range(tip, tip + len(loaded))) if isinstance(tip, int) else None
    observed = [gen for gen, _, _ in loaded]
    batch = isinstance(tip, int) and all(gen == tip for gen in observed)
    if not batch and observed != expected:
        return _refusal("REGISTRATION_CHAIN_NOT_CONTIGUOUS",
                        {"base_tip": tip, "observed": observed, "expected": expected},
                        "to land them together, set every observed_registry_generation to the live base tip and use "
                        "--write; for a sequence, start at the live base tip and raise it by one per request", [])

    refusal, steps, outputs, final_generation = _replay(base, loaded, hold_at=tip if batch else None)
    if refusal:
        return refusal

    missing = sorted(rel for rel in outputs if not (head / rel).exists())
    if missing:
        return _refusal("REGISTRATION_NOT_APPLIED", {"missing": missing},
                        "produce the derived files on the live base (batch: --write; chain: apply in order) "
                        "and commit them unchanged", steps)
    diverged = sorted(rel for rel, data in outputs.items() if (head / rel).read_bytes() != data)
    if diverged:
        return _refusal("REGISTRATION_BYTES_DIVERGE", {"diverged": diverged},
                        "replace hand edits with the derived output on the live base", steps)
    return {"schema": SCHEMA, "disposition": "ALLOW", "mode": "batch" if batch else "chain", "base_tip": tip,
            "final_generation": final_generation, "steps": steps,
            "verified_paths": {rel: _sha(data) for rel, data in sorted(outputs.items())},
            "authority_effect": "NONE_REGISTRATION_ONLY", "clock_read": False, "network_used": False}


def _replay(base: Path, loaded: list[tuple[int, Path, bytes]], hold_at: int | None):
    """Apply each request on a copy of the base. Returns (refusal, steps, outputs, final generation).

    ``hold_at`` is the base tip for a batch: the copy is returned to it after each request, and the
    registry gets its one generation step at the end.
    """
    steps: list[dict[str, Any]] = []
    if hold_at is not None:
        loaded = _parents_first(loaded)
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp) / "tree"
        shutil.copytree(base, scratch, ignore=shutil.ignore_patterns(".git"), symlinks=True)
        registry_path = scratch / REGISTRY_REL
        paths: set[str] = set()
        for gen, path, raw in loaded:
            body = engine.run("apply", path, scratch, scratch)
            steps.append({"request": str(path), "request_sha256": _sha(raw), "observed_generation": gen,
                          "disposition": body["disposition"], "failure_code": body.get("failure_code")})
            if body["disposition"] != "ALLOW":
                return _refusal("REGISTRATION_CHAIN_STEP_REFUSED", body,
                                "repair the refused request so that it applies at its position", steps), steps, {}, None
            paths.update(_written_paths(body))
            if hold_at is not None:
                _set_generation(registry_path, hold_at)
        if hold_at is not None:
            _set_generation(registry_path, hold_at + 1)
        outputs = {rel: (scratch / rel).read_bytes() for rel in sorted(paths)}
        final_generation = json.loads(registry_path.read_bytes()).get("generation")
    return None, steps, outputs, final_generation


def _set_generation(registry_path: Path, generation: int) -> None:
    registry = json.loads(registry_path.read_bytes())
    registry["generation"] = generation
    registry_path.write_bytes(engine.dump(registry))


def write_batch(base: Path, head: Path, manifests: list[Path]) -> dict[str, Any]:
    """Write a batch's derived files into the head, then verify them. Writes nothing on a refusal."""
    loaded, refusal = _load(manifests)
    if refusal:
        return refusal
    tip = json.loads((base / REGISTRY_REL).read_bytes()).get("generation")
    if len(loaded) < 2 or not isinstance(tip, int) or any(gen != tip for gen, _, _ in loaded):
        return _refusal("REGISTRATION_BATCH_NOT_AT_BASE_TIP",
                        {"base_tip": tip, "observed": sorted(gen for gen, _, _ in loaded)},
                        "give two or more requests, each with observed_registry_generation equal to the live base "
                        "tip; use the engine's own apply for one request", [])
    refusal, _, outputs, _ = _replay(base, loaded, hold_at=tip)
    if refusal:
        return refusal
    for rel, data in outputs.items():
        (head / rel).parent.mkdir(parents=True, exist_ok=True)
        (head / rel).write_bytes(data)
    return verify_chain(base, head, manifests)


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
    parser.add_argument("--write", action="store_true",
                        help="batch form: write the derived files into --head, then verify them")
    parser.add_argument("manifests", nargs="+", type=Path)
    args = parser.parse_args(argv)
    action = write_batch if args.write else verify_chain
    body = action(args.base.resolve(), args.head.resolve(), [m.resolve() for m in args.manifests])
    text = json.dumps(body, indent=2, sort_keys=True) + "\n"
    if args.receipt_out:
        args.receipt_out.write_text(text, encoding="utf-8")
    (sys.stdout if body["disposition"] == "ALLOW" else sys.stderr).write(text)
    return 0 if body["disposition"] == "ALLOW" else 1


if __name__ == "__main__":
    raise SystemExit(main())
