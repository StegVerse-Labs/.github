"""Replay bounded GitHub Actions path filters for the Site writer review."""

import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml


PUBLICATION = "development-without-domination-publication"
COORDINATOR = "tidc-task-coordinator"
RECONCILER = "reconcile-tidc-source-expansion"
ADVANCER = "advance-tidc-internal-work"
PUBLICATION_DIR = "papers/development-without-domination/"
PUBLICATION_STATUS = PUBLICATION_DIR + "site-publication-status.json"
PUBLICATION_RECEIPT = PUBLICATION_DIR + "site-mirror-receipt.json"
TIDC_ACTIVE = "data/tidc/source-work/active.json"
TIDC_QUEUE = "data/tidc/work-queue.json"
TIDC_PLAN = "data/tidc/source-expansion/seed-source-expansion-plan.json"

# BaseLoader preserves GitHub's YAML "on" key. This matcher intentionally handles
# only the exact paths and trailing /** used by the workflows in this review.
PATTERN = re.compile(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*(?:/\*\*)?")


def workflow(site, name):
    path = site / ".github" / "workflows" / (name + ".yml")
    return yaml.load(path.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)


def matches(patterns, path):
    selected = False
    for entry in patterns:
        pattern = entry.removeprefix("!")
        if not PATTERN.fullmatch(pattern):
            raise ValueError(f"unsupported path filter: {entry}")
        hit = path.startswith(pattern[:-2]) if pattern.endswith("/**") else path == pattern
        if hit:
            selected = not entry.startswith("!")
    return selected


def triggers(config, event, paths, *, ref="main", exclude=()):
    rule = config["on"].get(event)
    if rule is None:
        return False
    unexpected = set(rule) - {"branches", "paths"}
    if unexpected:
        raise ValueError(f"unsupported event filters: {sorted(unexpected)}")
    if "branches" in rule and not matches(rule["branches"], ref):
        return False
    inclusions = rule["paths"]
    if not inclusions:
        raise ValueError("expected a source path filter")
    if exclude and not all(matches(inclusions, path) for path in exclude):
        raise ValueError("candidate exclusion does not match the pinned workflow")
    filters = inclusions + ["!" + path for path in exclude]
    return any(matches(filters, path) for path in paths)


def check_path_cases(site):
    configs = {
        name: workflow(site, name)
        for name in (PUBLICATION, COORDINATOR, RECONCILER, ADVANCER,
                     "va-document-evidence", "autonomy-telemetry")
    }
    publication_input = PUBLICATION_DIR + ".pdf-parts/part-0001.b64"
    va_input = "data/va-claim-assistant/fixtures/document-evidence-session.json"
    va_output = "data/va-claim-assistant/document-evidence-validation-receipt.json"
    autonomy_input = "data/autonomy/freshness-policy.json"
    autonomy_output = "data/autonomy/runtime-retry-state.json"
    coordinator_input = "data/tidc/source-work/source-owner-input.json"
    tidc_source = "data/tidc/source-expansion/AI-001.json"
    publication_outputs = (PUBLICATION_STATUS, PUBLICATION_RECEIPT)
    cases = [
        (PUBLICATION, "push", publication_outputs, (), True),
        (PUBLICATION, "pull_request", publication_outputs, (), True),
        (PUBLICATION, "push", publication_outputs, publication_outputs, False),
        (PUBLICATION, "push", (publication_input,), publication_outputs, True),
        (PUBLICATION, "push", (PUBLICATION_STATUS, publication_input), publication_outputs, True),
        (PUBLICATION, "pull_request", (publication_input,), (), True),
        (COORDINATOR, "push", (TIDC_ACTIVE,), (), True),
        (COORDINATOR, "push", (TIDC_ACTIVE,), (TIDC_ACTIVE,), False),
        (COORDINATOR, "push", (TIDC_ACTIVE, coordinator_input), (TIDC_ACTIVE,), True),
        (COORDINATOR, "push", ("data/tidc/source-receipts/COMP-001.json",), (TIDC_ACTIVE,), True),
        (RECONCILER, "push", (TIDC_PLAN, TIDC_QUEUE), (), True),
        (ADVANCER, "push", (TIDC_PLAN, TIDC_QUEUE), (), True),
        (RECONCILER, "push", (tidc_source,), (), True),
        (ADVANCER, "push", ("data/tidc/pilot-events-v0.1.json",), (), True),
        ("va-document-evidence", "push", (va_output,), (), False),
        ("va-document-evidence", "push", (va_input, va_output), (), True),
        ("autonomy-telemetry", "push", (autonomy_output,), (), False),
        ("autonomy-telemetry", "push", (autonomy_input, autonomy_output), (), True),
    ]
    for name, event, paths, exclude, expected in cases:
        assert triggers(configs[name], event, paths, exclude=exclude) == expected, (name, event, paths)
    assert not triggers(configs[PUBLICATION], "push", (publication_input,), ref="review/fixture")
    assert not triggers(configs["va-document-evidence"], "push", (va_input,), ref="review/fixture")
    publication_steps = configs[PUBLICATION]["jobs"]["observe-and-advance"]["steps"]
    writer = next(step for step in publication_steps if step.get("name") == "Commit evidence-backed transitions")
    assert writer["if"] == "github.event_name != 'pull_request'"
    print(f"{len(cases) + 3} path and review-event cases PASS")


def replay_conectrr(site):
    config = workflow(site, "conectrr-live-verification")
    assert config["on"]["workflow_run"] == {
        "workflows": ["pages-build-deployment"], "types": ["completed"],
    }
    steps = config["jobs"]["verify-conectrr-publication"]["steps"]
    selector = next(step for step in steps if step.get("id") == "select")["run"]
    cases = [
        ("workflow_run", "success", "main", "chore(conectrr): persist live verification status [skip ci]", False),
        ("workflow_run", "success", "main", "Merge reviewed producer output", True),
        ("workflow_run", "success", "main", "Publish unrelated source", True),
        ("workflow_run", "failure", "main", "Publish unrelated source", False),
        ("workflow_run", "success", "review/fixture", "Publish unrelated source", False),
        ("workflow_dispatch", "", "", "", True),
    ]
    with TemporaryDirectory() as name:
        output = Path(name) / "output"
        for event, conclusion, branch, message, selected in cases:
            output.write_text("", encoding="utf-8")
            result = subprocess.run(
                ["bash", "-c", selector], check=True, capture_output=True, text=True,
                env={"PATH": os.defpath, "GITHUB_EVENT_NAME": event,
                     "WORKFLOW_RUN_CONCLUSION": conclusion, "WORKFLOW_RUN_HEAD_BRANCH": branch,
                     "WORKFLOW_RUN_HEAD_COMMIT_MESSAGE": message, "GITHUB_OUTPUT": str(output),
                     "GITHUB_STEP_SUMMARY": str(Path(name) / "summary")},
            )
            assert output.read_text(encoding="utf-8") == f"selected={str(selected).lower()}\n", result.stdout
    print(f"{len(cases)} Conectrr selector shell cases PASS")


if __name__ == "__main__":
    repository = Path(sys.argv[1])
    check_path_cases(repository)
    replay_conectrr(repository)
