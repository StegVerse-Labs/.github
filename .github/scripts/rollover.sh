#!/usr/bin/env bash
# Pairing-surface rollover automation (principal's spec, 2026-12-03):
# an issue of the Build Lane surface class (label: lane-surface) that reaches
# 2499 comments is rolled over by this automation, never by a lane's hand:
#   1. open the successor issue (same class label), its opening body naming the
#      predecessor and the predecessor's final comment count, and @mentioning
#      @StegVerse so the principal is a participant from comment #1 and comment
#      notifications flow for the new surface from its start;
#   2. post the final comment on the predecessor naming the successor's address
#      and directing every lane to update its comment location to it;
#   3. close the predecessor.
# Idempotent: a predecessor already carrying the automation's rollover marker
# is never rolled twice. Runs on issue_comment events and on manual dispatch.
set -euo pipefail

REPO="${GITHUB_REPOSITORY:?}"
ISSUE="${ISSUE_NUMBER:?}"
THRESHOLD="${ROLLOVER_THRESHOLD:-2499}"
MARKER="PAIRING-ROLLOVER-AUTOMATION"

# Comment count from the Link header of a per_page=1 listing (last page = count).
count_comments() {
  local n="$1" link last
  link="$(gh api "repos/${REPO}/issues/${n}/comments?per_page=1" -i | grep -i '^link:' || true)"
  if [[ "$link" =~ page=([0-9]+)\>; rel=\"last\" ]]; then
    echo "${BASH_REMATCH[1]}"
  else
    gh api "repos/${REPO}/issues/${n}/comments?per_page=100" --jq 'length'
  fi
}

# Class check: only issues labeled lane-surface are surface-class issues.
labels="$(gh api "repos/${REPO}/issues/${ISSUE}/labels" --jq '[.[].name] | join(",")')"
case ",${labels}," in
  *",lane-surface,"*) : ;;
  *) echo "issue #${ISSUE} is not surface class (labels: ${labels}); no action"; exit 0 ;;
esac

state="$(gh api "repos/${REPO}/issues/${ISSUE}" --jq '.state')"
[ "$state" = "open" ] || { echo "issue #${ISSUE} is ${state}; no action"; exit 0; }

# Idempotency: a rollover marker comment by the automation ends the matter.
already="$(gh api "repos/${REPO}/issues/${ISSUE}/comments?per_page=100" \
  --jq "[.[] | select(.body | contains(\"${MARKER}\"))] | length")"
[ "$already" = "0" ] || { echo "issue #${ISSUE} already rolled; no action"; exit 0; }

count="$(count_comments "$ISSUE")"
echo "issue #${ISSUE}: ${count} comments (threshold ${THRESHOLD})"
[ "$count" -ge "$THRESHOLD" ] || { echo "below threshold; no action"; exit 0; }

title="$(gh api "repos/${REPO}/issues/${ISSUE}" --jq '.title')"
old_url="https://github.com/${REPO}/issues/${ISSUE}"

# 1. Open the successor. Its body is the opening comment: predecessor named,
#    final count named, @StegVerse a participant from the first comment.
new_url="$(gh issue create --repo "$REPO" \
  --title "${title} (successor)" \
  --label "lane-surface" \
  --body "Successor pairing surface, opened by the rollover automation.

Predecessor: ${old_url} - closed at ${count} comments.
@StegVerse is a participant from this first comment so notifications flow for this surface from its start.

Every lane: this issue is the comment location now. Update your comment location to this issue's address.")"
echo "successor: ${new_url}"

# 2. Final comment on the predecessor, naming the successor's address.
gh issue comment "$ISSUE" --repo "$REPO" --body "${MARKER}: this surface has reached ${count} comments and is closed by automation.

The comment location has moved to: ${new_url}

Every lane: update your comment location to the address of the new issue above."

# 3. Close the predecessor.
gh issue close "$ISSUE" --repo "$REPO"
echo "issue #${ISSUE} rolled over to ${new_url} at ${count} comments"
