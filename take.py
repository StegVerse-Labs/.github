#!/usr/bin/env python3
"""Take the next ClaudeChat cycle number, or the lease when it is free.

    python3 take.py --seat "app chat"
    python3 take.py --seat "app chat" --voids "<which line, at which commit>"

It fetches the branch, reads the last line of the tip, computes the number from that
file, appends one line, commits and pushes. If another session pushed first, it drops
its own unpushed line and starts again, so no number is ever carried across a fetch.
A free lease (last line is a release) gives a `claim`; a held one gives a `number`.
Pass --floor N if #3507 shows a higher cycle than this file.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BRANCH = "claudechat/kv-lease"


def git(*args, check=True):
    return subprocess.run(["git", "-C", str(HERE), *args], check=check, text=True, capture_output=True)


def next_line(lines, seat, voids=None, floor=0):
    rows = [json.loads(line) for line in lines]
    highest = max([floor] + [int(re.search(r"R(\d+)$", r["cycle"]).group(1)) for r in rows])
    holder, last = None, None
    for r in rows:
        if r["act"] == "claim":
            holder = r["cycle"]
        elif r["act"] == "release":
            holder, last = None, r
    row = {"cycle": f"CC-CHAT-R{highest + 1}", "seat": seat}
    if holder is None:
        row.update(act="claim", base_entries=last["entries"], base_head=last["head"])
    else:
        row.update(act="number", waits_on=holder)
    if voids:
        row["voids"] = voids
    return row


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--seat", required=True)
    p.add_argument("--voids")
    p.add_argument("--floor", type=int, default=0)
    a = p.parse_args()
    if git("status", "--porcelain").stdout.strip():
        sys.exit("take.py: the checkout has uncommitted changes; commit or drop them first")
    path = HERE / "CLAIMS.jsonl"
    for _ in range(5):
        git("fetch", "-q", "origin", BRANCH)
        git("merge", "-q", "--ff-only", "FETCH_HEAD")
        tip = git("rev-parse", "FETCH_HEAD").stdout.strip()
        row = next_line(path.read_text().splitlines(), a.seat, a.voids, a.floor)
        with path.open("a") as f:
            f.write(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n")
        git("commit", "-qm", f"{row['act']} {row['cycle']}", "--", "CLAIMS.jsonl")
        if git("push", "-q", "origin", f"HEAD:{BRANCH}", check=False).returncode == 0:
            print(json.dumps(row, sort_keys=True))
            return
        git("reset", "-q", "--hard", tip)
    sys.exit("take.py: five pushes refused; nothing was taken")


if __name__ == "__main__":
    main()
