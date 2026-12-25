#!/usr/bin/env bash
# Pairing-surface rollover automation (principal's spec, 2026-12-03):
# an issue of the Build Lane surface class (label: lane-surface) is rolled
# over by this automation, never by a lane's hand.
#
# Three steps, each safe to run again at any point:
#
#   PREPARE (comment count >= ROLLOVER_PREPARE_THRESHOLD, default 2400)
#     Make sure exactly one open successor issue exists for the surface, and
#     that it carries an opening comment that @mentions @StegVerse so the
#     principal is a participant there. No traffic moves yet.
#
#   FINAL NOTICE (comment count >= ROLLOVER_THRESHOLD, default 2499)
#     Post the final comment on the predecessor naming the successor. Posted
#     at 2,499 it is comment 2,500, so the last slot is kept for it. If the
#     predecessor already stands at GitHub's 2,500-comment cap, no comment can
#     be posted there and the successor gets a note saying so. A refused
#     comment counts as the cap only when a fresh read shows the cap; any
#     other refusal stops the run with exit 4 and closes nothing.
#
#   CLOSE (after the registrar's acknowledgement)
#     The predecessor is closed only once the successor carries a comment
#     with ROLLOVER-REGISTRY-ACK: the registrar's statement that every
#     registry pointer naming the predecessor, for every role it held, now
#     names the successor and has been read back. Until then the predecessor
#     stays open. A run on the successor finishes its predecessor's close.
#
# Hold: nothing is written unless control/pairing-rollover-activation.json
# says "enabled": true. Until then every run is a dry run that prints what it
# would do. ROLLOVER_DRY_RUN=true forces a dry run even when enabled.
#
# Exit codes: 0 done, waiting, or nothing to do; 3 the successor is ambiguous
# or closed (no write is made); 4 the final comment was refused for a reason
# other than the cap (nothing is closed; run again); other non-zero values are
# tool failures.
set -euo pipefail

REPO="${GITHUB_REPOSITORY:?}"
ISSUE="${ISSUE_NUMBER:?}"
PREPARE_THRESHOLD="${ROLLOVER_PREPARE_THRESHOLD:-2400}"
FINAL_THRESHOLD="${ROLLOVER_THRESHOLD:-2499}"
CAP=2500
LABEL="lane-surface"
MARKER="PAIRING-ROLLOVER-AUTOMATION"
SUCCESSOR_MARKER="ROLLOVER-SUCCESSOR-OF: ${REPO}#${ISSUE}"
OPENING_MARKER="ROLLOVER-OPENING"
CAPPED_MARKER="ROLLOVER-PREDECESSOR-CAPPED"
ACK_MARKER="ROLLOVER-REGISTRY-ACK"
FINAL_MARKER="${MARKER}: this surface has reached"
ACTIVATION_FILE="${ROLLOVER_ACTIVATION_FILE:-control/pairing-rollover-activation.json}"
SUCCESSOR_TITLE="${ROLLOVER_SUCCESSOR_TITLE:-}"

case "$ISSUE" in
  ''|*[!0-9]*) echo "ISSUE_NUMBER must be a number, got '${ISSUE}'"; exit 2 ;;
esac

# The hold. Writes need the activation file to say enabled: true.
enabled="false"
if [ -f "$ACTIVATION_FILE" ]; then
  enabled="$(jq -r 'if .enabled == true then "true" else "false" end' "$ACTIVATION_FILE")"
fi
dry_run="${ROLLOVER_DRY_RUN:-false}"
if [ "$enabled" != "true" ]; then
  dry_run="true"
  echo "hold: ${ACTIVATION_FILE} does not enable the automation; dry run only"
fi

predecessor_url="https://github.com/${REPO}/issues/${ISSUE}"

# Does any comment on an issue carry a marker? Every page is read: a marker
# can sit anywhere in a long history.
has_marker() {
  local n="$1" marker="$2" page=1 body found size
  while :; do
    body="$(gh api "repos/${REPO}/issues/${n}/comments?per_page=100&page=${page}")"
    size="$(jq 'length' <<<"$body")"
    [ "$size" -gt 0 ] || return 1
    found="$(jq --arg m "$marker" '[.[] | select(.body | contains($m))] | length' <<<"$body")"
    if [ "$found" != "0" ]; then
      return 0
    fi
    [ "$size" -eq 100 ] || return 1
    page=$(( page + 1 ))
  done
}

# Is the first comment on an issue the opening comment, with its mention?
first_comment_is_opening() {
  local n="$1" first
  first="$(gh api "repos/${REPO}/issues/${n}/comments?per_page=100&page=1" | jq -r '.[0].body // ""')"
  case "$first" in
    "@StegVerse "*"${OPENING_MARKER}"*) return 0 ;;
  esac
  return 1
}

