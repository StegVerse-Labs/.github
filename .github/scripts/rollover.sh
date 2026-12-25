#!/usr/bin/env bash
# Pairing-surface rollover automation (principal's spec, 2026-12-03):
# an issue of the Build Lane surface class (label: lane-surface) is rolled
# over by this automation, never by a lane's hand.
#
# Two phases, both safe to run again at any point:
#
#   PREPARE (comment count >= ROLLOVER_PREPARE_THRESHOLD, default 2400)
#     Make sure exactly one successor issue exists for the surface, and that
#     its opening comment @mentions @StegVerse so the principal is a
#     participant from comment #1. No traffic moves yet.
#
#   FINAL (comment count >= ROLLOVER_THRESHOLD, default 2499)
#     Post the final comment on the predecessor naming the successor, then
#     close the predecessor. If the predecessor already stands at GitHub's
#     2,500-comment cap, no comment can be posted there; the successor gets a
#     note saying so and the predecessor is still closed.
#
# Hold: nothing is written unless control/pairing-rollover-activation.json
# says "enabled": true. Until then every run is a dry run that prints what it
# would do. ROLLOVER_DRY_RUN=true forces a dry run even when enabled.
#
# Exit codes: 0 done or nothing to do; 3 more than one successor exists (no
# write is made); other non-zero values are tool failures.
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

# All comments on an issue that carry a marker, searched on the last two
# pages (where a final or opening marker can be) and on the first page.
has_marker() {
  local n="$1" marker="$2" total="$3" last page found
  last=$(( (total + 99) / 100 ))
  [ "$last" -ge 1 ] || last=1
  for page in "$last" "$(( last - 1 ))" 1; do
    [ "$page" -ge 1 ] || continue
    found="$(gh api "repos/${REPO}/issues/${n}/comments?per_page=100&page=${page}" \
      | jq --arg m "$marker" '[.[] | select(.body | contains($m))] | length')"
    if [ "$found" != "0" ]; then
      return 0
    fi
  done
  return 1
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

successors="$(gh api "repos/${REPO}/issues?labels=${LABEL}&state=all&per_page=100" \
  | jq --arg m "$SUCCESSOR_MARKER" '[.[] | select(has("pull_request") | not) | select((.body // "") | contains($m))]')"
successor_count="$(jq 'length' <<<"$successors")"

if [ "$successor_count" -gt 1 ]; then
  echo "HOLD_SUCCESSOR_IDENTITY: ${successor_count} issues claim to succeed #${ISSUE}: $(jq -r '[.[].number | "#\(.)"] | join(", ")' <<<"$successors")"
  echo "no write made; one of them must be closed and unlabeled before the rollover can continue"
  exit 3
fi

if [ "$successor_count" -eq 1 ]; then
  successor_number="$(jq -r '.[0].number' <<<"$successors")"
  successor_url="$(jq -r '.[0].html_url' <<<"$successors")"
  successor_comments="$(jq -r '.[0].comments' <<<"$successors")"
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
    successor_comments=0
  else
    created="$(gh api -X POST "repos/${REPO}/issues" \
      -f "title=${SUCCESSOR_TITLE}" -f "body=${successor_body}" -f "labels[]=${LABEL}")"
    successor_number="$(jq -r '.number' <<<"$created")"
    successor_url="$(jq -r '.html_url' <<<"$created")"
    successor_comments=0
    echo "successor opened: ${successor_url}"
  fi
fi

if [ -n "$successor_number" ] && ! has_marker "$successor_number" "$OPENING_MARKER" "$successor_comments"; then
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
fi

if [ "$count" -lt "$FINAL_THRESHOLD" ]; then
  echo "prepared; below the final threshold, so the predecessor stays open"
  exit 0
fi

# ---- FINAL: final comment on the predecessor, then close it ---------------

final_body="${MARKER}: this surface has reached ${count} comments and is closed by automation.

The comment location has moved to: ${successor_url}

Every lane: update your comment location to the address of the new issue above."

post_capped_note() {
  if [ -z "$successor_number" ]; then
    echo "DRY RUN: would note on the successor that the predecessor capped without a final comment"
    return 0
  fi
  if has_marker "$successor_number" "$CAPPED_MARKER" "$(( successor_comments + 2 ))"; then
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

if has_marker "$ISSUE" "${MARKER}: this surface has reached" "$count"; then
  echo "final comment already present on #${ISSUE}"
elif [ "$count" -ge "$CAP" ]; then
  echo "#${ISSUE} is at the ${CAP}-comment cap; no final comment can be posted there"
  post_capped_note
elif [ "$dry_run" = "true" ]; then
  echo "DRY RUN: would post the final comment on #${ISSUE}"
else
  if gh api -X POST "repos/${REPO}/issues/${ISSUE}/comments" -f "body=${final_body}" >/dev/null; then
    echo "final comment posted on #${ISSUE}"
  else
    echo "final comment refused on #${ISSUE}; treating the predecessor as capped"
    post_capped_note
  fi
fi

if [ "$dry_run" = "true" ]; then
  echo "DRY RUN: would close #${ISSUE}"
else
  gh api -X PATCH "repos/${REPO}/issues/${ISSUE}" -f "state=closed" >/dev/null
  echo "#${ISSUE} rolled over to ${successor_url} at ${count} comments"
fi
