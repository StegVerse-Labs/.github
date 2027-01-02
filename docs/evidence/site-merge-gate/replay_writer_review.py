"""Replay the Site writer migration boundaries in a disposable Git repository."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

WRITERS = {
    "conectrr-live-verification": (
        "data/conectrr-live-status.json", "data/conectrr-session-goal-inventory.json",
    ),
    "va-document-evidence": ("data/va-claim-assistant/document-evidence-validation-receipt.json",),
    "development-without-domination-publication": ("papers/development-without-domination/",),
    "autonomy-telemetry": ("data/autonomy/",),
    "tidc-task-coordinator": ("data/tidc/coordinator/latest.json", "data/tidc/source-work/active.json"),
    "reconcile-tidc-source-expansion": (
        "data/tidc/source-expansion/seed-source-expansion-plan.json", "data/tidc/work-queue.json",
        "brain_reports/tidc_source_expansion_reconciliation.json", "data/tasks/",
    ),
    "advance-tidc-internal-work": ("data/tidc/", "brain_reports/tidc_internal_advancement_receipt.json"),
}
BRANCH = "refs/heads/review/site-writer-fixture"
REVISION = re.compile("[0-9a-f]{40}")


def review_delta(writer, staged, base, observed_main, target, grant_scope, triggers):
    if not REVISION.fullmatch(base) or base != observed_main:
        raise ValueError("current main differs from the producer base")
    if not target.startswith("refs/heads/review/") or not target.removeprefix("refs/heads/review/"):
        raise ValueError("target is not an isolated review branch")
    if not staged:
        return "NO_CHANGE"
    for path, mode in staged.items():
        if mode != "100644" or any(part in {"", ".", ".."} for part in path.split("/")):
            raise ValueError("not a regular repository output")
        if not any(path == item or (item.endswith("/") and path.startswith(item)) for item in WRITERS[writer]):
            raise ValueError("output escapes producer scope")
        if path not in grant_scope:
            raise ValueError("output lacks exact grant scope")
    if triggers & staged.keys():
        raise ValueError("output would retrigger an operational producer")
    return "REVIEW_ONLY"


def denied(expected, fn, *args):
    try:
        fn(*args)
    except ValueError as exc:
        assert str(exc) == expected, str(exc)
    else:
        raise AssertionError(f"expected refusal: {expected}")


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def stage(root, relative, text):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    git(root, "add", "--", relative)


def indexed_outputs(root):
    indexed = dict(
        (record.split("\t", 1)[1], record.split()[0])
        for record in git(root, "ls-files", "--stage").splitlines()
    )
    return {path: indexed.get(path, "000000") for path in git(root, "diff", "--cached", "--name-only").splitlines()}


def verify_source(site):
    workflows = site / ".github/workflows"
    for writer, outputs in WRITERS.items():
        source = (workflows / f"{writer}.yml").read_text(encoding="utf-8")
        match = re.search(r"(?m)^\s+git add (.+)$", source)
        assert match, writer
        assert [p.rstrip("/") for p in match[1].split(" ||", 1)[0].split()] == [
            p.rstrip("/") for p in outputs
        ], writer
        assert re.search(r"(?m)^\s+(?:if ! )?git push(?:\s|$)", source), writer
        assert ("[skip ci]" in source) == (writer != "advance-tidc-internal-work"), writer
    sync = (workflows / "sync-executive-rhetoric-ledger.yml").read_text(encoding="utf-8")
    hil = (workflows / "hil-direct-ingress-worker.yml").read_text(encoding="utf-8")
    assert 'gh pr create --base main --head "$BRANCH"' in sync
    assert 'git push --force-with-lease origin "$BRANCH"' in sync
    assert 'git push origin "HEAD:$REVIEW_BRANCH"' in hil and "gh pr create --base" in hil
    print("9 source assertions PASS (7 producers, 2 existing review routes)")


def replay_git():
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        git(root, "init", "-q", "-b", "main")
        git(root, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "-q", "--allow-empty", "-m", "Fixture main")
        base = git(root, "rev-parse", "HEAD")
        writer = "reconcile-tidc-source-expansion"
        path = "data/tidc/work-queue.json"
        grant = {path}
        assert review_delta(writer, indexed_outputs(root), base, base, BRANCH, grant, set()) == "NO_CHANGE"
        stage(root, path, "{}\n")
        outputs = indexed_outputs(root)
        assert review_delta(writer, outputs, base, base, BRANCH, grant, set()) == "REVIEW_ONLY"
        denied("current main differs from the producer base", review_delta,
               writer, outputs, base, "f" * 40, BRANCH, grant, set())
        denied("target is not an isolated review branch", review_delta,
               writer, outputs, base, base, "refs/heads/main", grant, set())
        denied("output lacks exact grant scope", review_delta,
               writer, outputs, base, base, BRANCH, set(), set())
        denied("output would retrigger an operational producer", review_delta,
               writer, outputs, base, base, BRANCH, grant, {path})
        stage(root, ".github/workflows/validate.yml", "unexpected\n")
        denied("output escapes producer scope", review_delta,
               writer, indexed_outputs(root), base, base, BRANCH, grant, set())
        git(root, "reset", "-q", "--", ".github/workflows/validate.yml")
        (root / path).unlink()
        (root / path).symlink_to("../../.github/workflows/validate.yml")
        git(root, "add", "--", path)
        denied("not a regular repository output", review_delta,
               writer, indexed_outputs(root), base, base, BRANCH, grant, set())
        assert git(root, "rev-parse", "refs/heads/main") == base
        print("8 Git boundary cases PASS; fixture main unchanged")


if __name__ == "__main__":
    verify_source(Path(sys.argv[1]))
    replay_git()
