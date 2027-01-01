#!/usr/bin/env bash
# Pairing-surface rollover automation (principal's build, 2026-12-03 and
# 2026-12-31): an issue of the Build Lane surface class (label: lane-surface)
# is rolled over by this automation. No step waits on any lane.
#
# When a surface reaches ROLLOVER_THRESHOLD comments (default 2499), one run:
#
#   1. OPEN    makes sure exactly one open successor issue exists, and that it
#              carries an opening comment that @mentions @StegVerse, so the
#              principal is a participant there.
#   2. STATE   posts comment 2,500 on the predecessor: the link to the
#              successor and the path hash, so any lane can follow the path
#              from the predecessor's last comment alone.
#   3. CLOSE   closes the predecessor.
#
# Each step is safe to run again at any point; a run that died part-way is
# finished by the next one. Once the predecessor is full, comments can only
# arrive on the successor, so a run there finishes the predecessor's close.
#
# Path hash: the SHA-256 (hex) of these four lines, UTF-8, joined by newlines
# with one trailing newline (defined on StegVerse-Labs/.github#3683):
#
#   PAIRING-ROLLOVER-PATH
#   predecessor=<owner/repo>#<n>
#   successor=<owner/repo>#<m>
#   title=<the successor's title>
#
# To check a path: follow the link, see that the successor's opening comment
# names this predecessor, and recompute the hash from what is read there. If it
# differs, do not follow the path.
#
# The path counts as stated only when the predecessor's last comment is this
# automation's final comment and its link and hash are right for the successor's
# title as it stands. The marker alone proves nothing about the path. This is
# read afresh before the close. A final comment that is missing, buried, or out
# of date is posted again if there is room.
#
# If there is no room, the path is added to the end of the predecessor's own
# description by the same request that closes it, and the successor gets a note.
# A refused comment counts as the cap only when a fresh read shows the cap; any
# other refusal stops the run with exit 4 and closes nothing.
#
# If the opening comment is not the successor's first comment, the run says so
# and reports its outcome as DEGRADED, not COMPLETE. It does not hold the close:
# that order cannot be repaired afterwards.
#
# Scope: every open issue that carries the label. Taking the label off an issue
# takes it out of the automation, up to the moment of the close.
#
# Writes happen only on a comment event on the default branch, so only merged
# configuration can write. Any other event or ref is a dry run.
#
# Hold: nothing is written unless control/pairing-rollover-activation.json
# says "enabled": true. Until then every run is a dry run that prints what it
# would do. ROLLOVER_DRY_RUN=true forces a dry run even when enabled.
#
# Exit codes: 0 done or nothing to do; 3 the successor is ambiguous or closed
# (no write is made); 4 a post was refused for a reason other than the cap
# (nothing is closed; run again); 70 a read failed and the run stopped where it
# was; other non-zero values are tool failures. A failed run is retried by the
# next comment on the surface, or by re-running the failed job.
set -euo pipefail

REPO="${GITHUB_REPOSITORY:?}"
ISSUE="${ISSUE_NUMBER:?}"
THRESHOLD="${ROLLOVER_THRESHOLD:-2499}"
CAP=2500
LABEL="lane-surface"
MARKER="PAIRING-ROLLOVER-AUTOMATION"
BOT_LOGIN="github-actions[bot]"
ACTIVATION_FILE="${ROLLOVER_ACTIVATION_FILE:-control/pairing-rollover-activation.json}"
SUCCESSOR_TITLE="${ROLLOVER_SUCCESSOR_TITLE:-}"

case "$ISSUE" in
  ''|*[!0-9]*) echo "ISSUE_NUMBER must be a number, got '${ISSUE}'"; exit 2 ;;
esac

# The hold. Writes need the activation file to say enabled: true.
activation='{}'
if [ -f "$ACTIVATION_FILE" ]; then
  activation="$(jq -c '.' "$ACTIVATION_FILE")"
