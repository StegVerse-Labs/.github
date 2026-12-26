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
#     Post the final comment on the predecessor naming the prepared successor.
#     Posted at 2,499 it is comment 2,500, so the last slot is kept for it. It
#     does not move any route: routes are what the lane registry names. If the
#     predecessor already stands at GitHub's 2,500-comment cap, no comment can
#     be posted there and the successor gets a note saying so. A refused
#     comment counts as the cap only when a fresh read shows the cap; any
#     other refusal stops the run with exit 4 and closes nothing.
#
#   CLOSE (after the registrar's acknowledgement)
#     The predecessor is closed only when the successor carries exactly one
#     valid acknowledgement comment, posted after the final notice. The whole
#     comment must be this one line and nothing else:
#
#       ROLLOVER-REGISTRY-ACK predecessor=<repo>#<n> successor=<repo>#<m> registry_sha256=<64 hex> roles=<ROLE,ROLE>
#
#     No Markdown is read, so a quoted, fenced, indented or pasted copy inside
#     a longer comment never counts. The line must name this exact predecessor
#     and successor, list every role the activation file records for the
#     predecessor, carry the registry digest the activation file records for
#     it (put there by a reviewed change once the registry is amended), and be
#     posted by a login the activation file allows. Anything else leaves the
#     predecessor open. A run on the successor finishes the close.
#     If the successor's opening comment is not its first comment, the
#     principal was not a participant from comment 1; that also leaves the
#     predecessor open, unless a reviewed change records accept_late_opening
#     for the surface. The failure is reported either way.
#
# Scope: only an issue that carries the label AND is listed, with its roles, in
# control/pairing-rollover-activation.json is ever acted on. A labelled issue
# the file does not list gets no successor, no comment and no close.
#
# Writes happen only on a comment event on the default branch, so only merged
# configuration can write. Any other event or ref is a dry run.
#
# Hold: nothing is written unless control/pairing-rollover-activation.json
# says "enabled": true. Until then every run is a dry run that prints what it
# would do. ROLLOVER_DRY_RUN=true forces a dry run even when enabled.
#
# Exit codes: 0 done, waiting, or nothing to do; 3 the successor is ambiguous
# or closed (no write is made); 4 the final comment was refused for a reason
# other than the cap (nothing is closed; run again); 70 a read failed and the
# run stopped where it was; other non-zero values are tool failures.
set -euo pipefail

REPO="${GITHUB_REPOSITORY:?}"
ISSUE="${ISSUE_NUMBER:?}"
PREPARE_THRESHOLD="${ROLLOVER_PREPARE_THRESHOLD:-2400}"
FINAL_THRESHOLD="${ROLLOVER_THRESHOLD:-2499}"
CAP=2500
LABEL="lane-surface"
MARKER="PAIRING-ROLLOVER-AUTOMATION"
ACK_MARKER="ROLLOVER-REGISTRY-ACK"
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

