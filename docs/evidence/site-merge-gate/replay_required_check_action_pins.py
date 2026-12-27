"""Generate the exact action-pin patch for the reviewed Site gate fixture."""
import argparse
import difflib
import hashlib
import json
import re
from pathlib import Path

WORKFLOW_HASHES = {
    ".github/workflows/validate.yml":
        "10fcdf133fca868b645af05720aecd7c61211d0a99766f33ae5ee4f73013dc89",
    ".github/workflows/site-handoff-orchestrator.yml":
        "4053b81f8b7f3d15d6d02c70ce198919efec437f8c2aa93d1f07e7ae0260a96e",
    ".github/workflows/ecosystem-heartbeat-orchestration.yml":
        "ad6d51590e52b1b41b339692052aadf99f1495e7a9ef7d94d02e2b563353ba43",
}
ACTION_PINS = {
    "actions/checkout@v4": "11d5960a326750d5838078e36cf38b85af677262",
    "actions/setup-python@v5": "a26af69be951a213d495a4c3e4e4022e16d87065",
    "actions/upload-artifact@v4": "ea165f8d65b6e75b540449e92b4886f43607fa02",
}
REGISTRY = "control/workflow-surface-registry.json"
USE = re.compile(r"(?m)^(?P<prefix>\s*(?:- )?uses: )(?P<action>\S+)$")


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def workflow_replacements(root):
    changes = {}
    counts = dict.fromkeys(ACTION_PINS, 0)

    def pin(match):
        action = match["action"]
        if action not in ACTION_PINS:
            raise ValueError(f"unreviewed action reference: {action}")
        counts[action] += 1
        owner_path, tag = action.split("@")
        return f"{match['prefix']}{owner_path}@{ACTION_PINS[action]}  # {tag}"

    for path, expected in WORKFLOW_HASHES.items():
        original = (root / path).read_bytes().decode("utf-8")
        if sha256(original) != expected:
            raise ValueError(f"reviewed workflow input changed: {path}")
        pinned = USE.sub(pin, original)
        if pinned != original:
            changes[path] = original, pinned

    if tuple(counts.values()) != (2, 2, 3):
        raise ValueError(f"unexpected action inventory: {counts}")
    return changes


def registry_replacement(root, changes):
    original = (root / REGISTRY).read_bytes().decode("utf-8")
    registry = json.loads(original)
    rows = registry["surfaces"]
    pinned = original
    for path, (before, after) in changes.items():
        old_sha, new_sha = sha256(before), sha256(after)
        matching = [row for row in rows if row["path"] == path]
        old_field = f'"verbatim_sha256": "{old_sha}"'
        if (len(matching) != 1 or matching[0]["verbatim_sha256"] != old_sha
                or pinned.count(old_field) != 1):
            raise ValueError(f"reviewed workflow registry row changed: {path}")
        pinned = pinned.replace(old_field, f'"verbatim_sha256": "{new_sha}"')
    return original, pinned


def patch_for(root):
    changes = workflow_replacements(root)
    changes[REGISTRY] = registry_replacement(root, changes)
    return "".join(
        line
        for path, (before, after) in changes.items()
        for line in difflib.unified_diff(before.splitlines(keepends=True),
                                         after.splitlines(keepends=True),
                                         fromfile=f"a/{path}", tofile=f"b/{path}")
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("joint_review_tree", type=Path)
    args = parser.parse_args()
    try:
        patch = patch_for(args.joint_review_tree)
    except (OSError, KeyError, ValueError) as error:
        parser.exit(1, f"Review input refused: {error}\n")
    print(patch, end="")


if __name__ == "__main__":
    main()