fi
enabled="$(jq -r 'if .enabled == true then "true" else "false" end' <<<"$activation")"
dry_run="${ROLLOVER_DRY_RUN:-false}"
if [ "$enabled" != "true" ]; then
  dry_run="true"
  echo "hold: ${ACTIVATION_FILE} does not enable the automation; dry run only"
fi

# Only a comment event on the default branch may write. GitHub takes an
# issue_comment workflow from the default branch, so that pairing means the
# script and the activation file being read are the merged ones. A manual
# dispatch can name any branch, and a branch can carry "enabled": true that no
# one has reviewed; so every other event, and every other ref, is a dry run.
default_ref="refs/heads/${ROLLOVER_DEFAULT_BRANCH:-main}"
if [ "${GITHUB_EVENT_NAME:-}" != "issue_comment" ] || [ "${GITHUB_REF:-}" != "$default_ref" ]; then
  if [ "$dry_run" != "true" ]; then
    echo "dry run only: writes need a comment event on ${default_ref}; this is event '${GITHUB_EVENT_NAME:-none}' on '${GITHUB_REF:-none}'"
  fi
  dry_run="true"
fi

issue_url() { echo "https://github.com/${REPO}/issues/$1"; }

# A read that fails must stop the run. Inside an `if`, bash would otherwise
# carry on as though the answer were "no", and the wrong branch would be taken.
#
# A failed read before any write leaves nothing changed. A failed read while
# checking on a write that was just attempted is different: the write may or
# may not have landed. PENDING_WRITE names such a write while it is unconfirmed,
# and the stop then says so, so the two cases can be told apart in the log.
PENDING_WRITE=""
die() {
  if [ -n "$PENDING_WRITE" ]; then
    echo "WRITE_OUTCOME_UNKNOWN: ${PENDING_WRITE}; it was attempted and could not be confirmed either way"
    echo "nothing further was written; the next run reads what is there before it writes"
  fi
  echo "TOOL_FAILURE: $*"
  exit 70
}

# Post a comment that ends in a receipt line. An answer that reports a failure
# does not show the comment is absent, so the comments are read back before
# anything is said. Present: carry on. Absent: say so and stop for a retry,
# which looks for the receipt again before it posts.
post_receipt() {
  local n="$1" kind="$2" pred="$3" succ="$4" body="$5" what="$6"
  if gh api -X POST "repos/${REPO}/issues/${n}/comments" -f "body=${body}" >/dev/null; then
    echo "${what} posted on #${n}"
    return 0
  fi
  PENDING_WRITE="${what} on #${n}"
  if has_receipt "$n" "$kind" "$pred" "$succ"; then
    PENDING_WRITE=""
    echo "${what} is present on #${n} although the post reported a failure"
    return 0
  fi
  PENDING_WRITE=""
  echo "RETRYABLE: ${what} on #${n} was refused and is not there on read-back"
  echo "nothing was closed; run again"
  exit 4
}

# The line a successor's body carries, on a line of its own. Matching the
# whole line keeps #3507 from being taken for #35070.
successor_line() { echo "ROLLOVER-SUCCESSOR-OF: ${REPO}#$1"; }

# Every comment on an issue, all pages, as one JSON array. Pages are gathered
# in a file: a long history is too large to hand to jq as an argument.
# One answer from the provider must be exactly one JSON value of the kind asked
# for. Nothing at all, two values run together, or a value of another kind is a
# failed read, not an empty one. Prints the value on one line.
one_json() {
  jq -c -s --arg kind "$1" '
    if length == 1 and (.[0] | type) == $kind then .[0]
    else error("the provider answer is not exactly one JSON \($kind)") end' <<<"$2"
}
read_list()   { local raw; raw="$(gh api "$1")" || return 1; one_json array "$raw"; }
read_object() { local raw; raw="$(gh api "$1")" || return 1; one_json object "$raw"; }

# The comment count of an issue that has been read. Anything but a whole number
# is a failed read: a count that cannot be compared is not "below the
# threshold". Callers stop on a failure; it is not decided in here, because a
# stop inside $(...) would only end the subshell.
comment_count() {
  local n
  n="$(jq -r '.comments | if type == "number" and . >= 0 and . == floor then . else error("no comment count") end' <<<"$1")" || return 1
  [[ "$n" =~ ^[0-9]+$ ]] || return 1
  printf '%s\n' "$n"
}

