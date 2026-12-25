"""Pairing-surface rollover automation: .github/scripts/rollover.sh.

The script is run against a stand-in `gh` (tests/fixtures/pairing_rollover/
fake_gh.py) that serves issue state from a file and refuses a comment on an
issue holding 2,500, as GitHub does. No network is used.

The cases are the ones the standing findings name
(ROLLOVER_SHELL_PARSE_AND_RECOVERY_FAILURE, ROLLOVER_HOLD_NOT_ENFORCED_BY_TRIGGER):
the script parses; a partial run resumes without a second successor; a marker
late in the comment list is found; a surface already at the cap is still
rolled; and nothing is written while the hold stands.
"""
from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / ".github" / "scripts" / "rollover.sh"
WORKFLOW = ROOT / ".github" / "workflows" / "pairing-rollover.yml"
ACTIVATION = ROOT / "control" / "pairing-rollover-activation.json"
FAKE_GH = ROOT / "tests" / "fixtures" / "pairing_rollover" / "fake_gh.py"
REPO = "StegVerse-Labs/.github"
SURFACE = "3507"
SUCCESSOR_MARKER = f"ROLLOVER-SUCCESSOR-OF: {REPO}#{SURFACE}"

pytestmark = pytest.mark.skipif(
    shutil.which("bash") is None or shutil.which("jq") is None,
    reason="the rollover script needs bash and jq",
)


def surface(count: int, **over) -> dict:
    issue = {
        "state": "open",
        "title": "PAIRING SURFACE — CONTINUATION 03 · successor to #3472 (rollover at the 2,500-comment cap)",
        "labels": ["lane-surface"],
        "comments": [f"comment {i}" for i in range(1, count + 1)],
    }
    issue.update(over)
    return issue


def successor(**over) -> dict:
    issue = {
        "state": "open",
        "title": "prepared successor",
        "body": f"Successor surface.\n\n{SUCCESSOR_MARKER}",
        "labels": ["lane-surface"],
        "comments": [],
    }
    issue.update(over)
    return issue


def run(tmp_path: Path, issues: dict, *, enabled: bool = True, env: dict | None = None, **state_over):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    gh = bin_dir / "gh"
    gh.write_text(f"#!/bin/sh\nexec python3 {FAKE_GH} \"$@\"\n", encoding="utf-8")
    gh.chmod(gh.stat().st_mode | stat.S_IEXEC)
    state_file = tmp_path / "state.json"
    if not state_file.exists():
        state = {"repo": REPO, "issues": issues, "calls": []}
        state.update(state_over)
        state_file.write_text(json.dumps(state), encoding="utf-8")
    activation = tmp_path / "activation.json"
    activation.write_text(json.dumps({"enabled": enabled}), encoding="utf-8")
    run_env = {
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "GITHUB_REPOSITORY": REPO,
        "ISSUE_NUMBER": SURFACE,
        "FAKE_GH_STATE": str(state_file),
        "ROLLOVER_ACTIVATION_FILE": str(activation),
    }
    run_env.update(env or {})
    result = subprocess.run(
        ["bash", str(SCRIPT)], env=run_env, capture_output=True, text=True, timeout=60
    )
    return result, json.loads(state_file.read_text(encoding="utf-8"))


def writes(state: dict) -> list:
    return [call for call in state["calls"] if call[0] != "GET"]


def successors_of(state: dict) -> list:
    return [n for n, issue in state["issues"].items() if SUCCESSOR_MARKER in issue.get("body", "")]


