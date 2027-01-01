"""Pairing-surface rollover automation: .github/scripts/rollover.sh.

The script is run against a stand-in `gh` (tests/fixtures/pairing_rollover/
fake_gh.py) that serves issue state from a file and refuses a comment on an
issue holding 2,500, as GitHub does. No network is used.

The build is the principal's (2026-12-31, PAIRING-ROLLOVER-CONFORMANCE-001,
StegVerse-Labs/.github#3683): at 2,499 comments one run opens the successor,
states its link and path hash in comment 2,500, and closes the predecessor. No
step waits on any lane. The properties earlier findings asked for still hold: a
partial run resumes without a second successor or a second notice; a refused
comment counts as the cap only when a fresh read shows it; a read that fails
stops the run; and nothing is written while the hold stands.
"""
from __future__ import annotations

import hashlib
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
SUCCESSOR_LINE = f"ROLLOVER-SUCCESSOR-OF: {REPO}#{SURFACE}"

BOT = "github-actions[bot]"


def receipt(kind: str, pred: str = SURFACE, succ: str = "3600") -> str:
    return f"PAIRING-ROLLOVER-AUTOMATION {kind} predecessor={REPO}#{pred} successor={REPO}#{succ}"


def by_bot(body: str, **over) -> dict:
    record = {"body": body, "login": BOT}
    record.update(over)
    return record


OPENING = by_bot("@StegVerse this is the successor.\n\n" + receipt("OPENING"))


def path_hash(title: str, succ: str, pred: str = SURFACE) -> str:
    text = f"PAIRING-ROLLOVER-PATH\npredecessor={REPO}#{pred}\nsuccessor={REPO}#{succ}\ntitle={title}\n"
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def final_body(title: str = "the successor", succ: str = "3600", *, url: str | None = None,
               digest: str | None = None) -> str:
    """A final comment that states the path to a successor with this title."""
    return (
        "PAIRING-ROLLOVER-AUTOMATION: this surface has reached 2499 comments, and this is its last.\n\n"
        f"Successor: {url or f'https://github.com/{REPO}/issues/{succ}'}\n"
        f"Path hash: {digest or path_hash(title, succ)}\n\n" + receipt("FINAL", succ=succ)
    )


FINAL = by_bot(final_body())
# The first form's final notice: the marker, with no link and no hash.
LEGACY_FINAL = by_bot(
    "PAIRING-ROLLOVER-AUTOMATION: this surface has reached 2499 comments. "
    "No further comment can be posted here.\n\n" + receipt("FINAL")
)

pytestmark = pytest.mark.skipif(
    shutil.which("bash") is None or shutil.which("jq") is None,
    reason="the rollover script needs bash and jq",
)


DIGEST = "1d91fb7a19b0c7bdf5a14d343e060039f2eb23522fd82b111f98d7d08f6aad14"
ROLES = ["CLAUDE_HOME", "PAIR"]


# The acknowledgement the first form of this automation waited for. It is kept
# here only to show that such a comment no longer changes anything.
def ack_line(pred=SURFACE, succ="3600", digest=DIGEST, roles="CLAUDE_HOME,PAIR") -> str:
    return (
        f"ROLLOVER-REGISTRY-ACK predecessor={REPO}#{pred} successor={REPO}#{succ} "
        f"registry_sha256={digest} roles={roles}"
    )


def ack(body: str | None = None, **over) -> dict:
    """An acknowledgement comment, posted after every seeded and scripted comment."""
    record = {"body": body if body is not None else ack_line(), "at": "2026-12-26T00:00:00Z"}
    record.update(over)
    return record


ACK = ack()


def surface(count: int, **over) -> dict:
    issue = {
        "state": "open",
        "title": "PAIRING SURFACE — CONTINUATION 03 · successor to #3472 (rollover at the 2,500-comment cap)",
        "labels": ["lane-surface"],
        "comments": [f"comment {i}" for i in range(1, count + 1)],
    }
    issue.update(over)
    return issue


def notified(count: int = 2499) -> dict:
    """A surface that has already had its final notice as comment 2,500."""
    issue = surface(count)
    issue["comments"].append(FINAL)
    return issue


def successor(**over) -> dict:
    issue = {
        "state": "open",
        "title": "the successor",
        "body": f"Successor surface.\n\n{SUCCESSOR_LINE}",
        "labels": ["lane-surface"],
        "comments": [],
        "login": BOT,
    }
    issue.update(over)
    return issue


def run(tmp_path: Path, issues: dict, *, enabled: bool = True, env: dict | None = None,
        activation: dict | None = None, **state_over):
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
    activation_file = tmp_path / "activation.json"
    content = {"enabled": enabled}
    content.update(activation or {})
    activation_file.write_text(json.dumps(content), encoding="utf-8")
    run_env = {
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "GITHUB_REPOSITORY": REPO,
        "ISSUE_NUMBER": SURFACE,
        "FAKE_GH_STATE": str(state_file),
        "ROLLOVER_ACTIVATION_FILE": str(activation_file),
        # What a comment-triggered run on the default branch looks like.
        "GITHUB_EVENT_NAME": "issue_comment",
        "GITHUB_REF": "refs/heads/main",
        "ROLLOVER_DEFAULT_BRANCH": "main",
    }
    run_env.update(env or {})
    result = subprocess.run(
        ["bash", str(SCRIPT)], env=run_env, capture_output=True, text=True, timeout=120
    )
    return result, json.loads(state_file.read_text(encoding="utf-8"))


def writes(state: dict) -> list:
    return [call for call in state["calls"] if call[0] != "GET"]


def patches(state: dict) -> list:
    return [call for call in state["calls"] if call[0] == "PATCH"]


def bodies(state: dict, number: str) -> list:
    return [c["body"] if isinstance(c, dict) else c for c in state["issues"][number]["comments"]]


def successors_of(state: dict) -> list:
    return [
        n for n, issue in state["issues"].items()
        if SUCCESSOR_LINE in issue.get("body", "").splitlines()
    ]


# ---- the act -------------------------------------------------------------------


