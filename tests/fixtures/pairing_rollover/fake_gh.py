#!/usr/bin/env python3
"""A stand-in for the `gh` CLI, for the pairing-rollover tests only.

It serves the handful of `gh api` calls .github/scripts/rollover.sh makes from
a JSON state file (FAKE_GH_STATE), records every call, and refuses a comment on
an issue that already holds 2,500, as GitHub does. A test can also make a
comment post fail in a chosen way (comment_post_failure). No network.
"""
import json
import os
import re
import sys

CAP = 2500
# What the script posts, it posts as the workflow's own identity.
BOT = "github-actions[bot]"


def main() -> int:
    path = os.environ["FAKE_GH_STATE"]
    with open(path, encoding="utf-8") as handle:
        state = json.load(handle)
    args = sys.argv[1:]
    if not args or args[0] != "api":
        print("fake gh: only `gh api` is served", file=sys.stderr)
        return 64
    args = args[1:]
    method, target, fields = "GET", None, {}
    i = 0
    while i < len(args):
        if args[i] == "-X":
            method = args[i + 1]
            i += 2
        elif args[i] == "-f":
            key, _, value = args[i + 1].partition("=")
            if key.endswith("[]"):
                fields.setdefault(key[:-2], []).append(value)
            else:
                fields[key] = value
            i += 2
        else:
            target = args[i]
            i += 1
    state.setdefault("calls", []).append([method, target])
    repo = state["repo"]
    issues = state["issues"]

    def save() -> None:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(state, handle)

    def view(number: str) -> dict:
        issue = issues[number]
        out = {
            "number": int(number),
            "state": issue["state"],
            "title": issue["title"],
            "body": issue.get("body", ""),
            "comments": len(issue["comments"]),
            "labels": [{"name": name} for name in issue.get("labels", [])],
            "html_url": f"https://github.com/{repo}/issues/{number}",
            "user": {"login": issue.get("login", "StegVerse")},
        }
        if issue.get("pull_request"):
            out["pull_request"] = {}
        return out

    base = f"repos/{repo}/issues"
    match = re.fullmatch(re.escape(base) + r"/(\d+)", target or "")
    if match and method == "GET":
        number = match.group(1)
        seen = state.setdefault("issue_reads", {})
        seen[number] = seen.get(number, 0) + 1
        failing = state.get("fail_issue_reads_on") or {}
        posted = number in state.get("posts_attempted", [])
        if str(failing.get("issue")) == number and seen[number] > failing.get("after", 0) \
                and (posted or not failing.get("after_post")):
            save()
            print("HTTP 502: Server Error", file=sys.stderr)
            return 1
        odd = state.get("odd_issue_read") or {}
        if str(odd.get("issue")) == number and seen[number] > odd.get("after", 0) \
                and (posted or not odd.get("after_post")):
            # An answer that is not one issue object.
            save()
            print(odd.get("body", ""))
            return 0
        dropping = state.get("drop_label_after_reads") or {}
        if str(dropping.get("issue")) == number and seen[number] > dropping.get("reads", 0):
            issues[number]["labels"] = []
        print(json.dumps(view(match.group(1))))
        save()
        return 0
    if match and method == "PATCH":
        issues[match.group(1)]["state"] = fields.get("state", issues[match.group(1)]["state"])
        issues[match.group(1)]["body"] = fields.get("body", issues[match.group(1)].get("body", ""))
        print(json.dumps(view(match.group(1))))
        save()
        return 0
    def comment_view(entry) -> dict:
        # A comment is stored as its text, or as a record when a test needs to
        # set who posted it and when.
        record = entry if isinstance(entry, dict) else {"body": entry}
        return {
            "body": record["body"],
            "created_at": record.get("at", "2026-12-01T00:00:00Z"),
            "user": {"login": record.get("login", "StegVerse")},
            "author_association": record.get("association", "OWNER"),
        }

    match = re.fullmatch(re.escape(base) + r"/(\d+)/comments\?per_page=(\d+)&page=(\d+)", target or "")
    if match and method == "GET":
        number, per_page, page = match.group(1), int(match.group(2)), int(match.group(3))
        odd = state.get("odd_comment_page") or {}
        if str(odd.get("issue")) == number and page == odd.get("page", 1):
            # A page that is not a list of comments, as a provider error body would be.
            save()
            print(odd.get("body", '{"message": "Server Error"}'))
            return 0
        after = state.get("fail_comment_reads_after_post")
        if after is not None and int(after) == int(number) and number in state.get("posts_attempted", []):
            save()
            print("HTTP 502: Server Error", file=sys.stderr)
            return 1
        if state.get("fail_comment_reads_on") == int(number):
            save()
            print("HTTP 502: Server Error", file=sys.stderr)
            return 1
        comments = issues[number]["comments"]
        chunk = comments[(page - 1) * per_page: page * per_page]
        print(json.dumps([comment_view(entry) for entry in chunk]))
        save()
        return 0
    match = re.fullmatch(re.escape(base) + r"/(\d+)/comments", target or "")
    if match and method == "POST":
        number = match.group(1)
        state.setdefault("posts_attempted", []).append(number)
        failure = state.get("comment_post_failure") or {}
        if str(failure.get("issue")) == number:
            mode = failure["mode"]
            if mode == "lost":
                # The comment lands but the caller never hears so.
                issues[number]["comments"].append({"body": fields["body"], "at": "2026-12-25T00:00:00Z", "login": BOT})
            elif mode == "race":
                # Someone else takes the last slot first.
                issues[number]["comments"].append("a comment that landed first")
            save()
            print(failure.get("stderr", "HTTP 500: Server Error"), file=sys.stderr)
            return 1
        if len(issues[number]["comments"]) >= CAP:
            save()
            print("HTTP 403: Commenting is disabled on issues with more than 2500 comments", file=sys.stderr)
            return 1
        state["clock"] = state.get("clock", 0) + 1
        issues[number]["comments"].append(
            {"body": fields["body"], "at": "2026-12-25T00:00:%02dZ" % state["clock"], "login": BOT}
        )
        renaming = state.get("rename_after_post") or {}
        if str(renaming.get("on")) == number:
            # Someone renames an issue just after this comment lands, once.
            issues[str(renaming["issue"])]["title"] = renaming["title"]
            del state["rename_after_post"]
        print(json.dumps({"body": fields["body"]}))
        save()
        return 0
    match = re.fullmatch(re.escape(base) + r"\?labels=([^&]+)&state=all&per_page=(\d+)&page=(\d+)", target or "")
    if match and method == "GET":
        label, per_page, page = match.group(1), int(match.group(2)), int(match.group(3))
        if state.get("odd_listing_after_create") and state.get("created"):
            save()
            print(state["odd_listing_after_create"])
            return 0
        if state.get("odd_label_listing"):
            save()
            print(state["odd_label_listing"])
            return 0
        # label_index_lag: issues the by-label listing has not caught up with.
        lagging = [str(n) for n in state.get("label_index_lag", [])]
        labelled = [
            view(n) for n, issue in issues.items()
            if label in issue.get("labels", []) and n not in lagging
        ]
        print(json.dumps(labelled[(page - 1) * per_page: page * per_page]))
        save()
        return 0
    if target == base + "?state=all&sort=created&direction=desc&per_page=100" and method == "GET":
        if state.get("odd_listing_after_create") and state.get("created"):
            save()
            print(state["odd_listing_after_create"])
            return 0
        if state.get("odd_newest_listing"):
            save()
            print(state["odd_newest_listing"])
            return 0
        newest = sorted(issues, key=int, reverse=True)[:100]
        print(json.dumps([view(n) for n in newest]))
        save()
        return 0
    if target == base and method == "POST":
        # issue_create_failure: what happens to the next `times` posts that open an issue.
        #   refuse   nothing is opened and the post fails
        #   lost     the issue is opened but the post reports a failure
        #   garbled  the issue is opened and the answer is two objects run together
        #   empty    the issue is opened and the answer is nothing
        #   nameless the issue is opened and the answer is one object with no number
        failure = state.get("issue_create_failure") or {}
        mode = failure.get("mode") if failure.get("times", 1) > state.get("create_failures", 0) else None
        if mode:
            state["create_failures"] = state.get("create_failures", 0) + 1
        if mode == "refuse":
            save()
            print("HTTP 500: Server Error", file=sys.stderr)
            return 1
        number = str(max(int(n) for n in issues) + 1)
        issues[number] = {
            "state": "open",
            "title": fields["title"],
            "body": fields["body"],
            "labels": fields.get("labels", []),
            "comments": [],
            "login": BOT,
        }
        state["created"] = True
        save()
        if mode == "lost":
            print("HTTP 502: Bad Gateway", file=sys.stderr)
            return 1
        if mode == "garbled":
            print(json.dumps(view(number)) + "\n" + json.dumps(view(number)))
        elif mode == "empty":
            pass
        elif mode == "nameless":
            print('{"message": "accepted"}')
        else:
            print(json.dumps(view(number)))
        return 0
    save()
    print(f"fake gh: unserved call {method} {target}", file=sys.stderr)
    return 65


if __name__ == "__main__":
    raise SystemExit(main())