all_comments() {
  local n="$1" page=1 body size pages
  pages="$(mktemp)"
  while :; do
    body="$(read_list "repos/${REPO}/issues/${n}/comments?per_page=100&page=${page}")" || { rm -f "$pages"; return 1; }
    size="$(jq 'length' <<<"$body")" || { rm -f "$pages"; return 1; }
    [[ "$size" =~ ^[0-9]+$ ]] || { rm -f "$pages"; return 1; }
    [ "$size" -gt 0 ] || break
    printf '%s\n' "$body" >> "$pages"
    [ "$size" -eq 100 ] || break
    page=$(( page + 1 ))
  done
  # Keep jq's verdict: the cleanup after it must not turn a failure into success.
  local out status=0
  out="$(jq -c -s 'if all(.[]; type == "array") then add // [] else error("a page of comments is not a list") end' "$pages")" || status=$?
  rm -f "$pages"
  [ "$status" -eq 0 ] || return 1
  printf '%s\n' "$out"
}

# The automation's own comments are receipts. A receipt is a comment that
#   - was posted by the automation's own login, github-actions[bot], and
#   - ends with exactly this line, naming the kind and both issues:
#       PAIRING-ROLLOVER-AUTOMATION <KIND> predecessor=<repo>#<n> successor=<repo>#<m>
# A comment that only quotes or mentions those words, or that any other login
# posted, is not a receipt, whatever it says.
receipt_line() {
  echo "${MARKER} $1 predecessor=${REPO}#$2 successor=${REPO}#$3"
}

# The path hash of a predecessor, a successor and the successor's title.
path_hash() {
  printf 'PAIRING-ROLLOVER-PATH\npredecessor=%s#%s\nsuccessor=%s#%s\ntitle=%s\n' \
    "$REPO" "$1" "$REPO" "$2" "$3" | sha256sum | cut -d ' ' -f 1
}

# Leave the successor's link and path hash in PATH_URL and PATH_HASH, from a
# fresh read: the title that counts is the one GitHub holds.
read_path() {
  local pred="$1" succ="$2" fresh held
  fresh="$(read_object "repos/${REPO}/issues/${succ}")" || die "could not read #${succ} to state the path"
  held="$(jq -r '.title | if type == "string" and . != "" then . else error("no title") end' <<<"$fresh")" \
    || die "the title of #${succ} could not be read"
  PATH_URL="$(issue_url "$succ")"
  PATH_HASH="$(path_hash "$pred" "$succ" "$held")"
  [[ "$PATH_HASH" =~ ^[0-9a-f]{64}$ ]] || die "the path hash for #${succ} could not be computed"
}

# Leave in RECEIPT_TIME the time of the first receipt of a kind on an issue
# (empty if none). With no successor known yet (a dry run before one exists),
# any successor number is accepted.
receipt_time() {
  local n="$1" kind="$2" pred="$3" succ="$4" comments
  comments="$(all_comments "$n")" || die "could not read the comments of #${n}"
  RECEIPT_TIME="$(jq -r --arg marker "$MARKER" --arg kind "$kind" \
      --arg p "predecessor=${REPO}#${pred}" --arg sprefix "successor=${REPO}#" --arg succ "$succ" \
      --arg bot "$BOT_LOGIN" '
    [ .[] | select(.user.login == $bot)
          | (.body | gsub("\r"; "") | sub("\\s+$"; "") | split("\n") | last | split(" ")) as $t
          | select(($t | length) == 4 and $t[0] == $marker and $t[1] == $kind and $t[2] == $p)
          | select($t[3] | startswith($sprefix))
          | ($t[3] | ltrimstr($sprefix)) as $n
          | select(if $succ == "" then ($n | test("^[0-9]+$")) else $n == $succ end)
    ][0].created_at // ""' <<<"$comments")" || die "could not search the comments of #${n}"
}