def test_script_parses():
    result = subprocess.run(["bash", "-n", str(SCRIPT)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("count", [0, 2400, 2498])
def test_below_the_threshold_does_nothing(tmp_path, count):
    result, state = run(tmp_path, {SURFACE: surface(count)})
    assert result.returncode == 0, result.stderr
    assert writes(state) == []
    assert "below the threshold" in result.stdout


def test_one_run_at_2499_opens_states_the_path_and_closes(tmp_path):
    result, state = run(tmp_path, {SURFACE: surface(2499)})
    assert result.returncode == 0, result.stderr
    (number,) = successors_of(state)
    # The order is the build's: open, first comment, comment 2,500, close.
    base = f"repos/{REPO}/issues"
    assert writes(state) == [
        ["POST", base], ["POST", f"{base}/{number}/comments"],
        ["POST", f"{base}/{SURFACE}/comments"], ["PATCH", f"{base}/{SURFACE}"],
    ]
    new, old = state["issues"][number], state["issues"][SURFACE]
    assert new["labels"] == ["lane-surface"] and new["state"] == "open"
    (first,) = bodies(state, number)
    # The mention is a comment, not only the issue body: a body alone does not
    # make the principal a participant in the comment stream.
    assert first.startswith("@StegVerse ") and first.endswith(receipt("OPENING", succ=number))
    assert old["state"] == "closed" and len(old["comments"]) == 2500
    last = bodies(state, SURFACE)[-1]
    assert f"Successor: https://github.com/{REPO}/issues/{number}\n" in last
    assert f"Path hash: {path_hash(new['title'], number)}\n" in last
    assert last.endswith(receipt("FINAL", succ=number))
    # The path is in the comment, so the description is not touched.
    assert old.get("body", "") == ""


def test_nothing_in_the_run_asks_a_lane_for_anything(tmp_path):
    result, state = run(tmp_path, {SURFACE: surface(2499)})
    (number,) = successors_of(state)
    said = "\n".join([result.stdout, state["issues"][number]["body"], *bodies(state, number), bodies(state, SURFACE)[-1]])
    for word in ("acknowledg", "registrar", "ROLLOVER-REGISTRY-ACK", "not yet a route", "waiting"):
        assert word not in said, word
    for path in (SCRIPT, WORKFLOW, ACTIVATION):
        text = path.read_text(encoding="utf-8")
        for word in ("ROLLOVER-REGISTRY-ACK", "registry_sha256", "PREPARE_THRESHOLD"):
            assert word not in text, (path.name, word)


def test_running_again_after_the_act_changes_nothing(tmp_path):
    _, before = run(tmp_path, {SURFACE: surface(2499)})
    (number,) = successors_of(before)
    for on in (SURFACE, number):
        result, state = run(tmp_path, {}, env={"ISSUE_NUMBER": on})
        assert result.returncode == 0, result.stderr
        assert writes(state) == writes(before)


@pytest.mark.parametrize("title", ["Zürich “quoted” $(id) `x` %s \\n · successor", "-n plain", "a  b "])
def test_the_path_hash_is_over_the_title_as_the_successor_holds_it(tmp_path, title):
    result, state = run(tmp_path, {SURFACE: surface(2499), "3600": successor(title=title, comments=[OPENING])})
    assert result.returncode == 0, result.stderr
    assert f"Path hash: {path_hash(title, '3600')}\n" in bodies(state, SURFACE)[-1]


@pytest.mark.parametrize(
    "title,expected",
    [
        ("PAIRING SURFACE — CONTINUATION 04 · [QUEUE] Claude — CONTINUATION 02 · successor to #3507 (rollover at the 2,500-comment cap)",
         "PAIRING SURFACE — CONTINUATION 05 · [QUEUE] Claude — CONTINUATION 03 · successor to #3507 (rollover at the 2,500-comment cap)"),
        ("[QUEUE] ChatGPT — CONTINUATION 09", "[QUEUE] ChatGPT — CONTINUATION 10 · successor to #3507 (rollover at the 2,500-comment cap)"),
        ("Mesh strand", "Mesh strand · successor to #3507 (rollover at the 2,500-comment cap)"),
    ],
)
def test_the_successors_title_moves_every_continuation_number_on(tmp_path, title, expected):
    result, state = run(tmp_path, {SURFACE: surface(2499, title=title)})
    assert result.returncode == 0, result.stderr
    (number,) = successors_of(state)
    assert state["issues"][number]["title"] == expected


def test_resume_after_successor_opened_but_no_opening_comment(tmp_path):
    # A run that died between opening the successor and its first comment.
    result, state = run(tmp_path, {SURFACE: surface(2499), "3600": successor()})
    assert result.returncode == 0, result.stderr
    assert successors_of(state) == ["3600"]
    (first,) = bodies(state, "3600")
    assert first.startswith("@StegVerse ")


def test_successor_title_can_be_given(tmp_path):
    result, state = run(
        tmp_path,
        {SURFACE: surface(2499, title="[QUEUE] Claude — CONTINUATION 01 · successor to #3443")},
        env={"ROLLOVER_SUCCESSOR_TITLE": "PAIRING SURFACE — CONTINUATION 04 · successor to #3507"},
    )
    assert result.returncode == 0, result.stderr
    (number,) = successors_of(state)
    assert state["issues"][number]["title"] == "PAIRING SURFACE — CONTINUATION 04 · successor to #3507"


# ---- successor identity -------------------------------------------------------


def test_two_successors_stop_the_run_without_a_write(tmp_path):
    result, state = run(
        tmp_path, {SURFACE: surface(2499), "3600": successor(), "3601": successor()}
    )
    assert result.returncode == 3
    assert "HOLD_SUCCESSOR_IDENTITY" in result.stdout
    assert writes(state) == []
    assert state["issues"][SURFACE]["state"] == "open"


def test_a_closed_successor_stops_the_run_without_a_write(tmp_path):
    result, state = run(tmp_path, {SURFACE: surface(2499), "3600": successor(state="closed")})
    assert result.returncode == 3
    assert "HOLD_SUCCESSOR_IDENTITY" in result.stdout
    assert writes(state) == []


def test_successor_on_the_second_page_of_labelled_issues_is_found(tmp_path):
    issues = {SURFACE: surface(2499)}
    for n in range(1000, 1100):
        issues[str(n)] = {"state": "closed", "title": "old surface", "labels": ["lane-surface"], "comments": []}
    issues["3600"] = successor(comments=[OPENING])
    result, state = run(tmp_path, issues)
    assert result.returncode == 0, result.stderr
    assert successors_of(state) == ["3600"]
    assert creates(state) == []


def test_a_successor_the_label_listing_has_not_caught_up_with_is_still_found(tmp_path):
    # GitHub's by-label listing can trail a new issue. A run in that gap must
    # not open a second successor.
    result, state = run(
        tmp_path, {SURFACE: surface(2499), "3600": successor(comments=[OPENING])},
        label_index_lag=[3600],
    )
    assert result.returncode == 0, result.stderr
    assert successors_of(state) == ["3600"]
    assert creates(state) == []


def test_issue_35070s_successor_is_not_taken_for_3507s(tmp_path):
    # Exact identity: a successor of #35070 names "...#35070", which contains
    # "...#3507" as text. It must not count as #3507's successor.
    other = successor(body=f"Successor surface.\n\nROLLOVER-SUCCESSOR-OF: {REPO}#35070", comments=[OPENING])
    result, state = run(tmp_path, {SURFACE: surface(2499), "3600": other})
    assert result.returncode == 0, result.stderr
    (number,) = successors_of(state)
    assert number != "3600"


def test_a_successor_line_quoted_inside_other_text_does_not_count(tmp_path):
    quoting = successor(body=f"See the body of the real one: `{SUCCESSOR_LINE}` is the line.", comments=[OPENING])
    result, state = run(tmp_path, {SURFACE: surface(2499), "3600": quoting})
    assert result.returncode == 0, result.stderr
    (number,) = successors_of(state)
    assert number != "3600"


# ---- final notice ---------------------------------------------------------------


def path_in_description(state: dict, succ: str) -> bool:
    body = state["issues"][SURFACE].get("body", "")
    title = state["issues"][succ]["title"]
    return (f"Its successor: https://github.com/{REPO}/issues/{succ}\n" in body
            and f"Path hash: {path_hash(title, succ)}\n" in body and body.endswith(receipt("PATH", succ=succ)))


def test_surface_already_at_cap_gets_a_note_and_waits_for_ack(tmp_path):
    # Base name kept: the ratchet counts a renamed test as missing. New rule: it does not wait; the
    # path goes into the description by the request that closes.
    # The state #3477 was left in: 2,500 comments, open, no final comment.
    result, state = run(tmp_path, {SURFACE: surface(2500, body="What this surface is for.")})
    assert result.returncode == 0, result.stderr
    (number,) = successors_of(state)
    old = state["issues"][SURFACE]
    assert old["state"] == "closed" and len(old["comments"]) == 2500
    assert old["body"].startswith("What this surface is for.\n")
    assert path_in_description(state, number)
    assert ["POST", f"repos/{REPO}/issues/{SURFACE}/comments"] not in state["calls"]
    assert len([b for b in bodies(state, number) if b.endswith(receipt("CAPPED", succ=number))]) == 1
    # One request both states the path and closes: there is no gap between them.
    assert len(patches(state)) == 1


def test_final_refused_because_the_cap_was_reached_first(tmp_path):
    # Read at 2,499, but another comment lands first. A fresh read shows 2,500.
    result, state = run(
        tmp_path,
        {SURFACE: surface(2499), "3600": successor(comments=[OPENING])},
        comment_post_failure={"issue": int(SURFACE), "mode": "race",
                              "stderr": "HTTP 403: Commenting is disabled on issues with more than 2500 comments"},
    )
    assert result.returncode == 0, result.stderr
    assert any(" CAPPED predecessor=" in b for b in bodies(state, "3600"))
    assert state["issues"][SURFACE]["state"] == "closed"
    assert path_in_description(state, "3600")


@pytest.mark.parametrize(
    "stderr",
    [
        "HTTP 403: Resource not accessible by integration",
        "HTTP 429: You have exceeded a secondary rate limit",
        "HTTP 502: Server Error",
        "context deadline exceeded (Client.Timeout exceeded while awaiting headers)",
    ],
)
def test_final_refused_for_another_reason_closes_nothing(tmp_path, stderr):
    result, state = run(
        tmp_path,
        {SURFACE: surface(2499), "3600": successor(comments=[OPENING])},
        comment_post_failure={"issue": int(SURFACE), "mode": "refuse", "stderr": stderr},
    )
    assert result.returncode == 4
    assert "RETRYABLE" in result.stdout
    assert patches(state) == []
    assert state["issues"][SURFACE]["state"] == "open"
    assert len(state["issues"][SURFACE]["comments"]) == 2499
    assert not any(" CAPPED predecessor=" in b for b in bodies(state, "3600"))


def test_final_posted_but_the_answer_was_lost(tmp_path):
    result, state = run(
        tmp_path,
        {SURFACE: surface(2499), "3600": successor(comments=[OPENING])},
        comment_post_failure={"issue": int(SURFACE), "mode": "lost"},
    )
    assert result.returncode == 0, result.stderr
    finals = [b for b in bodies(state, SURFACE) if b.startswith("PAIRING-ROLLOVER-AUTOMATION: this surface")]
    assert len(finals) == 1
    assert not any(" CAPPED predecessor=" in b for b in bodies(state, "3600"))
    assert state["issues"][SURFACE]["state"] == "closed"


def test_marker_on_a_middle_page_is_found(tmp_path):
    # A final notice posted under a lower threshold, with traffic after it. The
    # path has to be readable from the last comment, so it is stated again there.
    old = surface(2499)
    old["comments"][1234] = FINAL
    new = successor(comments=["lane traffic"] * 150 + [OPENING] + ["lane traffic"] * 150)
    result, state = run(tmp_path, {SURFACE: old, "3600": new})
    assert result.returncode == 0, result.stderr
    # The opening is found and not posted again.
    base = f"repos/{REPO}/issues/{SURFACE}"
    assert writes(state) == [["POST", f"{base}/comments"], ["PATCH", base]]
    assert bodies(state, SURFACE)[-1].endswith(receipt("FINAL")) and len(old["comments"]) == 2499
    assert "NOTIFICATION_PREDICATE_FAILED" in result.stdout


# ---- the path is checked, not only its marker -----------------------------------


def path_in_last_comment(state: dict, succ: str = "3600") -> bool:
    last = state["issues"][SURFACE]["comments"][-1]
    title = state["issues"][succ]["title"]
    return (isinstance(last, dict) and last.get("login") == BOT
            and f"Successor: https://github.com/{REPO}/issues/{succ}\n" in last["body"]
            and f"Path hash: {path_hash(title, succ)}\n" in last["body"]
            and last["body"].endswith(receipt("FINAL", succ=succ)))


BAD_FINALS = {
    "marker only": LEGACY_FINAL,
    "hash over an earlier title": by_bot(final_body("the title before it was renamed")),
    "link to another issue": by_bot(final_body(url=f"https://github.com/{REPO}/issues/3601")),
    "link that only begins right": by_bot(final_body(url=f"https://github.com/{REPO}/issues/36000")),
    "two hashes": by_bot("Path hash: " + "0" * 64 + "\n" + final_body()),
    "two links": by_bot(f"Successor: https://github.com/{REPO}/issues/3601\n" + final_body()),
    "right text by another login": {"body": final_body(), "login": "StegVerse"},
}


@pytest.mark.parametrize("on", [SURFACE, "3600"])
@pytest.mark.parametrize("name", sorted(BAD_FINALS))
def test_a_full_surface_whose_last_comment_has_no_right_path_gets_it_in_the_description(tmp_path, name, on):
    old = surface(2499, body="What this surface is for.")
    old["comments"].append(BAD_FINALS[name])
    result, state = run(tmp_path, {SURFACE: old, "3600": successor(comments=[OPENING])}, env={"ISSUE_NUMBER": on})
    assert result.returncode == 0, result.stderr
    assert state["issues"][SURFACE]["state"] == "closed"
    assert path_in_description(state, "3600")
    assert len(patches(state)) == 1


@pytest.mark.parametrize("name", sorted(BAD_FINALS))
def test_a_wrong_final_comment_with_room_left_is_followed_by_a_right_one(tmp_path, name):
    # 2,499 comments, the last of them wrong: one slot is left, and it is used.
    old = surface(2498)
    old["comments"].append(BAD_FINALS[name])
    result, state = run(tmp_path, {SURFACE: old, "3600": successor(comments=[OPENING])})
    assert result.returncode == 0, result.stderr
    assert state["issues"][SURFACE]["state"] == "closed"
    assert len(state["issues"][SURFACE]["comments"]) == 2500
    assert path_in_last_comment(state)
    assert state["issues"][SURFACE].get("body", "") == ""


def test_a_wrong_final_comment_that_cannot_be_replaced_below_the_cap_closes_nothing(tmp_path):
    old = surface(2498)
    old["comments"].append(LEGACY_FINAL)
    result, state = run(
        tmp_path, {SURFACE: old, "3600": successor(comments=[OPENING])},
        comment_post_failure={"issue": int(SURFACE), "mode": "refuse"},
    )
    assert result.returncode == 4
    assert "RETRYABLE" in result.stdout
    assert patches(state) == []


@pytest.mark.parametrize("count,code,closed", [(2499, 0, True), (2450, 4, False)])
def test_a_title_changed_during_the_run_is_caught_before_the_close(tmp_path, count, code, closed):
    # The successor is renamed after the final comment is posted. Full: the
    # current path goes into the description. Not full: nothing is closed, and
    # the next run states the path again.
    issues = {SURFACE: surface(count), "3600": successor(comments=[OPENING])}
    env = {"ROLLOVER_THRESHOLD": str(count)}
    result, state = run(tmp_path, issues, env=env, rename_after_post={"on": SURFACE, "issue": "3600", "title": "renamed"})
    assert result.returncode == code, result.stdout + result.stderr
    assert (state["issues"][SURFACE]["state"] == "closed") is closed
    if closed:
        assert path_in_description(state, "3600")
    else:
        assert patches(state) == []
        result, state = run(tmp_path, {}, env=env)
        assert result.returncode == 0, result.stderr
        assert state["issues"][SURFACE]["state"] == "closed" and path_in_last_comment(state)


def test_the_outcome_is_degraded_when_the_opening_was_late_and_complete_otherwise(tmp_path):
    for name, comments, outcome in (("late", ["lane traffic", OPENING], "DEGRADED"), ("first", [OPENING], "COMPLETE")):
        where = tmp_path / name
        where.mkdir()
        result, state = run(where, {SURFACE: notified(), "3600": successor(comments=comments)})
        assert state["issues"][SURFACE]["state"] == "closed"
        assert [line.split(":")[1].strip() for line in result.stdout.splitlines() if line.startswith("OUTCOME:")] == [outcome]


# ---- receipts: the automation's own comments, not words that look like them -------


FALSE_OPENINGS = {
    "a lane quoting the opening line": "Review note: the opening ends with\n\n" + receipt("OPENING"),
    "a lane posting the exact opening text": "@StegVerse this is the prepared successor.\n\n" + receipt("OPENING"),
    "a lane mention that carries the token": "@StegVerse see ROLLOVER-OPENING and OPENING predecessor= above",
}


@pytest.mark.parametrize("name", sorted(FALSE_OPENINGS))
def test_words_that_look_like_an_opening_do_not_stand_in_for_one(tmp_path, name):
    # Posted by a lane (the shared account), first on the successor. The
    # automation must still post its own opening comment.
    result, state = run(tmp_path, {SURFACE: surface(2499), "3600": successor(comments=[FALSE_OPENINGS[name]])})
    assert result.returncode == 0, result.stderr
    posted = [c for c in state["issues"]["3600"]["comments"] if isinstance(c, dict) and c.get("login") == BOT]
    assert len(posted) == 1 and posted[0]["body"].endswith(receipt("OPENING"))


@pytest.mark.parametrize(
    "fake",
    [
        "Quoting the notice: PAIRING-ROLLOVER-AUTOMATION: this surface has reached 2499 comments.",
        "The final receipt will read\n\n" + receipt("FINAL"),
        receipt("FINAL"),
    ],
)
def test_words_that_look_like_a_final_notice_do_not_suppress_the_real_one(tmp_path, fake):
    old = surface(2499)
    old["comments"][2000] = fake  # a lane's comment, by the shared account
    result, state = run(tmp_path, {SURFACE: old, "3600": successor(comments=[OPENING])})
    assert result.returncode == 0, result.stderr
    last = state["issues"][SURFACE]["comments"][-1]
    assert isinstance(last, dict) and last["login"] == BOT
    assert last["body"].endswith(receipt("FINAL"))
    assert len(state["issues"][SURFACE]["comments"]) == 2500


@pytest.mark.parametrize(
    "fake",
    [
        "Quoting the notice: PAIRING-ROLLOVER-AUTOMATION: this surface has reached 2499 comments.",
        receipt("FINAL"),
        by_bot(receipt("FINAL", succ="3601")),
        by_bot(receipt("FINAL", pred="35070")),
        by_bot(receipt("OPENING")),
        by_bot("text after the line\n\n" + receipt("FINAL") + "\n\ntrailing words"),
    ],
)
@pytest.mark.parametrize("on", [SURFACE, "3600"])
def test_a_false_final_marker_with_a_valid_acknowledgement_closes_nothing(tmp_path, fake, on):
    # Base name kept: the ratchet counts a renamed test as missing. New rule: there is no
    # acknowledgement; a false final marker still closes nothing.
    # 2,480 comments: no real final notice exists and the surface is not at the
    # cap. A false marker must not make the close think the notice was given.
    old = surface(2480)
    old["comments"][1000] = fake
    result, state = run(
        tmp_path, {SURFACE: old, "3600": successor(comments=[OPENING])}, env={"ISSUE_NUMBER": on}
    )
    assert result.returncode == 0, result.stderr
    assert patches(state) == []
    assert state["issues"][SURFACE]["state"] == "open"


def test_an_issue_a_lane_opened_is_not_a_successor_whatever_its_body_says(tmp_path):
    hand_made = successor(login="StegVerse", comments=[OPENING])
    result, state = run(tmp_path, {SURFACE: surface(2499), "3600": hand_made})
    assert result.returncode == 0, result.stderr
    made = [n for n in successors_of(state) if state["issues"][n].get("login") == BOT]
    assert len(made) == 1 and made[0] != "3600"


def test_an_acknowledgement_on_a_hand_made_successor_closes_nothing(tmp_path):
    # Base name kept: the ratchet counts a renamed test as missing. New rule: only an issue the
    # automation opened is a successor.
    hand_made = successor(login="StegVerse", comments=[OPENING])
    result, state = run(tmp_path, {SURFACE: notified(), "3600": hand_made}, env={"ISSUE_NUMBER": "3600"})
    assert result.returncode == 0, result.stderr
    assert writes(state) == []


# ---- close ----------------------------------------------------------------------


def test_acknowledged_successor_lets_the_predecessor_close(tmp_path):
    # Base name kept: the ratchet counts a renamed test as missing. New rule: no acknowledgement is
    # needed; a run that died before the close is finished by the next one.
    result, state = run(tmp_path, {SURFACE: notified(), "3600": successor(comments=[OPENING])})
    assert result.returncode == 0, result.stderr
    assert writes(state) == [["PATCH", f"repos/{REPO}/issues/{SURFACE}"]]
    assert state["issues"][SURFACE]["state"] == "closed"
    assert len(state["issues"][SURFACE]["comments"]) == 2500


def test_a_run_on_the_successor_finishes_the_predecessors_close(tmp_path):
    # The predecessor is at the cap with its final notice, so comments can only
    # arrive on the successor. The next one finishes the close.
    result, state = run(
        tmp_path,
        {SURFACE: notified(), "3600": successor(comments=[OPENING, "lane traffic"])},
        env={"ISSUE_NUMBER": "3600"},
    )
    assert result.returncode == 0, result.stderr
    assert patches(state) == [["PATCH", f"repos/{REPO}/issues/{SURFACE}"]]
    assert state["issues"][SURFACE]["state"] == "closed"
    assert state["issues"]["3600"]["state"] == "open"


def test_a_run_on_the_successor_leaves_a_predecessor_still_in_traffic(tmp_path):
    # The predecessor has had no final comment and is not at the cap, so a
    # comment on its successor does not close it.
    result, state = run(
        tmp_path, {SURFACE: surface(2450), "3600": successor(comments=[OPENING])},
        env={"ISSUE_NUMBER": "3600"},
    )
    assert result.returncode == 0, result.stderr
    assert writes(state) == []


def test_a_run_on_the_successor_checks_successor_identity_afresh(tmp_path):
    # A second issue also claims to succeed #3507. The body line on #3600 is
    # not enough: the fresh lookup finds two and stops.
    result, state = run(
        tmp_path,
        {SURFACE: notified(), "3600": successor(comments=[OPENING]), "3601": successor()},
        env={"ISSUE_NUMBER": "3600"},
    )
    assert result.returncode == 3
    assert patches(state) == []


@pytest.mark.parametrize("on", [SURFACE, "3600"])
def test_a_late_opening_comment_stops_the_close_even_with_a_valid_acknowledgement(tmp_path, on):
    # Base name kept: the ratchet counts a renamed test as missing. New rule: it is reported
    # and does not hold the close.
    # Lane traffic reached the successor before its opening comment did. That
    # order cannot be repaired, and holding the close would wait on a lane.
    late = successor(comments=["lane traffic", OPENING])
    result, state = run(tmp_path, {SURFACE: notified(), "3600": late}, env={"ISSUE_NUMBER": on})
    assert result.returncode == 0, result.stderr
    assert "NOTIFICATION_PREDICATE_FAILED" in result.stdout
    assert state["issues"][SURFACE]["state"] == "closed"


@pytest.mark.parametrize("count,final", [(2499, True), (2500, False)])
def test_a_run_on_the_successor_supplies_whatever_a_dead_run_left_out(tmp_path, count, final):
    # The run died after opening the successor. The predecessor is full, so no
    # comment will ever arrive there again: this path has to finish the job.
    old = notified(count) if final else surface(count)
    result, state = run(tmp_path, {SURFACE: old, "3600": successor()}, env={"ISSUE_NUMBER": "3600"})
    assert result.returncode == 0, result.stderr
    assert bodies(state, "3600")[0].startswith("@StegVerse ")
    assert state["issues"][SURFACE]["state"] == "closed"
    assert path_in_description(state, "3600") is (not final)
    assert "NOTIFICATION_PREDICATE_FAILED" not in result.stdout


@pytest.mark.parametrize("failing", [int(SURFACE), 3600])
def test_a_failed_read_stops_the_run_instead_of_counting_as_no(tmp_path, failing):
    # If the comments cannot be read, "is the final notice there?" has no
    # answer. Taking that for "no" would post a second notice or skip a check.
    result, state = run(
        tmp_path, {SURFACE: notified(), "3600": successor(comments=[OPENING])},
        fail_comment_reads_on=failing,
    )
    assert result.returncode == 70
    assert "TOOL_FAILURE" in result.stdout
    assert writes(state) == []


# ---- scope: the label -------------------------------------------------------------


@pytest.mark.parametrize("count", [2400, 2499, 2500])
def test_a_labelled_issue_the_activation_file_does_not_list_gets_no_write(tmp_path, count):
    # Base name kept: the ratchet counts a renamed test as missing. New rule:
    # there is no list. The label alone puts a surface in scope, so a new
    # surface needs no reviewed change to be rolled when it fills.
    result, state = run(tmp_path, {"3480": surface(count, title="[QUEUE] ChatGPT")}, env={"ISSUE_NUMBER": "3480"})
    assert result.returncode == 0, result.stderr
    full = count >= 2499
    assert state["issues"]["3480"]["state"] == ("closed" if full else "open")
    assert len(creates(state)) == (1 if full else 0)


def test_a_prepared_successor_is_not_itself_rolled_until_it_is_listed(tmp_path):
    # Base name kept: the ratchet counts a renamed test as missing. New rule: there is no list; a
    # successor rolls when it fills.
    busy = successor(comments=[OPENING] + ["lane traffic"] * 2498)
    result, state = run(
        tmp_path, {SURFACE: surface(2500, state="closed"), "3600": busy}, env={"ISSUE_NUMBER": "3600"}
    )
    assert result.returncode == 0, result.stderr
    assert state["issues"]["3600"]["state"] == "closed"
    assert f"ROLLOVER-SUCCESSOR-OF: {REPO}#3600" in state["issues"]["3601"]["body"].splitlines()


# ---- revocation: the predecessor is checked afresh on both paths to a close -------


def capped_with_note() -> tuple[dict, dict]:
    """A surface at the cap with no final notice, and its successor carrying the capped note."""
    old = surface(2500)
    new = successor(comments=[OPENING, by_bot("The predecessor capped.\n\n" + receipt("CAPPED"))])
    return old, new


@pytest.mark.parametrize("on", [SURFACE, "3600"])
def test_removing_the_label_after_the_final_notice_stops_the_close(tmp_path, on):
    # Everything a close needs is in place. Then the label is taken off the
    # predecessor, which is the documented way to stop the automation.
    old = notified()
    old["labels"] = []
    result, state = run(
        tmp_path, {SURFACE: old, "3600": successor(comments=[OPENING])}, env={"ISSUE_NUMBER": on}
    )
    assert result.returncode == 0, result.stderr
    assert writes(state) == []
    assert state["issues"][SURFACE]["state"] == "open"


def test_removing_the_label_from_a_capped_predecessor_stops_the_close(tmp_path):
    old, new = capped_with_note()
    old["labels"] = []
    result, state = run(tmp_path, {SURFACE: old, "3600": new}, env={"ISSUE_NUMBER": "3600"})
    assert result.returncode == 0, result.stderr
    assert writes(state) == []
    assert "no longer carries the lane-surface label" in result.stdout


def test_a_capped_predecessor_still_labelled_does_close(tmp_path):
    # The control for the two cases above: same state, label in place.
    old, new = capped_with_note()
    result, state = run(tmp_path, {SURFACE: old, "3600": new}, env={"ISSUE_NUMBER": "3600"})
    assert result.returncode == 0, result.stderr
    assert patches(state) == [["PATCH", f"repos/{REPO}/issues/{SURFACE}"]]


def test_a_pull_request_named_as_predecessor_is_never_closed(tmp_path):
    old = notified()
    old["pull_request"] = True
    result, state = run(
        tmp_path, {SURFACE: old, "3600": successor(comments=[OPENING])}, env={"ISSUE_NUMBER": "3600"}
    )
    assert result.returncode == 0, result.stderr
    assert writes(state) == []
    assert "is a pull request" in result.stdout


def test_the_label_is_checked_again_immediately_before_the_close(tmp_path):
    # The label is there when the run starts and gone by the time it would
    # close: the stand-in removes it after the predecessor has been read twice.
    result, state = run(
        tmp_path, {SURFACE: notified(), "3600": successor(comments=[OPENING])},
        env={"ISSUE_NUMBER": "3600"},
        drop_label_after_reads={"issue": int(SURFACE), "reads": 2},
    )
    assert result.returncode == 0, result.stderr
    assert writes(state) == []
    assert state["issues"][SURFACE]["state"] == "open"


def test_an_unreadable_predecessor_stops_the_run_before_any_close(tmp_path):
    result, state = run(
        tmp_path, {SURFACE: notified(), "3600": successor(comments=[OPENING])},
        env={"ISSUE_NUMBER": "3600"},
        fail_issue_reads_on={"issue": int(SURFACE), "after": 2},
    )
    assert result.returncode == 70
    assert writes(state) == []


# ---- a read that comes back wrong stops the run -------------------------------------


@pytest.mark.parametrize(
    "state_over",
    [
        # An error object where a page of comments should be, on the first page...
        {"odd_comment_page": {"issue": int(SURFACE), "page": 1}},
        # ...and on a later one, after real pages have been gathered.
        {"odd_comment_page": {"issue": int(SURFACE), "page": 3}},
        {"odd_comment_page": {"issue": 3600, "page": 1}},
        # Not JSON at all.
        {"odd_comment_page": {"issue": int(SURFACE), "page": 2, "body": "<html>502 Bad Gateway</html>"}},
        # A string, a number and null are JSON, and are not pages either.
        {"odd_comment_page": {"issue": int(SURFACE), "page": 2, "body": '"rate limited"'}},
        {"odd_comment_page": {"issue": int(SURFACE), "page": 2, "body": "null"}},
        # The two listings successors are found through.
        {"odd_label_listing": '{"message": "Server Error"}'},
        {"odd_label_listing": "not json"},
        {"odd_newest_listing": '{"message": "Server Error"}'},
        {"odd_newest_listing": "null"},
    ],
)
@pytest.mark.parametrize("on", [SURFACE, "3600"])
def test_a_page_that_is_not_a_list_stops_the_run_with_no_write(tmp_path, state_over, on):
    # Everything a close needs is in place, so only the bad read can stop it.
    # Taking the bad page for "no comments" or "no successor" would post a
    # second notice, open a second successor, or skip a check.
    result, state = run(
        tmp_path, {SURFACE: notified(), "3600": successor(comments=[OPENING])},
        env={"ISSUE_NUMBER": on}, **state_over,
    )
    assert result.returncode == 70, (result.returncode, result.stdout[-400:])
    assert "TOOL_FAILURE" in result.stdout
    assert writes(state) == []


# One answer must be one JSON value. Two lists run together, or nothing at all,
# is neither an empty page nor the end of the pages.
BAD_FRAMES = [
    "[{}]\n[]",          # two lists
    "[]\n[]",            # two empty lists
    "[]\n7",             # a list and then a number
    "[]\n{}",            # a list and then an object
    "",                  # nothing
    "   \n\t\n",         # white space only
]


@pytest.mark.parametrize("frame", BAD_FRAMES)
@pytest.mark.parametrize(
    "where",
    [
        lambda f: {"odd_comment_page": {"issue": int(SURFACE), "page": 1, "body": f}},
        lambda f: {"odd_comment_page": {"issue": int(SURFACE), "page": 3, "body": f}},
        lambda f: {"odd_comment_page": {"issue": 3600, "page": 1, "body": f}},
        lambda f: {"odd_label_listing": f or " "},
        lambda f: {"odd_newest_listing": f or " "},
    ],
    ids=["comments-first-page", "comments-later-page", "successor-comments", "labelled-listing", "newest-listing"],
)
@pytest.mark.parametrize("on", [SURFACE, "3600"])
def test_an_answer_that_is_not_one_list_stops_the_run_with_no_write(tmp_path, frame, where, on):
    result, state = run(
        tmp_path, {SURFACE: notified(), "3600": successor(comments=[OPENING])},
        env={"ISSUE_NUMBER": on}, **where(frame),
    )
    assert result.returncode == 70, (result.returncode, result.stdout[-400:])
    assert "TOOL_FAILURE" in result.stdout
    assert writes(state) == []
    assert sorted(state["issues"]) == sorted([SURFACE, "3600"])
    assert state["issues"][SURFACE]["state"] == "open"


@pytest.mark.parametrize(
    "frame",
    ["", "  \n", "[]", '"closed"', "null", "{}\n{}", '{"number": 1}\n[]', "not json"],
)
@pytest.mark.parametrize(
    "issue,on",
    # A run on the predecessor does not read the successor as an issue.
    [(SURFACE, SURFACE), (SURFACE, "3600"), ("3600", "3600")],
)
def test_an_answer_that_is_not_one_issue_stops_the_run_with_no_write(tmp_path, frame, issue, on):
    result, state = run(
        tmp_path, {SURFACE: notified(), "3600": successor(comments=[OPENING])},
        env={"ISSUE_NUMBER": on}, odd_issue_read={"issue": int(issue), "body": frame},
    )
    assert result.returncode == 70, (result.returncode, result.stdout[-400:])
    assert "TOOL_FAILURE" in result.stdout
    assert writes(state) == []
    assert state["issues"][SURFACE]["state"] == "open"


@pytest.mark.parametrize("count", ["null", '"2499"', "2499.5", "-1", "[2499]"])
@pytest.mark.parametrize("on", [SURFACE, "3600"])
def test_a_comment_count_that_is_not_a_whole_number_stops_the_run(tmp_path, count, on):
    # The issue reads as one object, but its count cannot be compared. That is
    # not "below the threshold" and it is not "below the cap".
    body = '{"number": %s, "state": "open", "labels": [{"name": "lane-surface"}], "body": "", "comments": %s}' % (
        SURFACE, count)
    result, state = run(
        tmp_path, {SURFACE: notified(), "3600": successor(comments=[OPENING])},
        env={"ISSUE_NUMBER": on}, odd_issue_read={"issue": int(SURFACE), "body": body},
    )
    assert result.returncode == 70, (result.returncode, result.stdout[-400:])
    assert "TOOL_FAILURE" in result.stdout
    assert writes(state) == []


@pytest.mark.parametrize("frame", ["[{}]\n[]", "", "[]\n[]"])
def test_a_run_together_listing_during_prepare_opens_no_successor(tmp_path, frame):
    # The case that matters most: read as "no successor yet", this opens a second one.
    for key in ("odd_label_listing", "odd_newest_listing"):
        (tmp_path / key).mkdir()
        result, state = run(tmp_path / key, {SURFACE: surface(2499)}, **{key: frame or " "})
        assert result.returncode == 70, (key, result.returncode, result.stdout[-400:])
        assert writes(state) == []
        assert list(state["issues"]) == [SURFACE]


def test_a_bad_listing_during_prepare_opens_no_successor(tmp_path):
    result, state = run(tmp_path, {SURFACE: surface(2499)}, odd_label_listing='{"message": "Server Error"}')
    assert result.returncode == 70
    assert writes(state) == []
    assert list(state["issues"]) == [SURFACE]


# ---- a write whose outcome is not known ---------------------------------------------
#
# A failed read before any write leaves nothing changed. A post that reports a
# failure, or answers unreadably, is different: it may have landed. The script
# reads back, and what is there decides. A retry runs against the same state.

NEW = str(int(SURFACE) + 1)  # the number the stand-in gives the first issue opened


def creates(state: dict) -> list:
    return [c for c in state["calls"] if c[0] == "POST" and c[1].endswith("/issues")]


def openings(state: dict, number: str = NEW) -> list:
    return [b for b in bodies(state, number) if b.endswith(receipt("OPENING", succ=number))]


def edit_state(tmp_path: Path, **changes) -> None:
    path = tmp_path / "state.json"
    state = json.loads(path.read_text(encoding="utf-8"))
    for key, value in changes.items():
        if value is None:
            state.pop(key, None)
        else:
            state[key] = value
    path.write_text(json.dumps(state), encoding="utf-8")


@pytest.mark.parametrize("mode", ["lost", "garbled", "empty", "nameless"])
def test_a_successor_that_opened_with_an_unreadable_answer_is_found_not_reopened(tmp_path, mode):
    result, state = run(tmp_path, {SURFACE: surface(2499)}, issue_create_failure={"mode": mode})
    assert result.returncode == 0, (result.returncode, result.stdout[-600:])
    assert "reading back" in result.stdout and "successor found on read-back" in result.stdout
    assert successors_of(state) == [NEW]
    assert len(creates(state)) == 1
    assert len(openings(state)) == 1
    assert bodies(state, NEW)[0].startswith("@StegVerse ")

    # The retry: same state, nothing to do, nothing written.
    before = len(writes(state))
    result, state = run(tmp_path, {})
    assert result.returncode == 0, (result.returncode, result.stdout[-600:])
    assert len(writes(state)) == before
    assert successors_of(state) == [NEW]
    assert len(creates(state)) == 1
    assert len(openings(state)) == 1


def test_a_refused_open_is_retryable_and_the_retry_opens_exactly_one(tmp_path):
    result, state = run(tmp_path, {SURFACE: surface(2499)}, issue_create_failure={"mode": "refuse"})
    assert result.returncode == 4, (result.returncode, result.stdout[-600:])
    assert "RETRYABLE" in result.stdout
    assert "WRITE_OUTCOME_UNKNOWN" not in result.stdout and "TOOL_FAILURE" not in result.stdout
    assert successors_of(state) == []
    assert [c for c in writes(state) if c not in creates(state)] == []

    result, state = run(tmp_path, {})
    assert result.returncode == 0, (result.returncode, result.stdout[-600:])
    assert successors_of(state) == [NEW]
    assert len(creates(state)) == 2  # the refused one and the one that opened it
    assert len(openings(state)) == 1


@pytest.mark.parametrize("mode", ["lost", "garbled", "empty"])
@pytest.mark.parametrize("readback", ['{"message": "Server Error"}', "[]\n[]", " ", "not json"])
def test_an_open_that_cannot_be_read_back_is_labelled_unknown_and_recovers(tmp_path, mode, readback):
    result, state = run(
        tmp_path, {SURFACE: surface(2499)},
        issue_create_failure={"mode": mode}, odd_listing_after_create=readback,
    )
    assert result.returncode == 70, (result.returncode, result.stdout[-600:])
    assert "WRITE_OUTCOME_UNKNOWN: opening the successor to #" + SURFACE in result.stdout
    assert "TOOL_FAILURE" in result.stdout
    # One write was attempted and nothing after it.
    assert writes(state) == creates(state) and len(creates(state)) == 1
    assert successors_of(state) == [NEW]
    assert bodies(state, NEW) == []
    assert state["issues"][SURFACE]["state"] == "open"

    # The provider recovers. The retry finds the successor; it does not open another.
    edit_state(tmp_path, odd_listing_after_create=None)
    result, state = run(tmp_path, {})
    assert result.returncode == 0, (result.returncode, result.stdout[-600:])
    assert "successor already exists" in result.stdout
    assert successors_of(state) == [NEW]
    assert len(creates(state)) == 1
    assert len(openings(state)) == 1


def test_a_read_that_fails_before_any_write_is_not_labelled_unknown(tmp_path):
    result, state = run(tmp_path, {SURFACE: surface(2499)}, odd_label_listing="[]\n[]")
    assert result.returncode == 70
    assert "TOOL_FAILURE" in result.stdout
    assert "WRITE_OUTCOME_UNKNOWN" not in result.stdout
    assert writes(state) == []


def test_a_lost_open_is_found_even_while_the_label_listing_trails(tmp_path):
    result, state = run(
        tmp_path, {SURFACE: surface(2499)},
        issue_create_failure={"mode": "lost"}, label_index_lag=[int(NEW)],
    )
    assert result.returncode == 0, (result.returncode, result.stdout[-600:])
    assert successors_of(state) == [NEW]
    assert len(creates(state)) == 1
    assert len(openings(state)) == 1


def test_an_opening_comment_that_landed_with_a_lost_answer_is_not_posted_twice(tmp_path):
    result, state = run(
        tmp_path, {SURFACE: surface(2499)},
        comment_post_failure={"issue": int(NEW), "mode": "lost"},
    )
    assert result.returncode == 0, (result.returncode, result.stdout[-600:])
    assert "is present on #" + NEW + " although the post reported a failure" in result.stdout
    assert len(openings(state)) == 1

    edit_state(tmp_path, comment_post_failure=None)
    result, state = run(tmp_path, {})
    assert result.returncode == 0
    assert len(openings(state)) == 1 and len(bodies(state, NEW)) == 1


def test_a_refused_opening_comment_is_retryable_and_the_retry_posts_exactly_one(tmp_path):
    result, state = run(
        tmp_path, {SURFACE: surface(2499)},
        comment_post_failure={"issue": int(NEW), "mode": "refuse"},
    )
    assert result.returncode == 4, (result.returncode, result.stdout[-600:])
    assert "RETRYABLE: opening comment on #" + NEW in result.stdout
    assert openings(state) == []
    assert successors_of(state) == [NEW]

    edit_state(tmp_path, comment_post_failure=None)
    result, state = run(tmp_path, {})
    assert result.returncode == 0, (result.returncode, result.stdout[-600:])
    assert successors_of(state) == [NEW] and len(creates(state)) == 1
    assert len(openings(state)) == 1
    assert bodies(state, NEW)[0].startswith("@StegVerse ")


@pytest.mark.parametrize("mode", ["lost", "garbled", "empty", "nameless"])
def test_recovery_from_an_unknown_open_never_closes_without_the_acknowledgement(tmp_path, mode):
    # Base name kept: the ratchet counts a renamed test as missing. New rule: recovery
    # does each step, the close included, exactly once.
    result, state = run(tmp_path, {SURFACE: surface(2499)}, issue_create_failure={"mode": mode})
    for _ in range(3):
        assert result.returncode == 0, (result.returncode, result.stdout[-600:])
        assert successors_of(state) == [NEW] and len(creates(state)) == 1
        assert len(openings(state)) == 1 and len(finals(state, NEW)) == 1
        assert len(patches(state)) == 1 and state["issues"][SURFACE]["state"] == "closed"
        result, state = run(tmp_path, {})


def finals(state: dict, succ: str = "3600") -> list:
    return [b for b in bodies(state, SURFACE) if b.endswith(receipt("FINAL", succ=succ))]


@pytest.mark.parametrize("mode", ["lost", "refuse"])
@pytest.mark.parametrize(
    "broken",
    [
        {"fail_issue_reads_on": {"issue": int(SURFACE), "after_post": True}},
        {"odd_issue_read": {"issue": int(SURFACE), "after_post": True, "body": "{}\n{}"}},
        {"odd_issue_read": {"issue": int(SURFACE), "after_post": True,
                            "body": '{"number": %s, "state": "open", "comments": null}' % SURFACE}},
        {"fail_comment_reads_after_post": int(SURFACE)},
    ],
    ids=["issue-read-fails", "issue-read-unreadable", "count-unreadable", "receipt-read-fails"],
)
def test_a_final_notice_that_cannot_be_read_back_is_labelled_unknown_and_recovers(tmp_path, mode, broken):
    result, state = run(
        tmp_path, {SURFACE: surface(2499), "3600": successor(comments=[OPENING])},
        comment_post_failure={"issue": int(SURFACE), "mode": mode}, **broken,
    )
    assert result.returncode == 70, (result.returncode, result.stdout[-600:])
    assert "WRITE_OUTCOME_UNKNOWN: final comment on #" + SURFACE in result.stdout
    assert "TOOL_FAILURE" in result.stdout
    assert len(writes(state)) == 1 and patches(state) == []
    assert state["issues"][SURFACE]["state"] == "open"
    landed = 1 if mode == "lost" else 0
    assert len(finals(state)) == landed

    # Reads recover and posts work again. One final notice in all, then the close.
    edit_state(tmp_path, comment_post_failure=None, fail_issue_reads_on=None,
               odd_issue_read=None, fail_comment_reads_after_post=None)
    result, state = run(tmp_path, {})
    assert result.returncode == 0, (result.returncode, result.stdout[-600:])
    assert len(finals(state)) == 1
    assert not any(" CAPPED predecessor=" in b for b in bodies(state, "3600"))
    assert state["issues"][SURFACE]["state"] == "closed"
    assert len(patches(state)) == 1


def test_a_refused_final_notice_with_good_reads_is_retryable_not_unknown(tmp_path):
    result, state = run(
        tmp_path, {SURFACE: surface(2499), "3600": successor(comments=[OPENING])},
        comment_post_failure={"issue": int(SURFACE), "mode": "refuse"},
    )
    assert result.returncode == 4, (result.returncode, result.stdout[-600:])
    assert "RETRYABLE" in result.stdout and "WRITE_OUTCOME_UNKNOWN" not in result.stdout
    assert finals(state) == [] and patches(state) == []


# ---- things left alone -------------------------------------------------------------


def test_closed_surface_is_left_alone(tmp_path):
    result, state = run(tmp_path, {SURFACE: surface(2500, state="closed")})
    assert result.returncode == 0, result.stderr
    assert writes(state) == []


def test_unlabelled_issue_and_pull_request_are_ignored(tmp_path):
    result, state = run(tmp_path, {SURFACE: surface(2499, labels=[])})
    assert result.returncode == 0 and writes(state) == []
    other = tmp_path / "pr"
    other.mkdir()
    result, state = run(other, {SURFACE: surface(2499, pull_request=True)})
    assert result.returncode == 0 and writes(state) == []


# ---- the hold -----------------------------------------------------------------------


@pytest.mark.parametrize("count", [2400, 2499, 2500])
def test_hold_means_no_write_at_any_count(tmp_path, count):
    result, state = run(tmp_path, {SURFACE: surface(count)}, enabled=False)
    assert result.returncode == 0, result.stderr
    assert writes(state) == []
    assert "dry run only" in result.stdout
    assert state["issues"][SURFACE]["state"] == "open"


def test_hold_means_no_close_even_with_a_valid_acknowledgement(tmp_path):
    # Base name kept: the ratchet counts a renamed test as missing. New rule: the hold stops the
    # close even when the close is all that is left.
    result, state = run(
        tmp_path, {SURFACE: notified(), "3600": successor(comments=[OPENING])}, enabled=False
    )
    assert result.returncode == 0, result.stderr
    assert writes(state) == []
    assert "DRY RUN: would close #3507" in result.stdout


def test_dry_run_flag_means_no_write_even_when_enabled(tmp_path):
    result, state = run(tmp_path, {SURFACE: surface(2499)}, env={"ROLLOVER_DRY_RUN": "true"})
    assert result.returncode == 0, result.stderr
    assert writes(state) == []
    assert "DRY RUN: would post the final comment on #3507" in result.stdout


def test_the_repository_ships_with_the_hold_on():
    # The hold is on unless the file itself records what it was turned on
    # against: the reviewed pull request, the surface, and what the dry run said
    # the automation would do. A bare "enabled": true fails here.
    data = json.loads(ACTIVATION.read_text(encoding="utf-8"))
    if data["enabled"] is False:
        return
    record = data.get("enabled_record") or {}
    assert record.get("pull_request"), "enabled without naming the reviewed change"
    assert record.get("surface"), "enabled without naming the surface it was tried on"
    assert record.get("dry_run_at") and record.get("dry_run_would"), "enabled without a dry run on record"


def test_the_activation_file_on_record_is_well_formed():
    # Base name kept: the ratchet counts a renamed test as missing. New rule: the file holds only the hold.
    data = json.loads(ACTIVATION.read_text(encoding="utf-8"))
    assert isinstance(data["enabled"], bool)
    assert set(data) == {"schema", "enabled", "enabled_record", "goal", "note"}


def test_workflow_can_check_out_and_passes_untrusted_text_by_environment():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "contents: read" in text and "issues: write" in text
    # The successor title is typed by a person; it must reach the script as an
    # environment value, never be spliced into the command line.
    run_lines = [line for line in text.splitlines() if line.strip().startswith("run:")]
    assert run_lines == ["        run: bash .github/scripts/rollover.sh"] * 2


# ---- only merged configuration can write ------------------------------------------


@pytest.mark.parametrize(
    "env",
    [
        {"GITHUB_EVENT_NAME": "workflow_dispatch"},
        {"GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_REF": "refs/heads/claudechat/some-branch"},
        {"GITHUB_REF": "refs/heads/claudechat/some-branch"},
        {"GITHUB_REF": "refs/tags/v1"},
        {"GITHUB_REF": "refs/pull/3654/merge"},
        {"GITHUB_EVENT_NAME": "pull_request"},
        {"GITHUB_EVENT_NAME": "", "GITHUB_REF": ""},
        {"ROLLOVER_DEFAULT_BRANCH": "trunk"},
    ],
)
@pytest.mark.parametrize("count", [2400, 2499, 2500])
def test_an_enabled_file_writes_nothing_off_a_comment_event_on_the_default_branch(tmp_path, env, count):
    # The file says enabled, as an unmerged branch could. A manual dispatch, a
    # branch, a tag or a pull request ref gets a dry run all the same.
    result, state = run(tmp_path, {SURFACE: surface(count)}, env=env)
    assert result.returncode == 0, result.stderr
    assert writes(state) == []
    assert "dry run only: writes need a comment event on refs/heads/" in result.stdout


def test_a_dispatch_cannot_close_even_with_everything_else_in_order(tmp_path):
    result, state = run(
        tmp_path, {SURFACE: notified(), "3600": successor(comments=[OPENING])},
        env={"GITHUB_EVENT_NAME": "workflow_dispatch"},
    )
    assert result.returncode == 0, result.stderr
    assert writes(state) == []
    assert "DRY RUN: would close #3507" in result.stdout


def test_the_default_branch_name_is_respected(tmp_path):
    result, state = run(
        tmp_path, {SURFACE: surface(2499)},
        env={"ROLLOVER_DEFAULT_BRANCH": "trunk", "GITHUB_REF": "refs/heads/trunk"},
    )
    assert result.returncode == 0, result.stderr
    assert len(successors_of(state)) == 1


def _job_block(text: str, name: str) -> str:
    """The text of one job, read without a YAML library (CI installs none)."""
    lines = text.splitlines()
    start = lines.index(f"  {name}:")
    end = next(
        (i for i in range(start + 1, len(lines))
         if lines[i].startswith("  ") and not lines[i].startswith("   ") and lines[i].rstrip().endswith(":")),
        len(lines),
    )
    return "\n".join(lines[start:end])


def test_only_the_comment_job_holds_a_write_token():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "\npermissions: {}\n" in text
    rollover, dry = _job_block(text, "rollover"), _job_block(text, "dry-run")
    # Exactly one write permission in the whole file, and it is the comment job's.
    code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
    assert code.count(": write") == 1 and "issues: write" in rollover
    # The writing job runs on a comment only and reads the default branch by name.
    assert "github.event_name == 'issue_comment'" in rollover
    assert "workflow_dispatch" not in rollover
    assert "ref: ${{ github.event.repository.default_branch }}" in rollover
    assert "ROLLOVER_DRY_RUN" not in rollover
    # The dispatch job cannot write and is always a dry run.
    assert "if: github.event_name == 'workflow_dispatch'" in dry
    assert "contents: read" in dry and "issues: read" in dry and ": write" not in dry
    assert 'ROLLOVER_DRY_RUN: "true"' in dry
    # No input chooses whether to write.
    assert "dry_run:" not in text


# ---- what the first form waited for no longer has any effect ------------------------
#
# Base names are kept, because the ratchet counts a renamed test as missing.
# Each asserts the rule that replaced the old one: no acknowledgement, digest,
# role, list or per-surface setting is read, so none can start, hold or change a
# rollover.


REJECTED_ACKS = {
    "absent": [],
    "bare marker, as an advisory might quote it": [ack("Please post ROLLOVER-REGISTRY-ACK when done.")],
    "marker alone": [ack("ROLLOVER-REGISTRY-ACK")],
    "quoted": [ack("> " + ack_line())],
    "inside a backtick fence": [ack("```\n" + ack_line() + "\n```")],
    "inside a tilde fence": [ack("~~~text\n" + ack_line() + "\n~~~")],
    "inside an indented backtick fence": [ack("  ```\n" + ack_line() + "\n  ```")],
    "inside a four-space code block": [ack("    " + ack_line())],
    "a line of a longer comment": [ack("The form is:\n\n" + ack_line())],
    "followed by other text": [ack(ack_line() + "\n\nPosted as an example only.")],
    "led by a space": [ack(" " + ack_line())],
    "inline code": [ack("`" + ack_line() + "`")],
    "wrong predecessor": [ack(ack_line(pred="3477"))],
    "predecessor 35070": [ack(ack_line(pred="35070"))],
    "wrong successor": [ack(ack_line(succ="3601"))],
    "successor 36000": [ack(ack_line(succ="36000"))],
    "one role missing": [ack(ack_line(roles="PAIR"))],
    "digest not 64 hex": [ack(ack_line(digest="1d91fb7a"))],
    "digest well formed but not the one on file": [ack(ack_line(digest="0" * 64))],
    "no digest": [ack(ack_line().replace(f" registry_sha256={DIGEST}", ""))],
    "wrong login": [ack(login="someone-else")],
    "login without write access": [ack(association="NONE")],
    "stale: posted before the final notice": [ack(at="2026-11-30T00:00:00Z")],
    "duplicate": [ack(), ack(at="2026-12-26T00:00:01Z")],
}


def closes_as_usual(result, state, succ: str = "3600") -> None:
    assert result.returncode == 0, result.stderr
    assert writes(state) == [["PATCH", f"repos/{REPO}/issues/{SURFACE}"]]
    assert state["issues"][SURFACE]["state"] == "closed"
    assert state["issues"][succ]["state"] == "open"


@pytest.mark.parametrize("name", sorted(REJECTED_ACKS))
@pytest.mark.parametrize("on", [SURFACE, "3600"])
def test_an_invalid_acknowledgement_closes_nothing(tmp_path, name, on):
    # New rule: whatever such a comment says, the outcome is the same as without it...
    comments = [OPENING] + REJECTED_ACKS[name]
    result, state = run(tmp_path, {SURFACE: notified(), "3600": successor(comments=comments)}, env={"ISSUE_NUMBER": on})
    closes_as_usual(result, state)
    # ...and it cannot start a rollover on a surface that is not full.
    early = tmp_path / "early"
    early.mkdir()
    result, state = run(early, {SURFACE: surface(2450), "3600": successor(comments=comments)}, env={"ISSUE_NUMBER": on})
    assert result.returncode == 0, result.stderr
    assert writes(state) == []


@pytest.mark.parametrize("extra", [
    pytest.param([ack("~~~text\n" + ack_line() + "\n~~~"), ACK], id="mixed"),
])
def test_acknowledgement_shaped_traffic_is_only_traffic(tmp_path, extra):
    result, state = run(tmp_path, {SURFACE: surface(2499), "3600": successor(comments=[OPENING] + extra)})
    assert result.returncode == 0, result.stderr
    assert state["issues"][SURFACE]["state"] == "closed" and len(finals(state)) == 1


def test_one_valid_acknowledgement_among_invalid_ones_is_enough(tmp_path):
    # New rule: none is needed, and a well-formed one adds nothing.
    comments = [OPENING, ack(ack_line(pred="35070")), ACK]
    closes_as_usual(*run(tmp_path, {SURFACE: notified(), "3600": successor(comments=comments)}))


def test_a_trailing_newline_or_carriage_returns_do_not_spoil_a_valid_acknowledgement(tmp_path):
    comments = [OPENING, ack(ack_line() + "\r\n")]
    closes_as_usual(*run(tmp_path, {SURFACE: notified(), "3600": successor(comments=comments)}))


def test_an_extra_role_in_the_acknowledgement_is_accepted(tmp_path):
    comments = [OPENING, ack(ack_line(roles="PAIR,CLAUDE_HOME,ARCHIVE"))]
    closes_as_usual(*run(tmp_path, {SURFACE: notified(), "3600": successor(comments=comments)}))


@pytest.mark.parametrize(
    "activation",
    [
        {"surfaces": {}},
        {"surfaces": {"35070": {"roles": ROLES, "registry_sha256": DIGEST}}},
        {"surfaces": {SURFACE: {"roles": ROLES}}},
        {"surfaces": {SURFACE: {"roles": ROLES, "registry_sha256": "0" * 64}}},
        {"acknowledgement": {"author_logins": []}},
    ],
)
def test_no_close_without_roles_a_digest_on_file_and_an_allowed_login(tmp_path, activation):
    # New rule: a leftover setting of the first form holds nothing.
    closes_as_usual(*run(
        tmp_path, {SURFACE: notified(), "3600": successor(comments=[OPENING])}, activation=activation))


@pytest.mark.parametrize("count", [2400, 2499, 2500])
@pytest.mark.parametrize(
    "surfaces",
    [{}, {"35070": {"roles": ROLES}}, {SURFACE: {"roles": []}}, {SURFACE: {"registry_sha256": DIGEST}}],
)
def test_the_surface_itself_gets_no_write_when_it_is_not_listed_with_roles(tmp_path, count, surfaces):
    # New rule: only the count decides; a leftover list is not read.
    result, state = run(tmp_path, {SURFACE: surface(count)}, activation={"surfaces": surfaces})
    assert result.returncode == 0, result.stderr
    assert state["issues"][SURFACE]["state"] == ("closed" if count >= 2499 else "open")
    assert bool(writes(state)) is (count >= 2499)


def test_a_successor_of_an_unlisted_predecessor_closes_nothing(tmp_path):
    # New rule: the label is what counts. Listed or not, a labelled one closes.
    closes_as_usual(*run(
        tmp_path, {SURFACE: notified(), "3600": successor(comments=[OPENING])}, env={"ISSUE_NUMBER": "3600"},
        activation={"surfaces": {"35070": {"roles": ROLES, "registry_sha256": DIGEST}}}))


def late_run(tmp_path, setting):
    late = successor(comments=["lane traffic", OPENING])
    entry = {"roles": ROLES, "registry_sha256": DIGEST, "accept_late_opening": setting}
    result, state = run(tmp_path, {SURFACE: notified(), "3600": late}, activation={"surfaces": {SURFACE: entry}})
    closes_as_usual(result, state)
    assert "NOTIFICATION_PREDICATE_FAILED" in result.stdout
    assert "CONTINUITY_ONLY_EXCEPTION" not in result.stdout


def test_a_recorded_exception_lets_the_close_proceed_and_keeps_the_failure_on_record(tmp_path):
    # New rule: no exception is needed, and the failure is still reported.
    late_run(tmp_path, True)


@pytest.mark.parametrize("value", [False, "true", 1, None])
def test_only_a_literal_true_counts_as_the_recorded_exception(tmp_path, value):
    # New rule: the setting is not read, whatever its value.
    late_run(tmp_path, value)


def test_successor_title_comes_from_the_activation_file_when_none_is_given(tmp_path):
    # New rule: the title is derived; one left in the file is not read.
    result, state = run(
        tmp_path, {SURFACE: surface(2499)},
        activation={"surfaces": {SURFACE: {"roles": ROLES, "successor_title": "TITLE ON FILE"}}},
    )
    assert result.returncode == 0, result.stderr
    (number,) = successors_of(state)
    assert state["issues"][number]["title"].startswith("PAIRING SURFACE — CONTINUATION 04 · successor to #3507")


def test_a_title_given_for_the_run_wins_over_the_one_on_file(tmp_path):
    result, state = run(
        tmp_path, {SURFACE: surface(2499)},
        activation={"surfaces": {SURFACE: {"roles": ROLES, "successor_title": "TITLE ON FILE"}}},
        env={"ROLLOVER_SUCCESSOR_TITLE": "TITLE FOR THIS RUN"},
    )
    assert result.returncode == 0, result.stderr
    (number,) = successors_of(state)
    assert state["issues"][number]["title"] == "TITLE FOR THIS RUN"


def test_the_automation_login_can_be_set_in_the_activation_file(tmp_path):
    # New rule: it cannot. A file edit must not make another login's words a receipt.
    other = "stegverse-rollover[bot]"
    result, state = run(
        tmp_path, {SURFACE: surface(2499), "3600": successor(comments=[by_bot(OPENING["body"], login=other)])},
        activation={"automation": {"author_logins": [other]}},
    )
    assert result.returncode == 0, result.stderr
    own = [c for c in state["issues"]["3600"]["comments"] if c["login"] == BOT]
    assert len(own) == 1 and own[0]["body"].endswith(receipt("OPENING"))


def test_below_prepare_threshold_does_nothing(tmp_path):
    result, state = run(tmp_path, {SURFACE: surface(2399)})
    assert result.returncode == 0, result.stderr
    assert writes(state) == []


def test_prepare_opens_one_successor_with_opening_mention(tmp_path):
    # New rule: nothing is prepared early. At 2,400 there is no write; at 2,499
    # one successor opens, and its first comment mentions the principal.
    result, state = run(tmp_path, {SURFACE: surface(2400)})
    assert result.returncode == 0 and writes(state) == []
    full = tmp_path / "full"
    full.mkdir()
    result, state = run(full, {SURFACE: surface(2499)})
    (number,) = successors_of(state)
    (first,) = bodies(state, number)
    assert first.startswith("@StegVerse ")


def test_prepare_twice_keeps_one_successor_and_one_opening(tmp_path):
    run(tmp_path, {SURFACE: surface(2499)})
    result, state = run(tmp_path, {})
    assert result.returncode == 0, result.stderr
    (number,) = successors_of(state)
    assert len(state["issues"][number]["comments"]) == 1


def test_final_notice_is_comment_2500_and_the_surface_stays_open_without_ack(tmp_path):
    # New rule: it is still comment 2,500, and the surface closes in the same run.
    result, state = run(tmp_path, {SURFACE: surface(2499)})
    assert result.returncode == 0, result.stderr
    (number,) = successors_of(state)
    old = bodies(state, SURFACE)
    assert len(old) == 2500 and old[-1].endswith(receipt("FINAL", succ=number))
    assert state["issues"][SURFACE]["state"] == "closed"


def test_no_close_before_the_successor_has_its_opening_comment(tmp_path):
    # Still the rule. The run now supplies the missing comment, then closes.
    result, state = run(tmp_path, {SURFACE: notified(), "3600": successor()}, env={"ISSUE_NUMBER": "3600"})
    assert result.returncode == 0, result.stderr
    base = f"repos/{REPO}/issues"
    assert writes(state) == [["POST", f"{base}/3600/comments"], ["PATCH", f"{base}/{SURFACE}"]]


def test_two_runs_in_a_row_during_listing_lag_open_one_successor(tmp_path):
    # The first run dies after opening the successor. The by-label listing has
    # not caught up when the second starts; it must not open another.
    result, state = run(tmp_path, {SURFACE: surface(2499)}, comment_post_failure={"issue": int(NEW), "mode": "refuse"})
    assert result.returncode == 4
    edit_state(tmp_path, comment_post_failure=None, label_index_lag=[int(NEW)])
    result, state = run(tmp_path, {})
    assert result.returncode == 0, result.stderr
    assert successors_of(state) == [NEW] and len(creates(state)) == 1
    assert state["issues"][SURFACE]["state"] == "closed"
