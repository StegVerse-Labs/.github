#!/usr/bin/env python3
"""Replay the HIL protected-review writer on a disposable copy of a Site checkout."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import yaml

HERE = Path(__file__).resolve().parent
PATCH = HERE / "hil-public-page-proof-protected-review.patch"
WORKFLOW = ".github/workflows/hil-public-page-proof.yml"
RECORD = "data/hil-public-page-proof-latest.json"
PAGES = ("humans-as-interoperability-layer.html", "stegos-bootstrap/hil-resume.html")


def run(repo, *args, env=None, check=True):
    return subprocess.run(args, cwd=repo, env=env, check=check, capture_output=True)


def digest(contents):
    return hashlib.sha256(contents).hexdigest()


def commit(repo, message):
    run(repo, "git", "-c", "user.name=Site fixture", "-c", "user.email=fixture@example.invalid",
        "commit", "-qm", message)
    return run(repo, "git", "rev-parse", "HEAD").stdout.decode().strip()


def replay(source, work):
    repo = work / "site"
    run(source, "git", "clone", "-q", "--no-local", str(source), str(repo))
    run(repo, "git", "apply", "--check", str(PATCH))
    run(repo, "git", "apply", str(PATCH))
    run(repo, "git", "diff", "--check")
    workflow = yaml.load((repo / WORKFLOW).read_text(), Loader=yaml.BaseLoader)
    assert set(workflow["on"]) == {"workflow_run", "workflow_dispatch"}
    assert workflow["permissions"] == {"contents": "read"}
    job = workflow["jobs"]["prove"]
    for predicate in ("github.ref == format(", "conclusion == 'success'", "head_branch ==",
                      "head_repository.full_name == github.repository"):
        assert predicate in job["if"]
    checkout = job["steps"][0]
    assert checkout["with"] == {
        "ref": "${{ github.sha }}", "fetch-depth": "0", "persist-credentials": "false",
    }
    steps = {step["name"]: step for step in job["steps"] if "name" in step}
    run_steps = {name: step["run"] for name, step in steps.items() if "run" in step}
    for shell in run_steps.values():
        run(repo, "bash", "-n", "-c", shell)
    assert "git push" not in (repo / WORKFLOW).read_text()
    assert "success()" in steps["Upload passing proof change for protected review"]["if"]
    assert "!cancelled()" in steps["Upload changed failed proof for diagnosis"]["if"]
    run(repo, "python3", "scripts/test_hil_public_page_proof.py")
    run(repo, "git", "add", "--all")
    deploy = commit(repo, "Apply source-only HIL candidate")
    run(repo, "git", "commit", "-q", "--allow-empty", "-m", "Later trusted checkout",
        env={**os.environ, "GIT_AUTHOR_NAME": "Fixture", "GIT_AUTHOR_EMAIL": "f@example.invalid",
             "GIT_COMMITTER_NAME": "Fixture", "GIT_COMMITTER_EMAIL": "f@example.invalid"})
    base = run(repo, "git", "rev-parse", "HEAD").stdout.decode().strip()

    temp = work / "temporary"
    temp.mkdir()
    output = work / "outputs"
    env = {
        **os.environ, "GITHUB_SHA": base, "DEPLOYED_COMMIT": deploy, "RUNNER_TEMP": str(temp),
        "GITHUB_OUTPUT": str(output), "GITHUB_RUN_ID": "42", "GITHUB_RUN_ATTEMPT": "2",
        "GITHUB_REPOSITORY": "StegVerse-Labs/Site", "GITHUB_EVENT_NAME": "workflow_run",
        "PAGES_RUN_ID": "41", "PAGES_RUN_ATTEMPT": "1", "PROOF_OUTCOME": "success",
    }
    check_checkout = run_steps["Verify the pinned checkout and deployed commit"]
    prepare = run_steps["Prepare proof change for protected review"]

    def shell(script, **overrides):
        return run(repo, "bash", "-ec", script, env={**env, **overrides}, check=False)

    assert shell(check_checkout).returncode == 0
    assert shell(check_checkout, GITHUB_SHA=deploy).returncode != 0
    assert shell(check_checkout, DEPLOYED_COMMIT="main").returncode != 0
    unrelated = run(repo, "git", "commit-tree", "HEAD^{tree}", "-m", "Unrelated",
                    env={**os.environ, "GIT_AUTHOR_NAME": "Fixture", "GIT_AUTHOR_EMAIL": "f@example.invalid",
                         "GIT_COMMITTER_NAME": "Fixture", "GIT_COMMITTER_EMAIL": "f@example.invalid"})
    assert shell(check_checkout, DEPLOYED_COMMIT=unrelated.stdout.decode().strip()).returncode != 0
    assert shell(prepare).returncode == 0 and not output.exists()

    record = repo / RECORD
    before = record.read_bytes()
    make_proof = """