has_receipt() {
  receipt_time "$1" "$2" "$3" "$4"
  [ -n "$RECEIPT_TIME" ]
}

# Does the predecessor's last comment state the path as it stands now? It must be
# the automation's own, end with the FINAL receipt, and carry exactly one link
# line and one hash line, both equal to PATH_URL and PATH_HASH. Those two are
# read afresh here and left set for the caller.
path_stated() {
  local pred="$1" succ="$2" comments ok
  read_path "$pred" "$succ"
  comments="$(all_comments "$pred")" || die "could not read the comments of #${pred}"
  ok="$(jq -r --arg bot "$BOT_LOGIN" --arg line "$(receipt_line FINAL "$pred" "$succ")" \
      --arg url "Successor: ${PATH_URL}" --arg hash "Path hash: ${PATH_HASH}" '
    (.[-1] // null) as $c
    | if $c == null or $c.user.login != $bot then "no"
      else ($c.body | gsub("\r"; "") | sub("\\s+$"; "") | split("\n")) as $lines
        | if $lines[-1] == $line
             and [$lines[] | select(startswith("Successor: "))] == [$url]
             and [$lines[] | select(startswith("Path hash: "))] == [$hash]
          then "yes" else "no" end
      end' <<<"$comments")" || die "could not read the last comment of #${pred}"
  [ "$ok" = "yes" ]
}

# Is the first comment on the successor the opening receipt, with its mention?
first_comment_is_opening() {
  local pred="$1" succ="$2" page ok
  page="$(read_list "repos/${REPO}/issues/${succ}/comments?per_page=100&page=1")" || die "could not read the first comments of #${succ}"
  ok="$(jq -r --arg line "$(receipt_line OPENING "$pred" "$succ")" --arg bot "$BOT_LOGIN" '
    (.[0] // null) as $c
    | if $c == null then "no"
      elif $c.user.login != $bot then "no"
      elif ($c.body | startswith("@StegVerse ") | not) then "no"
      elif ($c.body | gsub("\r"; "") | sub("\\s+$"; "") | split("\n") | last) != $line then "no"
      else "yes" end' <<<"$page")" || die "could not read the first comment of #${succ}"
  [ "$ok" = "yes" ]
}

# Every labelled issue, all pages, that the automation opened and whose body
# carries the successor line for a predecessor. An issue any other login opened
# is not a successor, whatever its body says. Pull requests are not surfaces. GitHub's by-label listing can
# trail a new issue by some seconds, and a second run in that gap would open a
# second successor; so the newest 100 issues are read as well, by creation
# time, and the two readings are merged.
successors_of() {
  local pred="$1" line page=1 listing size pages
  line="$(successor_line "$pred")"
  pages="$(mktemp)"
  while :; do
    listing="$(read_list "repos/${REPO}/issues?labels=${LABEL}&state=all&per_page=100&page=${page}")" || { rm -f "$pages"; return 1; }
    size="$(jq 'length' <<<"$listing")" || { rm -f "$pages"; return 1; }
    [[ "$size" =~ ^[0-9]+$ ]] || { rm -f "$pages"; return 1; }
    [ "$size" -gt 0 ] || break
    printf '%s\n' "$listing" >> "$pages"
    [ "$size" -eq 100 ] || break
    page=$(( page + 1 ))
  done
  listing="$(read_list "repos/${REPO}/issues?state=all&sort=created&direction=desc&per_page=100")" || { rm -f "$pages"; return 1; }
  printf '%s\n' "$listing" >> "$pages"
  local out status=0
  out="$(jq -c -s --arg m "$line" --arg l "$LABEL" --arg bot "$BOT_LOGIN" \
    'if all(.[]; type == "array") then . else error("a page of issues is not a list") end
     | (add // []) | [.[] | select(has("pull_request") | not)
                       | select(.user.login == $bot)
                       | select([.labels[].name] | index($l) != null)
                       | select((.body // "") | split("\n") | map(sub("\\s+$"; "")) | index($m) != null)]
                 | unique_by(.number)' "$pages")" || status=$?
  rm -f "$pages"
  [ "$status" -eq 0 ] || return 1
  printf '%s\n' "$out"
}

# Stop with exit 3 unless a predecessor has no successor or exactly one open one.
require_unambiguous() {
  local pred="$1" found="$2" n
  n="$(jq 'length' <<<"$found")"
  if [ "$n" -gt 1 ]; then
    echo "HOLD_SUCCESSOR_IDENTITY: ${n} issues claim to succeed #${pred}: $(jq -r '[.[].number | "#\(.)"] | join(", ")' <<<"$found")"
    echo "no write made; one of them must be closed and unlabelled before the rollover can continue"
    exit 3
  fi
  if [ "$n" -eq 1 ] && [ "$(jq -r '.[0].state' <<<"$found")" != "open" ]; then
    echo "HOLD_SUCCESSOR_IDENTITY: the only issue claiming to succeed #${pred} is #$(jq -r '.[0].number' <<<"$found") and it is closed"
    echo "no write made; reopen it, or remove its ${LABEL} label so a new successor can be opened"
    exit 3
  fi
}

# Is an issue, read afresh, still one the automation may close? It must be an
# issue (not a pull request), open, and still carrying the label. Removing the
# label revokes it, on either path to a close. Leaves the fresh read in
# PRED_JSON. Prints why not.
eligible_predecessor() {
  local pred="$1" fresh
  fresh="$(read_object "repos/${REPO}/issues/${pred}")" || die "could not read #${pred} before closing it"
  PRED_JSON="$fresh"
  if [ "$(jq -r 'has("pull_request")' <<<"$fresh")" = "true" ]; then
    echo "not eligible: #${pred} is a pull request"
    return 1
  fi
  if [ "$(jq -r '.state' <<<"$fresh")" != "open" ]; then
    echo "not eligible: #${pred} is $(jq -r '.state' <<<"$fresh")"
    return 1
  fi
  if [ "$(jq -r --arg l "$LABEL" '[.labels[].name] | index($l) != null' <<<"$fresh")" != "true" ]; then
    echo "not eligible: #${pred} no longer carries the ${LABEL} label"
    return 1
  fi
  return 0
}

# Make sure a successor carries its opening comment.
post_opening() {
  local pred="$1" succ="$2" opening
  if [ -z "$succ" ]; then
    echo "DRY RUN: would post the opening comment on the successor"
    return 0
  fi
  if has_receipt "$succ" OPENING "$pred" "$succ"; then
    return 0
  fi
  opening="@StegVerse this is the successor to $(issue_url "$pred"). You are a participant from this first comment, so comment notifications reach you for this surface from its start.

Every lane: continue here. The predecessor states the link to this issue and its path hash, in its last comment or, if it was already full, at the end of its description.

$(receipt_line OPENING "$pred" "$succ")"
  if [ "$dry_run" = "true" ]; then
    echo "DRY RUN: would post the opening comment on #${succ}"
  else
    post_receipt "$succ" OPENING "$pred" "$succ" "$opening" "opening comment"
  fi
}

# Note on the successor that the predecessor is full and its last comment does not
# state the path. The note points at the description and carries no hash of its
# own: a second copy could fall out of date.
post_capped_note() {
  local pred="$1" succ="$2" note
  if [ -z "$succ" ]; then
    echo "DRY RUN: would note on the successor that the predecessor is full without a usable final comment"
    return 0
  fi
  if has_receipt "$succ" CAPPED "$pred" "$succ"; then
    return 0
  fi
  note="The predecessor $(issue_url "$pred") reached GitHub's ${CAP}-comment cap and its last comment does not state the current path. This issue is its successor. The link and path hash are at the end of the predecessor's description instead.

$(receipt_line CAPPED "$pred" "$succ")"
  if [ "$dry_run" = "true" ]; then
    echo "DRY RUN: would note on #${succ} that the predecessor is full without a usable final comment"
  else
    post_receipt "$succ" CAPPED "$pred" "$succ" "$note" "capped note"
  fi
}

# Post the final comment: the link and the path hash.
post_final() {
  local pred="$1" succ="$2" count="$3" final_body reread recount
  if [ -z "$succ" ]; then
    echo "DRY RUN: would post the final comment on #${pred}, stating the successor's link and path hash"
    return 0
  fi
  read_path "$pred" "$succ"
  if [ "$dry_run" = "true" ]; then
    echo "DRY RUN: would post the final comment on #${pred}, stating ${PATH_URL} and path hash ${PATH_HASH}"
    return 0
  fi
  final_body="${MARKER}: this surface has reached ${count} comments, and this is its last. Continue on the successor.

Successor: ${PATH_URL}
Path hash: ${PATH_HASH}

The hash is the SHA-256 of these four lines, each ending in a newline: \`PAIRING-ROLLOVER-PATH\`, \`predecessor=${REPO}#${pred}\`, \`successor=${REPO}#${succ}\`, and \`title=\` followed by the successor's title. If it does not match what you read there, do not follow the path.

$(receipt_line FINAL "$pred" "$succ")"
  if gh api -X POST "repos/${REPO}/issues/${pred}/comments" -f "body=${final_body}" >/dev/null; then
    echo "final comment posted on #${pred}"
    return 0
  fi
  # The post failed. That is the cap only if a fresh read says so; and the
  # comment may have landed even though the answer was lost. Until the reads
  # below settle which, the final comment is a write of unknown outcome.
  PENDING_WRITE="final comment on #${pred}"
  reread="$(read_object "repos/${REPO}/issues/${pred}")" || die "could not re-read #${pred} after the refused post"
  recount="$(comment_count "$reread")" || die "the comment count of #${pred} could not be re-read"
  if path_stated "$pred" "$succ"; then
    PENDING_WRITE=""
    echo "final comment is present on #${pred} although the post reported a failure"
  elif [ "$recount" -ge "$CAP" ]; then
    # Known: it did not land. The capped note is its own write, tracked on its own.
    PENDING_WRITE=""
    echo "final comment refused and #${pred} now stands at ${recount} comments: the cap"
    post_capped_note "$pred" "$succ"
  else
    PENDING_WRITE=""
    echo "RETRYABLE: the final comment on #${pred} was refused and the issue is not at the cap (${recount} comments)"
    echo "nothing was closed; run again"
    exit 4
  fi
}

# Make sure the path is stated: in the last comment if it is there or can be
# posted, otherwise by a note here and the description at the close.
state_path() {
  local pred="$1" succ="$2" count="$3"
  if [ -n "$succ" ] && path_stated "$pred" "$succ"; then
    echo "the last comment on #${pred} states the path"
  elif [ "$count" -ge "$CAP" ]; then
    echo "#${pred} is at the ${CAP}-comment cap and its last comment does not state the path; no comment can be posted there"
    post_capped_note "$pred" "$succ"
  else
    post_final "$pred" "$succ" "$count"
  fi
}

# Close a predecessor, but only on a fresh proof: one open successor, which is
# the issue expected; its opening comment; and the path stated as it stands now,
# either in the last comment or, when the predecessor is full, in its own
# description by the same request that closes it.
close_predecessor() {
  local pred="$1" succ="$2" found stated="false" outcome="COMPLETE" fresh_count body
  if [ -z "$succ" ]; then
    echo "DRY RUN: would close #${pred}"
    return 0
  fi
  found="$(successors_of "$pred")" || die "could not list the successors of #${pred}"
  require_unambiguous "$pred" "$found"
  if [ "$(jq -r '.[0].number // ""' <<<"$found")" != "$succ" ]; then
    echo "#${succ} is not the one open successor of #${pred}, so #${pred} stays open"
    return 0
  fi
  if ! has_receipt "$succ" OPENING "$pred" "$succ"; then
    echo "#${succ} has no opening comment yet, so #${pred} stays open"
    return 0
  fi
  if ! first_comment_is_opening "$pred" "$succ"; then
    outcome="DEGRADED"
    echo "NOTIFICATION_PREDICATE_FAILED: the opening comment on #${succ} is not its first comment; the principal was not a participant from comment 1"
  fi
  if path_stated "$pred" "$succ"; then
    stated="true"
  fi
  # Last, and immediately before the write: the predecessor itself, afresh.
  if ! eligible_predecessor "$pred"; then
    echo "#${pred} is left as it is"
    return 0
  fi
  if [ "$dry_run" = "true" ]; then
    echo "DRY RUN: would close #${pred}"
    return 0
  fi
  if [ "$stated" = "true" ]; then
    gh api -X PATCH "repos/${REPO}/issues/${pred}" -f "state=closed" >/dev/null
    echo "#${pred} closed; its successor is #${succ}"
  else
    fresh_count="$(comment_count "$PRED_JSON")" || die "the comment count of #${pred} could not be read before closing it"
    if [ "$fresh_count" -lt "$CAP" ]; then
      echo "RETRYABLE: the last comment on #${pred} does not state the current path, and there is room for one that does"
      echo "nothing was closed; run again"
      exit 4
    fi
    body="$(jq -r '.body // ""' <<<"$PRED_JSON")" || die "could not read the description of #${pred}"
    body="${body}

---

This surface is full and closed. Its successor: ${PATH_URL}

Path hash: ${PATH_HASH}

$(receipt_line PATH "$pred" "$succ")"
    gh api -X PATCH "repos/${REPO}/issues/${pred}" -f "state=closed" -f "body=${body}" >/dev/null
    echo "#${pred} closed, with the path in its description; its successor is #${succ}"
  fi
  if [ "$outcome" = "DEGRADED" ]; then
    echo "OUTCOME: DEGRADED: the path is stated and #${pred} is closed, but first-comment participation on #${succ} was missed"
  else
    echo "OUTCOME: COMPLETE"
  fi
}

issue_json="$(read_object "repos/${REPO}/issues/${ISSUE}")" || die "could not read #${ISSUE}"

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
own_line="$(jq -r '.body // ""' <<<"$issue_json" | grep -E "^ROLLOVER-SUCCESSOR-OF: " | head -n 1 || true)"
if [[ "$own_line" =~ ^ROLLOVER-SUCCESSOR-OF:\ (.+)#([0-9]+)[[:space:]]*$ ]] && [ "${BASH_REMATCH[1]}" = "$REPO" ]; then
  pred="${BASH_REMATCH[2]}"
  pred_json="$(read_object "repos/${REPO}/issues/${pred}")" || die "could not read #${pred}"
  pred_count="$(comment_count "$pred_json")" || die "the comment count of #${pred} could not be read"
  if [ "$(jq -r '.state' <<<"$pred_json")" != "open" ]; then
    :
  elif ! eligible_predecessor "$pred"; then
    echo "nothing is done for #${pred}"
  elif [ "$pred_count" -ge "$CAP" ] || has_receipt "$pred" FINAL "$pred" "$ISSUE"; then
    # Only the one open successor may speak for the predecessor.
    claimants="$(successors_of "$pred")" || die "could not list the successors of #${pred}"
    require_unambiguous "$pred" "$claimants"
    if [ "$(jq -r '.[0].number // ""' <<<"$claimants")" = "$ISSUE" ]; then
      post_opening "$pred" "$ISSUE"
      state_path "$pred" "$ISSUE" "$pred_count"
      close_predecessor "$pred" "$ISSUE"
    else
      echo "#${ISSUE} is not the one open successor of #${pred}; nothing is done for it"
    fi
  fi
fi

state="$(jq -r '.state' <<<"$issue_json")"
if [ "$state" != "open" ]; then
  echo "#${ISSUE} is ${state}; no action"
  exit 0
fi

count="$(comment_count "$issue_json")" || die "the comment count of #${ISSUE} could not be read"
echo "#${ISSUE}: ${count} comments (rolls over at ${THRESHOLD})"
if [ "$count" -lt "$THRESHOLD" ]; then
  echo "below the threshold; no action"
  exit 0
fi

# ---- OPEN: exactly one open successor, with its opening comment -----------

predecessor_url="$(issue_url "$ISSUE")"
successors="$(successors_of "$ISSUE")" || die "could not list the successors of #${ISSUE}"
require_unambiguous "$ISSUE" "$successors"

if [ "$(jq 'length' <<<"$successors")" -eq 1 ]; then
  successor_number="$(jq -r '.[0].number' <<<"$successors")"
  successor_url="$(jq -r '.[0].html_url' <<<"$successors")"
  echo "successor already exists: ${successor_url}"
else
  # A title given for this run wins; then one derived from the predecessor's own
  # title, with every continuation number in it moved on by one.
  if [ -z "$SUCCESSOR_TITLE" ]; then
    SUCCESSOR_TITLE="$(jq -r --arg n "$ISSUE" '
      .title | sub(" · successor to #[0-9]+.*$"; "")
      | gsub("CONTINUATION (?<n>[0-9]+)";
             "CONTINUATION " + ((.n | sub("^0+(?=[0-9])"; "") | tonumber + 1 | tostring) | if length < 2 then "0" + . else . end))
      | . + " · successor to #\($n) (rollover at the 2,500-comment cap)"' <<<"$issue_json")" || die "could not derive a title for the successor to #${ISSUE}"
  fi
  successor_body="Successor surface, opened by the rollover automation.

Predecessor: ${predecessor_url}

Follow the path here from the predecessor's last comment, which states this link and its hash. The lane registry is amended as ordinary record work; no lane needs to wait for it.

$(successor_line "$ISSUE")"
  if [ "$dry_run" = "true" ]; then
    echo "DRY RUN: would open successor titled: ${SUCCESSOR_TITLE}"
    successor_number=""
    successor_url="(not opened: dry run)"
  else
    # The answer to the post names the new issue. A post that reports a
    # failure, or whose answer cannot be read, may still have opened it; so the
    # successors are read back, and what is there decides.
    successor_number=""
    if created="$(gh api -X POST "repos/${REPO}/issues" \
          -f "title=${SUCCESSOR_TITLE}" -f "body=${successor_body}" -f "labels[]=${LABEL}")" \
       && created="$(one_json object "$created")" \
       && successor_number="$(jq -r '.number | if type == "number" and . > 0 and . == floor then . else error("no number") end' <<<"$created")" \
       && [[ "$successor_number" =~ ^[0-9]+$ ]]; then
      successor_url="$(jq -r '.html_url // ""' <<<"$created")"
      [ -n "$successor_url" ] || successor_url="$(issue_url "$successor_number")"
      echo "successor opened: ${successor_url}"
    else
      successor_number=""
      PENDING_WRITE="opening the successor to #${ISSUE}"
      echo "the post that opens the successor was refused, lost, or answered unreadably; reading back"
      successors="$(successors_of "$ISSUE")" || die "could not list the successors of #${ISSUE} after the post"
      found="$(jq 'length' <<<"$successors")" || die "could not count the successors of #${ISSUE} after the post"
      PENDING_WRITE=""
      if [ "$found" -eq 1 ] && [ "$(jq -r '.[0].state' <<<"$successors")" = "open" ]; then
        successor_number="$(jq -r '.[0].number' <<<"$successors")"
        successor_url="$(jq -r '.[0].html_url' <<<"$successors")"
        echo "successor found on read-back: ${successor_url}"
      elif [ "$found" -eq 0 ]; then
        echo "RETRYABLE: no successor to #${ISSUE} is there on read-back after the post reported a failure"
        echo "nothing else was written; run again (the next run looks for a successor before it opens one)"
        exit 4
      else
        echo "HOLD_SUCCESSOR_IDENTITY: after the post, the issues claiming to succeed #${ISSUE} are: $(jq -r '[.[] | "#\(.number) (\(.state))"] | join(", ")' <<<"$successors")"
        echo "nothing else was written; exactly one open successor must remain before the rollover can continue"
        exit 3
      fi
    fi
  fi
fi

post_opening "$ISSUE" "$successor_number"

# ---- STATE the path in comment 2,500, then CLOSE ---------------------------

state_path "$ISSUE" "$successor_number" "$count"
close_predecessor "$ISSUE" "$successor_number"