# Close a predecessor, but only after the registrar's acknowledgement stands
# on its successor.
close_if_acknowledged() {
  local pred="$1" succ="$2"
  if [ -z "$succ" ]; then
    echo "DRY RUN: would close #${pred} once the successor carries ${ACK_MARKER}"
    return 0
  fi
  if ! has_marker "$succ" "$ACK_MARKER"; then
    echo "waiting: #${succ} carries no ${ACK_MARKER} comment, so #${pred} stays open"
    return 0
  fi
  if [ "$dry_run" = "true" ]; then
    echo "DRY RUN: would close #${pred}"
  else
    gh api -X PATCH "repos/${REPO}/issues/${pred}" -f "state=closed" >/dev/null
    echo "#${pred} closed; its successor is #${succ}"
  fi
}

issue_json="$(gh api "repos/${REPO}/issues/${ISSUE}")"

if [ "$(jq -r 'has("pull_request")' <<<"$issue_json")" = "true" ]; then
  echo "#${ISSUE} is a pull request; no action"
  exit 0
fi
if [ "$(jq -r --arg l "$LABEL" '[.labels[].name] | index($l) != null' <<<"$issue_json")" != "true" ]; then
  echo "#${ISSUE} is not surface class (no ${LABEL} label); no action"
  exit 0
