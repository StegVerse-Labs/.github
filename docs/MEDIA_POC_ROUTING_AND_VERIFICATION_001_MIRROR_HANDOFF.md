# Media POC routing and independent verification

Goal Task ID: MEDIA-POC-ROUTING-AND-VERIFICATION-001 (canonical G395, merged in PR #3503 at 2d78fc118156bd3de5fe91635396f13ad27b01d1).
Source: owner-delivered MEDIA_POC__HANDOFF__01, issued by Muse 2026-12-06 12:31 CST.
Session Prompt Count: 2. Goal Prompt Count: 1/20; no previous canonical record found at G394.
Canonical coordination state: PROPOSED; row equals shard and COSV is 10100000110000. Initial G394 registration gap is repaired. Request is NONE_REGISTRATION_ONLY, with claim_ref/fence_ref null and projection_only true. Registration does not mint runtime authority.

## Authorized scope and acceptance

MEDIA-POC-T1: bind media.stegverse.org to the existing EOS app, port8828, using the existing healthy remotely managed Cloudflare tunnel. Preserve every existing ingress rule and DNS record. Read back200 at /media/player, then one test play and completion on the same public chain.

MEDIA-POC-T2: CODEX independently verifies Muse's result. Replay every entry from GENESIS: SHA256 over sorted compact JSON of {seq,prev,payload}, UTF8, Python default ensure_ascii. First prev=GENESIS; later prev=preceding hash. Hash all ten segment files from both entry manifests; confirm bytes and playlist membership. File exact inputs, script and verdict.

The implementation remains Muse's: ~/workspace/media-poc/media_chain.py and page/index.html, mounted in ~/workspace/eos-app/run.py. This session has no access to those origin paths and makes no origin source edit.

## Source snapshot and independent discharge

Public chain: https://eos.stegverse.org/media/chain. Source-issued standing:9 entries, head9ff66177824157b076644aa5debb7d0130f026ca5e8760deedbb53b1b0243424. Two works, chain-of-light and hill-country-drift, each10s / five HLS segments. View price500 micro-USDC. First work attribution100% StegVerse LLC; second85% StegVerse LLC/15% Build Lanes collective, latter address null. Media source digests are declarations until source MP4 bytes are available; segment verification does not verify the MP4 digest.

Existing source play-3 has five segment receipts and COMPLETE with payment NONE. Segment resolution is two seconds. Receipts demonstrate byte delivery, not proof of human attention. No payment, external customer, artist payout, frame-level transport, or YouTube playback is claimed.

MEDIA-POC-D1 page byte-count display was patched by Muse; fresh-page test must check nonzero byte counts. Original chain counts were already correct, so no chain repair is authorized or needed.

## Remaining owner and lane boundaries

T3: Rigel uploads the two test clips to his YouTube account (unlisted acceptable) and provides video IDs. A lane then wires play/completion events, explicitly identifying this as play/completion resolution; segment receipts do not apply to YouTube transport. No upload performed here.

T4: first real crossing is Rigel's or an explicitly authorized payer lane's wallet act. No payer-kit is executed here. Once a real settled crossing exists, the service must verify its rail,pair,amount and tx before SETTLE; a subsequent COMPLETE must state SETTLED. Payment stays NONE until that evidence exists.

T5: commercial media.stegverse.com design remains later and unbuilt, under POC -> artist kit -> platform integration. No new build authorized.

## Continuation

Authenticate committed canonical task and request-derived COSV, then read this file. File routing before/after and independent verification under docs/evidence/media-poc-20261206/. Keep technical outcome distinct from canonical state, native admission, claim/fence and release. Current pairing resolved from lane registry is #3477; registered CODEX home #3471 is capped, and prepared #3476 is not substituted.

## CODEX filed result — 2026-12-06, 12:59 CST

T1 and T2 technical discharge is FILED. Canonical state remains PROPOSED, completion claimed/validated false; no native admission or WorkerCoordinator claim/fence is inferred from the external-account work.

- Public player: https://media.stegverse.org/media/player returns200. DNS CNAME c11d3051695157427e3e5b351aa5bc8c points, proxied, to the existing named tunnel. Ingress v21 -> v22 adds only media.stegverse.org -> http://127.0.0.1:8828 before the terminal404. All40 prior rules and all30 prior DNS records preserved; final counts41/31. Cloudflare reordered object keys in the new rule; canonical-value equality and original array order were verified on readback.
- Both hostnames return the same18-entry chain. CODEX's own verifier recomputes every hash, sequence and link from GENESIS: MATCH, terminal905a606298708cf748586d0da32e52fe0c819f0b288ab33bd3b18e73b7299693. All original9 entries remain byte-equivalent as structured records. Two later MEDIA_ENTRYs were appended independently by the source owner; their content is outside this goal's acceptance.
- Both original works'10 segments match manifest SHA256 and byte counts, totaling5,436,020B. Both playlists declare5x2s. Checks repeated through the new hostname. Original MP4 digests remain unverified.
- Chrome visibly played Hill Country Drift to ended=true at10.069332/10.069332s, no media error. PLAY play-12 seq12; segment receipts13..17; COMPLETE18, delivery COMPLETE5/5. Fresh-page D1 byte counts513428/542756/540876/526964/476768 were displayed correctly. Split425/75 micro-USDC; payment NONE. This is an unpaid specimen, not customer settlement or payout.
- Exact-head CI8b07370a08a2fd1ce67edca2b279a014faf93327 passed before merge. Necessary preexisting TEST_SET_MANIFEST_STALE was repaired with the existing generator: one added dependency line, no test/spec/baseline/exclusion changes.130 registration tests +23 selector tests passed locally; four tamper controls reject payload/link/sequence/head changes.

Evidence, routing readbacks, full snapshots, replay script and machine close: [docs/evidence/media-poc-20261206/](evidence/media-poc-20261206/README.md).

## Findings and exact continuation

MEDIA-POC-D2: served native-HLS branch does not send segment receipts. This is a source-path finding, not an actual iPhone test. Source owner must test/fix this path or present its lower receipt resolution explicitly. hls.js playback verified above does not validate the native branch.

T3 correction: the current inline client has no YouTube IFrame API code (no YT.Player/onYouTubeIframeAPIReady). The face's built/one-line-configuration wording exceeds the served implementation. Rigel's uploads/video IDs and the lane's adapter wiring both remain. No upload or YouTube playback occurred here.

T4 remains the owner's or explicitly authorized payer's act. No payment was attempted; Build Lanes collective's attribution address remains null. T5 remains later and unbuilt. Existing Registry/governance keeper may now consume the technical evidence through its admitted transition path; the source/evidence commit is not that transition.

Claims released; Owner interventions:0; restatement_events:0. No manual action needed for T1/T2. No new deployment/release tag or cross-repository propagation is asserted; no media implementation source was released by this lane. All four actionable watches unchanged.
