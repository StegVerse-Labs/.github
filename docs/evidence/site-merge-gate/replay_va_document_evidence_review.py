#!/usr/bin/env python3
"""Replay the review-only VA receipt producer against pinned public Site source."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import yaml


WORKFLOW = ".github/workflows/va-document-evidence.yml"
PREFIX = Path("data/va-claim-assistant")
RECEIPT = PREFIX / "document-evidence-validation-receipt.json"
FIXTURE = PREFIX / "fixtures/document-evidence-session.json"
PATCH = Path(__file__).with_name("va-document-evidence-protected-review.patch")


def run(repo, *args, env=None, check=True, input=None):
    return subprocess.run(
        args, cwd=repo, env=env, check=check, input=input,
        text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )


def digest(content):
    return hashlib.sha256(content).hexdigest()


def signed_json(receipt, hash_field):
    receipt.pop(hash_field, None)
    payload = json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode()
    receipt[hash_field] = digest(payload)
    return json.dumps(receipt, indent=2) + "\n"


def replay(source, workspace):
    repo = workspace / "repo"
    repo.mkdir()
    run(repo, "git", "init", "-q")
    files = [
        WORKFLOW, "README.md", "docs/VA_CLAIM_ASSISTANT_MIRROR_HANDOFF.md",
        "scripts/check_va_document_evidence.py", RECEIPT, FIXTURE,
    ]
    for relative in files:
        target = repo / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((source / relative).read_bytes())
    run(repo, "git", "add", ".")
    run(repo, "git", "-c", "user.name=Source replay", "-c",
        "user.email=fixture@example.invalid", "commit", "-qm", "Pinned source fixture")
    baseline = run(repo, "git", "rev-parse", "HEAD").stdout.strip()
    before = (repo / RECEIPT).read_bytes()
    run(repo, "git", "apply", "--check", str(PATCH))
    run(repo, "git", "apply", str(PATCH))
    run(repo, "git", "diff", "--check")
    author_patch_paths = run(repo, "git", "diff", "--name-only").stdout.splitlines()
    assert sorted(author_patch_paths) == sorted(map(str, files[:3]))

    config = yaml.load((repo / WORKFLOW).read_text(), Loader=yaml.BaseLoader)
    steps = config["jobs"]["validate"]["steps"]
    assert config["permissions"] == {"contents": "read"}
    assert steps[0]["with"] == {"ref": "${{ github.sha }}", "persist-credentials": "false"}
    assert str(RECEIPT) not in config["on"]["push"]["paths"]
    assert str(FIXTURE) in config["on"]["push"]["paths"]
    assert all("git push" not in step.get("run", "") for step in steps)
    for step in steps:
        if "run" in step:
            run(repo, "bash", "-n", input=step["run"])
    scripts = {step["name"]: step["run"] for step in steps if "run" in step}
    artifact_steps = {step["name"]: step for step in steps if "uses" in step and "name" in step}
    raw_artifact = artifact_steps["Upload document evidence"]
    patch_artifact = artifact_steps["Upload VA receipt change for protected review"]
    assert raw_artifact["if"] == "success() || steps.receipt_review.outcome == 'failure'"
    assert raw_artifact["with"]["path"] == str(RECEIPT)
    assert patch_artifact["if"] == "success() && steps.receipt_review.outputs.changed == 'true'"
    assert steps.index(raw_artifact) < steps.index(patch_artifact)
    env = {**os.environ, "GITHUB_SHA": baseline, "GITHUB_RUN_ID": "42",
           "GITHUB_RUN_ATTEMPT": "2", "RUNNER_TEMP": str(workspace),
           "GITHUB_OUTPUT": str(workspace / "output")}
    review_dir = workspace / "va-document-evidence-review"

    def build_receipt(timestamp=None):
        for name in ("Validate deterministic document evidence fixture",
                     "Build validation receipt", "Verify validation receipt"):
            script = scripts[name].replace(
                "/tmp/va-document-evidence-result.json",
                str(workspace / "validation-result.json"),
            )
            if name.startswith("Build") and timestamp is not None:
                script = script.replace(
                    "dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()",
                    repr(timestamp),
                )
            run(repo, "bash", "-eo", "pipefail", "-c", script, env=env)

    review = scripts["Prepare validation receipt change for protected review"]
    validator = repo / "scripts/check_va_document_evidence.py"
    original_validator = validator.read_bytes()
    validator.write_text('print("{}")\nraise SystemExit(9)\n')
    pipeline = scripts["Validate deterministic document evidence fixture"].replace(
        "/tmp/va-document-evidence-result.json", str(workspace / "validation-result.json")
    )
    refused = run(repo, "bash", "-ec", pipeline, env=env, check=False)
    assert refused.returncode == 9
    assert not review_dir.exists()
    validator.write_bytes(original_validator)

    build_receipt("2026-12-27T06:44:00+00:00")
    assert (repo / RECEIPT).read_bytes() != before
    assert "result unchanged" in run(repo, "bash", "-ec", review, env=env).stdout
    assert not review_dir.exists() and not (workspace / "output").exists()

    fixture = json.loads((repo / FIXTURE).read_bytes())
    fixture["assessment"]["missing_evidence"].append(fixture["assessment"]["missing_evidence"][0])
    fixture["assessment"] = json.loads(signed_json(fixture["assessment"], "assessment_hash"))
    (repo / FIXTURE).write_text(json.dumps(fixture))
    build_receipt()
    valid = (repo / RECEIPT).read_bytes()
    assert json.loads(valid)["result"]["missing_evidence"] == 2

    refused = run(repo, "bash", "-ec", review, env={**env, "GITHUB_SHA": "0" * 40},
                  check=False)
    assert refused.returncode and "SHA differs" in refused.stderr and not review_dir.exists()

    (repo / RECEIPT).write_bytes(valid.replace(b'"facts": 3', b'"facts": 4'))
    refused = run(repo, "bash", "-ec", review, env=env, check=False)
    assert refused.returncode and "digest mismatch" in refused.stderr and not review_dir.exists()

    for field in ("public_upload_enabled", "authority_effect", "activation_effect"):
        invalid = json.loads(valid)
        invalid[field] = True
        (repo / RECEIPT).write_text(signed_json(invalid, "receipt_sha256"))
        refused = run(repo, "bash", "-ec", review, env=env, check=False)
        assert refused.returncode and "authority flags must be false" in refused.stderr
        assert not review_dir.exists()
    invalid = json.loads(valid)
    invalid["result"]["result"] = "FAIL"
    (repo / RECEIPT).write_text(signed_json(invalid, "receipt_sha256"))
    refused = run(repo, "bash", "-ec", review, env=env, check=False)
    assert refused.returncode and "did not pass validation" in refused.stderr
    assert not review_dir.exists()

    receipt_path = repo / RECEIPT
    receipt_path.unlink()
    target = workspace / "symlink-target"
    target.write_bytes(valid)
    receipt_path.symlink_to(target)
    refused = run(repo, "bash", "-ec", review, env=env, check=False)
    assert refused.returncode and "regular VA evidence receipt" in refused.stderr
    assert not review_dir.exists()
    receipt_path.unlink()
    receipt_path.write_bytes(valid)

    run(repo, "bash", "-ec", review, env=env)
    patch = review_dir / "receipt.patch"
    manifest = json.loads((review_dir / "manifest.json").read_text())
    assert manifest == {
        "workflow": WORKFLOW, "run_id": "42", "run_attempt": "2", "base_sha": baseline,
        "path": str(RECEIPT), "before_sha256": digest(before), "after_sha256": digest(valid),
        "patch_sha256": digest(patch.read_bytes()),
    }
    assert (workspace / "output").read_text() == "changed=true\n"
    assert patch.read_text().count("diff --git ") == 1
    receipt_path.write_bytes(before)
    run(repo, "git", "apply", "--check", str(patch))
    run(repo, "git", "apply", str(patch))
    assert receipt_path.read_bytes() == valid
    assert run(repo, "git", "rev-parse", "HEAD").stdout.strip() == baseline
    # Exercise the proposed consumer base precondition and the existing branch-only
    # transport shape on a disposable remote. No actual authorization is simulated.
    remote = workspace / "review.git"
    run(repo, "git", "init", "--bare", str(remote))
    run(repo, "git", "push", str(remote), baseline + ":refs/heads/main")
    consumer = workspace / "consumer"
    run(repo, "git", "clone", "-b", "main", str(remote), str(consumer))
    remote_main = run(consumer, "git", "rev-parse", "origin/main").stdout.strip()
    assert remote_main == manifest["base_sha"]
    run(consumer, "git", "apply", "--check", str(patch))
    run(consumer, "git", "apply", "--index", str(patch))
    run(consumer, "git", "-c", "user.name=Review fixture", "-c",
        "user.email=fixture@example.invalid", "commit", "-qm", "Review fixture receipt")
    candidate = run(consumer, "git", "rev-parse", "HEAD").stdout.strip()
    run(consumer, "git", "push", str(remote), "HEAD:refs/heads/review/va-fixture")
    refs = run(consumer, "git", "ls-remote", str(remote)).stdout
    assert baseline + "\trefs/heads/main" in refs
    assert candidate + "\trefs/heads/review/va-fixture" in refs
    # Another disposable commit advances main; the stale manifest is not eligible.
    run(consumer, "git", "push", str(remote), "HEAD:refs/heads/main")
    run(consumer, "git", "fetch", "origin", "main")
    actual = run(consumer, "git", "rev-parse", "origin/main").stdout.strip()
    assert actual != manifest["base_sha"]
    print("PASS: exact source patch, read-only workflow, shell syntax, timestamp-only no-op, "
          "validated result change, wrong checkout, bad digest, symlink refusal, "
          "single-path patch with digest readback and no ref mutation, validator failure "
          "propagation, raw artifact retention condition, authority flag and FAIL rejection, "
          "disposable branch-only transport and stale-base detection")


if __name__ == "__main__":
    with TemporaryDirectory(prefix="va-evidence-review-") as directory:
        replay(Path(sys.argv[1]).resolve(), Path(directory))