fi
# This issue may itself be a successor. If its predecessor has had its final
# notice (or stands at the cap) and is still open, finish that close here: once
# a predecessor is at the cap, comments can only arrive on the successor.
own_body="$(jq -r '.body // ""' <<<"$issue_json")"
if [[ "$own_body" =~ ROLLOVER-SUCCESSOR-OF:\ ${REPO}#([0-9]+) ]]; then
  pred="${BASH_REMATCH[1]}"
  pred_json="$(gh api "repos/${REPO}/issues/${pred}")"
  if [ "$(jq -r '.state' <<<"$pred_json")" = "open" ]; then
    if [ "$(jq -r '.comments' <<<"$pred_json")" -ge "$CAP" ] || has_marker "$pred" "$FINAL_MARKER"; then
      close_if_acknowledged "$pred" "$ISSUE"
    fi
  fi
fi

state="$(jq -r '.state' <<<"$issue_json")"
if [ "$state" != "open" ]; then
  echo "#${ISSUE} is ${state}; no action"
  exit 0
fi

count="$(jq -r '.comments' <<<"$issue_json")"
title="$(jq -r '.title' <<<"$issue_json")"
echo "#${ISSUE}: ${count} comments (prepare at ${PREPARE_THRESHOLD}, final at ${FINAL_THRESHOLD})"
if [ "$count" -lt "$PREPARE_THRESHOLD" ]; then
  echo "below the prepare threshold; no action"
  exit 0
fi

# ---- PREPARE: exactly one successor, with its opening comment -------------

successors="[]"
page=1
while :; do
  listing="$(gh api "repos/${REPO}/issues?labels=${LABEL}&state=all&per_page=100&page=${page}")"
  size="$(jq 'length' <<<"$listing")"
  [ "$size" -gt 0 ] || break
  successors="$(jq --arg m "$SUCCESSOR_MARKER" --argjson have "$successors" \
    '$have + [.[] | select(has("pull_request") | not) | select((.body // "") | contains($m))]' <<<"$listing")"
  [ "$size" -eq 100 ] || break
  page=$(( page + 1 ))
done
successor_count="$(jq 'length' <<<"$successors")"

if [ "$successor_count" -gt 1 ]; then
  echo "HOLD_SUCCESSOR_IDENTITY: ${successor_count} issues claim to succeed #${ISSUE}: $(jq -r '[.[].number | "#\(.)"] | join(", ")' <<<"$successors")"
  echo "no write made; one of them must be closed and unlabeled before the rollover can continue"
  exit 3
fi

if [ "$successor_count" -eq 1 ] && [ "$(jq -r '.[0].state' <<<"$successors")" != "open" ]; then
  echo "HOLD_SUCCESSOR_IDENTITY: the only issue claiming to succeed #${ISSUE} is #$(jq -r '.[0].number' <<<"$successors") and it is closed"
  echo "no write made; reopen it, or remove its ${LABEL} label so a new successor can be opened"
  exit 3
fi

if [ "$successor_count" -eq 1 ]; then
  successor_number="$(jq -r '.[0].number' <<<"$successors")"
  successor_url="$(jq -r '.[0].html_url' <<<"$successors")"
  echo "successor already exists: ${successor_url}"
else
  if [ -z "$SUCCESSOR_TITLE" ]; then
    if [[ "$title" =~ ^(.*CONTINUATION\ )([0-9]+) ]]; then
      next="$(printf '%02d' "$(( 10#${BASH_REMATCH[2]} + 1 ))")"
      SUCCESSOR_TITLE="${BASH_REMATCH[1]}${next} · successor to #${ISSUE} (rollover at the 2,500-comment cap)"
    else
      SUCCESSOR_TITLE="${title} · successor to #${ISSUE} (rollover at the 2,500-comment cap)"
    fi
  fi
  successor_body="Successor surface, opened by the rollover automation.

Predecessor: ${predecessor_url}

This issue is prepared, not yet the comment location. It becomes the comment location when the predecessor posts its final comment and closes.

${SUCCESSOR_MARKER}"
  if [ "$dry_run" = "true" ]; then
    echo "DRY RUN: would open successor titled: ${SUCCESSOR_TITLE}"
    successor_number=""
    successor_url="(not opened: dry run)"
  else
    created="$(gh api -X POST "repos/${REPO}/issues" \
      -f "title=${SUCCESSOR_TITLE}" -f "body=${successor_body}" -f "labels[]=${LABEL}")"
    successor_number="$(jq -r '.number' <<<"$created")"
    successor_url="$(jq -r '.html_url' <<<"$created")"
    echo "successor opened: ${successor_url}"
  fi
fi

if [ -n "$successor_number" ] && ! has_marker "$successor_number" "$OPENING_MARKER"; then
  opening="@StegVerse this is the successor to ${predecessor_url}. You are a participant from this first comment, so comment notifications reach you for this surface from its start.

Every lane: this issue is prepared. Keep posting on the predecessor until its final comment names this issue.

${MARKER} ${OPENING_MARKER}"
  if [ "$dry_run" = "true" ]; then
    echo "DRY RUN: would post the opening comment on #${successor_number}"
  else
    gh api -X POST "repos/${REPO}/issues/${successor_number}/comments" -f "body=${opening}" >/dev/null
    echo "opening comment posted on #${successor_number}"
  fi
elif [ -z "$successor_number" ]; then
  echo "DRY RUN: would post the opening comment on the successor"
elif ! first_comment_is_opening "$successor_number"; then
  echo "note: #${successor_number} carries the opening comment, but it is not that issue's first comment"
fi

if [ "$count" -lt "$FINAL_THRESHOLD" ]; then
  echo "prepared; below the final threshold, so the predecessor stays open"
  exit 0
fi

# ---- FINAL NOTICE on the predecessor, then CLOSE once acknowledged ---------

final_body="${FINAL_MARKER} ${count} comments. No further comment can be posted here.

The comment location has moved to: ${successor_url}

Every lane: update your comment location to the address of the new issue above. This issue is closed once the registrar has acknowledged the move on the new issue."

post_capped_note() {
  if [ -z "$successor_number" ]; then
    echo "DRY RUN: would note on the successor that the predecessor capped without a final comment"
    return 0
  fi
  if has_marker "$successor_number" "$CAPPED_MARKER"; then
    return 0
  fi
  local note="The predecessor ${predecessor_url} reached GitHub's ${CAP}-comment cap before a final comment could be posted there. This issue is the comment location now.

${MARKER} ${CAPPED_MARKER}"
  if [ "$dry_run" = "true" ]; then
    echo "DRY RUN: would note on #${successor_number} that the predecessor capped without a final comment"
  else
    gh api -X POST "repos/${REPO}/issues/${successor_number}/comments" -f "body=${note}" >/dev/null
    echo "capped note posted on #${successor_number}"
  fi
}

if has_marker "$ISSUE" "$FINAL_MARKER"; then
  echo "final comment already present on #${ISSUE}"
elif [ "$count" -ge "$CAP" ]; then
  echo "#${ISSUE} is at the ${CAP}-comment cap; no final comment can be posted there"
  post_capped_note
elif [ "$dry_run" = "true" ]; then
  echo "DRY RUN: would post the final comment on #${ISSUE}"
elif gh api -X POST "repos/${REPO}/issues/${ISSUE}/comments" -f "body=${final_body}" >/dev/null; then
  echo "final comment posted on #${ISSUE}"
else
  # The post failed. That is the cap only if a fresh read says so; and the
  # comment may have landed even though the answer was lost.
  recount="$(gh api "repos/${REPO}/issues/${ISSUE}" | jq -r '.comments')"
  if has_marker "$ISSUE" "$FINAL_MARKER"; then
    echo "final comment is present on #${ISSUE} although the post reported a failure"
  elif [ "$recount" -ge "$CAP" ]; then
    echo "final comment refused and #${ISSUE} now stands at ${recount} comments: the cap"
    post_capped_note
  else
    echo "RETRYABLE: the final comment on #${ISSUE} was refused and the issue is not at the cap (${recount} comments)"
    echo "nothing was closed; run again"
    exit 4
  fi
fi

close_if_acknowledged "$ISSUE" "$successor_number"