import json
import sys
sys.path.insert(0, "scripts")
import hil_public_page_proof as proof
def get(url):
    page = url.removeprefix(proof.BASE_URL).split("?", 1)[0]
    if sys.argv[2] == "fail" and page == proof.SURFACES[1]:
        return 404, b""
    return 200, proof.source_bytes(sys.argv[1], page)
record = proof.prove(sys.argv[1], {}, get=get)
proof.RECORD.write_text(json.dumps(record, indent=2, sort_keys=True) + "\\n")
"""
    run(repo, "python3", "-c", make_proof, deploy, "fail")
    assert shell(prepare, PROOF_OUTCOME="failure").returncode == 0
    assert output.read_text() == "diagnostic=true\n"
    assert (temp / "hil-page-proof-diagnostic.json").read_bytes() == record.read_bytes()
    review = temp / "hil-page-proof-review"
    assert not review.exists()
    output.unlink()

    run(repo, "python3", "-c", make_proof, deploy, "pass")
    valid = record.read_bytes()
    for key, wrong in (("runtime_evidence_claimed", True), ("authority_effect", True),
                       ("deployed_commit", base), ("source_sha256", {})):
        invalid = json.loads(valid)
        invalid[key] = wrong
        record.write_text(json.dumps(invalid))
        assert shell(prepare).returncode != 0 and not output.exists() and not review.exists(), key
    record.write_bytes(valid)
    assert shell(prepare, PROOF_OUTCOME="failure").returncode != 0
    record.unlink()
    target = work / "external-receipt"
    target.write_bytes(valid)
    record.symlink_to(target)
    assert shell(prepare).returncode != 0 and not output.exists()
    record.unlink()
    record.write_bytes(valid)

    result = shell(prepare)
    assert result.returncode == 0, result.stderr.decode()
    assert output.read_text() == "changed=true\n"
    patch = review / "receipt.patch"
    manifest = json.loads((review / "manifest.json").read_bytes())
    assert manifest == {
        "workflow": WORKFLOW, "repository": "StegVerse-Labs/Site", "event": "workflow_run",
        "run_id": "42", "run_attempt": "2", "pages_run_id": "41", "pages_run_attempt": "1",
        "base_sha": base, "deployed_commit": deploy, "path": RECORD, "before_sha256": digest(before),
        "after_sha256": digest(valid), "patch_sha256": digest(patch.read_bytes()),
    }
    assert patch.read_text().count("diff --git ") == 1
    run(repo, "git", "restore", "--source", "HEAD", "--staged", "--worktree", "--", RECORD)
    run(repo, "git", "apply", "--check", str(patch))
    run(repo, "git", "apply", "--index", str(patch))
    assert record.read_bytes() == valid
    assert run(repo, "git", "diff", "--cached", "--name-only").stdout.decode().strip() == RECORD
    candidate = commit(repo, "Review exact proof bytes")
    assert run(repo, "git", "rev-parse", "HEAD^").stdout.decode().strip() == manifest["base_sha"]
    assert candidate != manifest["base_sha"]
    assert run(repo, "git", "apply", "--check", str(patch), check=False).returncode != 0
    print("PASS: pinned source and Pages commit, no-op, diagnostic, authority and digest negatives, "
          "regular-file boundary, exact run binding, single-path patch, stale patch refusal.")


if __name__ == "__main__":
    with TemporaryDirectory(prefix="hil-proof-review-") as directory:
        replay(Path(sys.argv[1]).resolve(), Path(directory))
