"""Observe target-file bindings and explicit formalism-input consumption, without runtime execution."""
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
source = ROOT / "workers/local_source_generation_executor.py"
spec = importlib.util.spec_from_file_location("gb3_binding_observer", source)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
manifest = json.loads((HERE / "gb3.original.json").read_text())
payload = {
    "base_ref": "main",
    "expected_base_sha": "631ec53b3b8cf5c3e9f9dc731905a50170d4e753",
    "source_hashes": {path: None for path in manifest["proposed_paths"]},
}
bound, error = module.manifest_source_bindings(manifest, payload)
assert error is None
manifest_with_seed_hash = dict(manifest, source_hashes={"AE": "a" * 64})
_, error = module.manifest_source_bindings(manifest_with_seed_hash, {key: value for key, value in payload.items() if key != "source_hashes"})
assert error == "SOURCE_HASHES_MISSING"
bound_with_seed_hash, error = module.manifest_source_bindings(manifest_with_seed_hash, payload)
assert error is None
prompt = json.loads(module.generation_prompt(bound_with_seed_hash))
assert prompt["expected_source_sha256"] == payload["source_hashes"]
assert "seed_authority" not in prompt and "purpose" not in prompt
assert bound["owner_manifest_sha256"] != bound_with_seed_hash["owner_manifest_sha256"]
print(json.dumps({"checks": 4, "status": "PASS", "executor_sha256": hashlib.sha256(source.read_bytes()).hexdigest(), "runtime_execution": False, "activation_evidence_supplied": False}))