# Is an issue an approved surface? Only an issue the activation file lists,
# with its roles, may be rolled. The label alone is not enough: a stale or
# mislabelled issue must cause no write.
approved_surface() {
  [ "$(jq -r --arg p "$1" '(.surfaces[$p].roles // []) | length' <<<"$activation")" -gt 0 ]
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
#   - was posted by a login the activation file lists as the automation's
#     (github-actions[bot] unless it says otherwise), and
#   - ends with exactly this line, naming the kind and both issues:
#       PAIRING-ROLLOVER-AUTOMATION <KIND> predecessor=<repo>#<n> successor=<repo>#<m>
# A comment that only quotes or mentions those words, or that any other login
# posted, is not a receipt, whatever it says.
receipt_line() {
  echo "${MARKER} $1 predecessor=${REPO}#$2 successor=${REPO}#$3"
}

automation_logins() {
  jq -c '.automation.author_logins // ["github-actions[bot]"]' <<<"$activation"
}

# Leave in RECEIPT_TIME the time of the first receipt of a kind on an issue
# (empty if none). With no successor known yet (a dry run before one exists),
# any successor number is accepted.
receipt_time() {
  local n="$1" kind="$2" pred="$3" succ="$4" comments
  comments="$(all_comments "$n")" || die "could not read the comments of #${n}"
  RECEIPT_TIME="$(jq -r --arg marker "$MARKER" --arg kind "$kind" \
      --arg p "predecessor=${REPO}#${pred}" --arg sprefix "successor=${REPO}#" --arg succ "$succ" \
      --argjson logins "$(automation_logins)" '
    [ .[] | .user.login as $who | select(($logins | index($who)) != null)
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

# Is the first comment on the successor the opening receipt, with its mention?
first_comment_is_opening() {
  local pred="$1" succ="$2" page ok
  page="$(read_list "repos/${REPO}/issues/${succ}/comments?per_page=100&page=1")" || die "could not read the first comments of #${succ}"
  ok="$(jq -r --arg line "$(receipt_line OPENING "$pred" "$succ")" --argjson logins "$(automation_logins)" '
    (.[0] // null) as $c
    | if $c == null then "no"
      elif ($logins | index($c.user.login)) == null then "no"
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
  out="$(jq -c -s --arg m "$line" --arg l "$LABEL" --argjson logins "$(automation_logins)" \
    'if all(.[]; type == "array") then . else error("a page of issues is not a list") end
     | (add // []) | [.[] | select(has("pull_request") | not)
                       | .user.login as $who | select(($logins | index($who)) != null)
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

# Is there exactly one valid acknowledgement of pred -> succ on the successor,
# posted after a given time? Prints why not.
acknowledged() {
  local pred="$1" succ="$2" after="$3" roles logins digest verdict comments
  roles="$(jq -c --arg p "$pred" '.surfaces[$p].roles // []' <<<"$activation")"
  logins="$(jq -c '.acknowledgement.author_logins // []' <<<"$activation")"
  if [ "$(jq 'length' <<<"$roles")" -eq 0 ]; then
    echo "not acknowledged: ${ACTIVATION_FILE} records no roles for #${pred}, so no acknowledgement can cover them"
    return 1
  fi
  digest="$(jq -r --arg p "$pred" '.surfaces[$p].registry_sha256 // ""' <<<"$activation")"
  if ! [[ "$digest" =~ ^[0-9a-f]{64}$ ]]; then
    echo "not acknowledged: ${ACTIVATION_FILE} records no registry digest for #${pred}; the amended registry's SHA-256 is put on file by a reviewed change before a close"
    return 1
  fi
  if [ "$(jq 'length' <<<"$logins")" -eq 0 ]; then
    echo "not acknowledged: ${ACTIVATION_FILE} names no login allowed to acknowledge"
    return 1
  fi
  comments="$(all_comments "$succ")" || die "could not read the comments of #${succ}"
  verdict="$(jq -r \
    --arg marker "$ACK_MARKER" --arg p "${REPO}#${pred}" --arg s "${REPO}#${succ}" \
    --arg after "$after" --arg digest "$digest" --argjson roles "$roles" --argjson logins "$logins" '
    [ .[] | select(.body | contains($marker)) as $c
      # The acknowledgement must be the whole comment: one line and nothing
      # else. No Markdown is read, so no quote, fence or indent can carry one.
      | ($c.body | gsub("\r"; "") | sub("\\s+$"; "")) as $text
      | ($text | capture("^" + $marker + " predecessor=(?<p>[^ \n]+) successor=(?<s>[^ \n]+) registry_sha256=(?<d>[0-9a-f]{64}) roles=(?<r>[^ \n]+)$")? // null) as $m
      | { why: ( if $m == null then "not a whole-comment acknowledgement of the required form"
                 elif $m.p != $p then "names another predecessor"
                 elif $m.s != $s then "names another successor"
                 elif (($roles - ($m.r | split(","))) | length) > 0 then "does not list every role"
                 elif $m.d != $digest then "carries a registry digest other than the one on file"
                 elif (($logins | index($c.user.login)) == null) then "posted by a login that is not allowed"
                 elif (["OWNER", "MEMBER", "COLLABORATOR"] | index($c.author_association)) == null then "posted by a login without write access"
                 elif ($after == "" or $c.created_at <= $after) then "posted before the final notice"
                 else "valid" end ) } ]
    | ([.[] | select(.why == "valid")] | length) as $ok
    | if $ok == 1 then "OK"
      elif $ok > 1 then "REJECT \($ok) valid acknowledgement lines stand; exactly one is required"
      elif length == 0 then "REJECT no acknowledgement line stands"
      else "REJECT " + ([.[] | .why] | unique | join("; ")) end' <<<"$comments")" \
    || die "could not judge the acknowledgement on #${succ}"
  if [ "$verdict" = "OK" ]; then
    return 0
  fi
  echo "not acknowledged: ${verdict#REJECT }"
  return 1
}

# Is an issue, read afresh, still one the automation may close? It must be an
# issue (not a pull request), open, still carrying the label, and still listed
# in the activation file. Removing the label or the listing revokes it, on
# either path to a close. Prints why not.
eligible_predecessor() {
  local pred="$1" fresh
  fresh="$(read_object "repos/${REPO}/issues/${pred}")" || die "could not read #${pred} before closing it"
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
  if ! approved_surface "$pred"; then
    echo "not eligible: ${ACTIVATION_FILE} does not list #${pred} as a surface with roles"
    return 1
  fi
  return 0
}

# Close a predecessor, but only on a fresh proof: one open successor, which is
# the issue expected; its opening comment; and the registrar's acknowledgement.
close_if_acknowledged() {
  local pred="$1" succ="$2" found after
  if [ -z "$succ" ]; then
    echo "DRY RUN: would close #${pred} once its successor carries a valid ${ACK_MARKER} line"
    return 0
  fi
  found="$(successors_of "$pred")" || die "could not list the successors of #${pred}"
  require_unambiguous "$pred" "$found"
  if [ "$(jq -r '.[0].number // ""' <<<"$found")" != "$succ" ]; then
    echo "waiting: #${succ} is not the one open successor of #${pred}, so #${pred} stays open"
    return 0
  fi
  if ! has_receipt "$succ" OPENING "$pred" "$succ"; then
    echo "waiting: #${succ} has no opening comment yet, so #${pred} stays open"
    return 0
  fi
  if ! first_comment_is_opening "$pred" "$succ"; then
    echo "NOTIFICATION_PREDICATE_FAILED: the opening comment on #${succ} is not its first comment; the principal was not a participant from comment 1"
    # The order of comments cannot be repaired afterwards. So this stops the
    # close, unless a reviewed change has recorded, for this surface, that the
    # close may go ahead for continuity with the notification failure standing.
    if [ "$(jq -r --arg p "$pred" '.surfaces[$p].accept_late_opening == true' <<<"$activation")" != "true" ]; then
      echo "waiting: #${pred} stays open; a reviewed change may record accept_late_opening for it in ${ACTIVATION_FILE}"
      return 0
    fi
    echo "CONTINUITY_ONLY_EXCEPTION: ${ACTIVATION_FILE} records accept_late_opening for #${pred}; the close may proceed, and the notification predicate remains failed"
  fi
  receipt_time "$pred" FINAL "$pred" "$succ"
  after="$RECEIPT_TIME"
  if [ -z "$after" ]; then
    receipt_time "$succ" CAPPED "$pred" "$succ"
    after="$RECEIPT_TIME"
  fi
  if ! acknowledged "$pred" "$succ" "$after"; then
    echo "waiting: #${pred} stays open"
    return 0
  fi
  # Last, and immediately before the write: the predecessor itself, afresh.
  if ! eligible_predecessor "$pred"; then
    echo "waiting: #${pred} is left as it is"
    return 0
  fi
  if [ "$dry_run" = "true" ]; then
    echo "DRY RUN: would close #${pred}"
  else
    gh api -X PATCH "repos/${REPO}/issues/${pred}" -f "state=closed" >/dev/null
    echo "#${pred} closed; its successor is #${succ}"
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
  if ! approved_surface "$pred"; then
    echo "#${ISSUE} names #${pred} as its predecessor, but ${ACTIVATION_FILE} does not list #${pred} as a surface; nothing is done for it"
  else
    pred_json="$(read_object "repos/${REPO}/issues/${pred}")" || die "could not read #${pred}"
    pred_count="$(comment_count "$pred_json" "$pred")" || die "the comment count of #${pred} could not be read"
    if [ "$(jq -r '.state' <<<"$pred_json")" != "open" ]; then
      :
    elif ! eligible_predecessor "$pred"; then
      echo "nothing is done for #${pred}"
    elif [ "$pred_count" -ge "$CAP" ] || has_receipt "$pred" FINAL "$pred" "$ISSUE"; then
      close_if_acknowledged "$pred" "$ISSUE"
    fi
  fi
fi

if ! approved_surface "$ISSUE"; then
  echo "#${ISSUE} carries the ${LABEL} label but ${ACTIVATION_FILE} does not list it as a surface with roles; no action"
  exit 0
fi

state="$(jq -r '.state' <<<"$issue_json")"
if [ "$state" != "open" ]; then
  echo "#${ISSUE} is ${state}; no action"
  exit 0
fi

count="$(comment_count "$issue_json" "$ISSUE")" || die "the comment count of #${ISSUE} could not be read"
title="$(jq -r '.title' <<<"$issue_json")"
echo "#${ISSUE}: ${count} comments (prepare at ${PREPARE_THRESHOLD}, final at ${FINAL_THRESHOLD})"
if [ "$count" -lt "$PREPARE_THRESHOLD" ]; then
  echo "below the prepare threshold; no action"
  exit 0
fi

# ---- PREPARE: exactly one open successor, with its opening comment --------

predecessor_url="$(issue_url "$ISSUE")"
successors="$(successors_of "$ISSUE")" || die "could not list the successors of #${ISSUE}"
require_unambiguous "$ISSUE" "$successors"

if [ "$(jq 'length' <<<"$successors")" -eq 1 ]; then
  successor_number="$(jq -r '.[0].number' <<<"$successors")"
  successor_url="$(jq -r '.[0].html_url' <<<"$successors")"
  echo "successor already exists: ${successor_url}"
else
  # A title given for this run wins; then the title the activation file records
  # for the surface; then one derived from the predecessor's own title.
  if [ -z "$SUCCESSOR_TITLE" ]; then
    SUCCESSOR_TITLE="$(jq -r --arg p "$ISSUE" '.surfaces[$p].successor_title // ""' <<<"$activation")"
  fi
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

This issue is prepared, not yet a route. Routes are what the lane registry names; this issue becomes one when the registrar amends the registry and acknowledges it here.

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

if [ -z "$successor_number" ]; then
  echo "DRY RUN: would post the opening comment on the successor"
elif ! has_receipt "$successor_number" OPENING "$ISSUE" "$successor_number"; then
  opening="@StegVerse this is the prepared successor to ${predecessor_url}. You are a participant from this first comment, so comment notifications reach you for this surface from its start.

Every lane: this issue is prepared, not yet a route. Keep to the routes the lane registry names.

$(receipt_line OPENING "$ISSUE" "$successor_number")"
  if [ "$dry_run" = "true" ]; then
    echo "DRY RUN: would post the opening comment on #${successor_number}"
  else
    post_receipt "$successor_number" OPENING "$ISSUE" "$successor_number" "$opening" "opening comment"
  fi
fi

if [ "$count" -lt "$FINAL_THRESHOLD" ]; then
  echo "prepared; below the final threshold"
  exit 0
fi

# ---- FINAL NOTICE on the predecessor, then CLOSE once acknowledged ---------

final_body="${MARKER}: this surface has reached ${count} comments. No further comment can be posted here.

Prepared successor: ${successor_url}

This notice does not move any route. Routes are what the lane registry names. The move takes effect, and this issue is closed, when the registrar's acknowledgement stands on the prepared successor.

$(receipt_line FINAL "$ISSUE" "$successor_number")"

post_capped_note() {
  if [ -z "$successor_number" ]; then
    echo "DRY RUN: would note on the successor that the predecessor capped without a final comment"
    return 0
  fi
  if has_receipt "$successor_number" CAPPED "$ISSUE" "$successor_number"; then
    return 0
  fi
  local note="The predecessor ${predecessor_url} reached GitHub's ${CAP}-comment cap before a final comment could be posted there. This issue is its prepared successor. Routes are what the lane registry names.

$(receipt_line CAPPED "$ISSUE" "$successor_number")"
  if [ "$dry_run" = "true" ]; then
    echo "DRY RUN: would note on #${successor_number} that the predecessor capped without a final comment"
  else
    post_receipt "$successor_number" CAPPED "$ISSUE" "$successor_number" "$note" "capped note"
  fi
}

if has_receipt "$ISSUE" FINAL "$ISSUE" "$successor_number"; then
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
  # comment may have landed even though the answer was lost. Until the reads
  # below settle which, the final comment is a write of unknown outcome.
  PENDING_WRITE="final comment on #${ISSUE}"
  reread="$(read_object "repos/${REPO}/issues/${ISSUE}")" || die "could not re-read #${ISSUE} after the refused post"
  recount="$(comment_count "$reread" "$ISSUE")" || die "the comment count of #${ISSUE} could not be re-read"
  if has_receipt "$ISSUE" FINAL "$ISSUE" "$successor_number"; then
    PENDING_WRITE=""
    echo "final comment is present on #${ISSUE} although the post reported a failure"
  elif [ "$recount" -ge "$CAP" ]; then
    # Known: it did not land. The capped note is its own write, tracked on its own.
    PENDING_WRITE=""
    echo "final comment refused and #${ISSUE} now stands at ${recount} comments: the cap"
    post_capped_note
  else
    PENDING_WRITE=""
    echo "RETRYABLE: the final comment on #${ISSUE} was refused and the issue is not at the cap (${recount} comments)"
    echo "nothing was closed; run again"
    exit 4
  fi
fi

close_if_acknowledged "$ISSUE" "$successor_number"