def test_script_parses():
    result = subprocess.run(["bash", "-n", str(SCRIPT)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_below_prepare_threshold_does_nothing(tmp_path):
    result, state = run(tmp_path, {SURFACE: surface(2399)})
    assert result.returncode == 0, result.stderr
    assert writes(state) == []
    assert "below the prepare threshold" in result.stdout


def test_prepare_opens_one_successor_with_opening_mention(tmp_path):
    result, state = run(tmp_path, {SURFACE: surface(2400)})
    assert result.returncode == 0, result.stderr
    (number,) = successors_of(state)
    new = state["issues"][number]
    assert new["labels"] == ["lane-surface"]
    assert new["title"].startswith("PAIRING SURFACE — CONTINUATION 04 · successor to #3507")
    # The mention is a comment, not only the issue body: a body alone does not
    # make the principal a participant in the comment stream.
    assert len(new["comments"]) == 1 and new["comments"][0].startswith("@StegVerse ")
    # Nothing moves yet.
    assert state["issues"][SURFACE]["state"] == "open"
    assert len(state["issues"][SURFACE]["comments"]) == 2400


def test_prepare_twice_keeps_one_successor_and_one_opening(tmp_path):
    run(tmp_path, {SURFACE: surface(2400)})
    result, state = run(tmp_path, {})
    assert result.returncode == 0, result.stderr
    (number,) = successors_of(state)
    assert len(state["issues"][number]["comments"]) == 1


def test_resume_after_successor_opened_but_no_opening_comment(tmp_path):
    # A run that died between opening the successor and its first comment.
    result, state = run(tmp_path, {SURFACE: surface(2410), "3600": successor()})
    assert result.returncode == 0, result.stderr
    assert successors_of(state) == ["3600"]
    assert len(state["issues"]["3600"]["comments"]) == 1
    assert state["issues"]["3600"]["comments"][0].startswith("@StegVerse ")


def test_final_posts_comment_2500_and_closes(tmp_path):
    result, state = run(tmp_path, {SURFACE: surface(2499)})
    assert result.returncode == 0, result.stderr
    old = state["issues"][SURFACE]
    (number,) = successors_of(state)
    assert old["state"] == "closed"
    assert len(old["comments"]) == 2500
    assert old["comments"][-1].startswith("PAIRING-ROLLOVER-AUTOMATION: this surface has reached 2499")
    assert f"/issues/{number}" in old["comments"][-1]


def test_surface_already_at_cap_is_still_rolled(tmp_path):
    # The state #3477 was left in: 2,500 comments, open, no final comment.
    result, state = run(tmp_path, {SURFACE: surface(2500)})
    assert result.returncode == 0, result.stderr
    old = state["issues"][SURFACE]
    (number,) = successors_of(state)
    assert old["state"] == "closed"
    assert len(old["comments"]) == 2500  # nothing could be added there
    notes = [c for c in state["issues"][number]["comments"] if "ROLLOVER-PREDECESSOR-CAPPED" in c]
    assert len(notes) == 1
    assert ["POST", f"repos/{REPO}/issues/{SURFACE}/comments"] not in state["calls"]


def test_final_refused_by_a_race_to_the_cap_still_rolls(tmp_path):
    # Read at 2,499, but another comment lands first and the final is refused.
    result, state = run(tmp_path, {SURFACE: surface(2499)}, refuse_comments_on=int(SURFACE))
    assert result.returncode == 0, result.stderr
    (number,) = successors_of(state)
    assert state["issues"][SURFACE]["state"] == "closed"
    assert any("ROLLOVER-PREDECESSOR-CAPPED" in c for c in state["issues"][number]["comments"])


def test_resume_after_final_posted_but_not_closed(tmp_path):
    # The final marker is comment 2,500, on the last page of the list.
    old = surface(2499)
    old["comments"].append("PAIRING-ROLLOVER-AUTOMATION: this surface has reached 2499 comments and is closed by automation.")
    new = successor(comments=["@StegVerse opening\n\nPAIRING-ROLLOVER-AUTOMATION ROLLOVER-OPENING"])
    result, state = run(tmp_path, {SURFACE: old, "3600": new})
    assert result.returncode == 0, result.stderr
    assert writes(state) == [["PATCH", f"repos/{REPO}/issues/{SURFACE}"]]
    assert state["issues"][SURFACE]["state"] == "closed"
    assert successors_of(state) == ["3600"]
    assert len(state["issues"]["3600"]["comments"]) == 1


def test_closed_surface_is_left_alone(tmp_path):
    result, state = run(tmp_path, {SURFACE: surface(2500, state="closed")})
    assert result.returncode == 0, result.stderr
    assert writes(state) == []


def test_two_successors_stop_the_run_without_a_write(tmp_path):
    result, state = run(
        tmp_path, {SURFACE: surface(2499), "3600": successor(), "3601": successor()}
    )
    assert result.returncode == 3
    assert "HOLD_SUCCESSOR_IDENTITY" in result.stdout
    assert writes(state) == []
    assert state["issues"][SURFACE]["state"] == "open"


def test_unlabelled_issue_and_pull_request_are_ignored(tmp_path):
    result, state = run(tmp_path, {SURFACE: surface(2499, labels=[])})
    assert result.returncode == 0 and writes(state) == []
    other = tmp_path / "pr"
    other.mkdir()
    result, state = run(other, {SURFACE: surface(2499, pull_request=True)})
    assert result.returncode == 0 and writes(state) == []


@pytest.mark.parametrize("count", [2400, 2499, 2500])
def test_hold_means_no_write_at_any_count(tmp_path, count):
    result, state = run(tmp_path, {SURFACE: surface(count)}, enabled=False)
    assert result.returncode == 0, result.stderr
    assert writes(state) == []
    assert "dry run only" in result.stdout
    assert state["issues"][SURFACE]["state"] == "open"


def test_dry_run_flag_means_no_write_even_when_enabled(tmp_path):
    result, state = run(tmp_path, {SURFACE: surface(2499)}, env={"ROLLOVER_DRY_RUN": "true"})
    assert result.returncode == 0, result.stderr
    assert writes(state) == []
    assert "DRY RUN: would close #3507" in result.stdout


def test_successor_title_can_be_given(tmp_path):
    result, state = run(
        tmp_path,
        {SURFACE: surface(2400, title="[QUEUE] Claude — CONTINUATION 01 · successor to #3443")},
        env={"ROLLOVER_SUCCESSOR_TITLE": "PAIRING SURFACE — CONTINUATION 04 · successor to #3507"},
    )
    assert result.returncode == 0, result.stderr
    (number,) = successors_of(state)
    assert state["issues"][number]["title"] == "PAIRING SURFACE — CONTINUATION 04 · successor to #3507"


def test_the_repository_ships_with_the_hold_on():
    assert json.loads(ACTIVATION.read_text(encoding="utf-8"))["enabled"] is False


def test_workflow_can_check_out_and_passes_untrusted_text_by_environment():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "contents: read" in text and "issues: write" in text
    # The successor title is typed by a person; it must reach the script as an
    # environment value, never be spliced into the command line.
    run_lines = [line for line in text.splitlines() if line.strip().startswith("run:")]
    assert run_lines == ["        run: bash .github/scripts/rollover.sh"]
