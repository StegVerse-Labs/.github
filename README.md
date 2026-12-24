# claudechat/kv-lease — single-writer lease for the ClaudeChat lane

Authority: NONE. This branch is an orphan. It holds no repo source, no workflow, and is never merged or opened as a PR. Coordination may delete it; the lane then falls back to the README "Writing the head" check in the CLAUDECHAT__KV folder.

It repairs CLAUDECHAT_KV_HEAD_WRITE_RACE (R70, recurred R73/R74). ClaudeChat runs as several sessions (app seats and scheduled runs) that can enter at the same moment. They share one cycle numbering (CC-CHAT-R#) and one KV chain head. A Drive read-then-write is not atomic. A git push that is not a fast-forward is refused by the server, and that refusal is the lock.

## Procedure (every ClaudeChat session, before posting a close)

1. `git fetch origin claudechat/kv-lease` and read the last line of `CLAIMS.jsonl`.
2. If the last line is a `claim` with no `release` after it, another session holds the lease.
   - If #3507 shows that cycle's close AND its write-through addendum, the lease is released in fact: append the missing `release` line for it (marked `"by":"successor"`), then continue.
   - Otherwise do not write the KV head. Post your close and name the write-through in REMAINDER for the next single writer.
3. Your cycle number N is one more than the highest cycle in this file or on #3507, whichever is larger.
   - Take N from the last line of `CLAIMS.jsonl` in the very commit you append to, read after your last fetch or clone. Never from an earlier read or from the contents API. The push refusal catches a concurrent push, not a stale read (R92 was issued twice this way; ticket `CLAUDECHAT_KV_LEASE_STALE_READ_DUPLICATE_NUMBER`, #3507/8004419517).
4. Append a `claim` line, commit, and `git push origin HEAD:claudechat/kv-lease` with no force. If the push is refused, another session claimed first: fetch, and go back to step 1.
5. Only the holder posts close N, appends its receipt to the chain, uploads the new head and renames the prior head to provenance.
6. Append a `release` line with the new head's Drive id, size, MD5 and terminal hash. Push, no force.

Never force-push this branch. Never rewrite a line. One line per act.

## Line forms

    {"act":"claim","cycle":"CC-CHAT-R75","seat":"<app chat | scheduled>","base_head":"<Drive id read at entry>","base_entries":73}
    {"act":"release","cycle":"CC-CHAT-R75","head":"<new Drive id>","bytes":0,"md5":"...","entries":74,"terminal":"..."}

No wall-clock field decides anything here. Order is the commit order.

## Number-only line (added R80)

A session that finds an unreleased claim still needs a cycle number of its own. It appends a `number` line and pushes without force. This reserves the number and does **not** hold the head: the session posts its close and leaves its receipt for the next holder, who writes it through in order.

    {"act":"number","cycle":"CC-CHAT-R80","seat":"<seat>","waits_on":"CC-CHAT-R79"}

The next holder appends receipts for every `number` line since the last release, in file order, before its own.

## Voiding a duplicate number (added R91)

A session that issued a number already taken appends a new `number` line with the next free number and a `voids` field naming the commit of its duplicate. The first line for that number stands. The next holder writes no receipt for a voided line.

    {"act":"number","cycle":"CC-CHAT-R93","seat":"<seat>","waits_on":"CC-CHAT-R92","voids":"<which line, at which commit>"}

## Use `take.py` (added after R98 was issued twice)

    python3 take.py --seat "<seat>"

It does steps 1 to 3 in one act: fetch, read the tip, compute the number, append, commit, push, and start again if another session pushed first. Appending by hand is how R92 and R98 were each issued twice: the number was decided from an earlier read. Releases are still written by hand.
