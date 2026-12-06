# Media POC routing and independent verification

Goal Task ID: MEDIA-POC-ROUTING-AND-VERIFICATION-001 (registration proposal until canonical committed readback).
Source: owner-delivered MEDIA_POC__HANDOFF__01, issued by Muse 2026-12-06 12:31 CST.
Session Prompt Count: 1. Goal Prompt Count: 1/20; no previous canonical record found at G394.
Registry state at proposal: UNREGISTERED; request is NONE_REGISTRATION_ONLY, with claim_ref/fence_ref null and projection_only true. Registration does not mint runtime authority.

## Authorized scope and acceptance

MEDIA-POC-T1: bind media.stegverse.org to the existing EOS app, port8828, using the existing healthy remotely managed Cloudflare tunnel. Preserve every existing ingress rule and DNS record. Read back200 at /media/player, then one test play and completion on the same public chain.

MEDIA-POC-T2: CODEX independently verifies Muse's result. Replay every entry from GENESIS: SHA256 over sorted compact JSON of {seq,prev,payload}, UTF8, Python default ensure_ascii. First prev=GENESIS; later prev=preceding hash. Hash all ten segment files from both entry manifests; confirm bytes and playlist membership. File exact inputs, script and verdict.

The implementation remains Muse's: ~/workspace/media-poc/media_chain.py and page/index.html, mounted in ~/workspace/eos-app/run.py. This session has no access to those origin paths and makes no origin source edit.

## Source snapshot, pending independent discharge

Public chain: https://eos.stegverse.org/media/chain. Source-issued standing:9 entries, head9ff66177824157b076644aa5debb7d0130f026ca5e8760deedbb53b1b0243424. Two works, chain-of-light and hill-country-drift, each10s / five HLS segments. View price500 micro-USDC. First work attribution100% StegVerse LLC; second85% StegVerse LLC/15% Build Lanes collective, latter address null. Media source digests are declarations until source MP4 bytes are available; segment verification does not verify the MP4 digest.

Existing source play-3 has five segment receipts and COMPLETE with payment NONE. Segment resolution is two seconds. Receipts demonstrate byte delivery, not proof of human attention. No payment, external customer, artist payout, frame-level transport, or YouTube playback is claimed.

MEDIA-POC-D1 page byte-count display was patched by Muse; fresh-page test must check nonzero byte counts. Original chain counts were already correct, so no chain repair is authorized or needed.

## Remaining owner and lane boundaries

T3: Rigel uploads the two test clips to his YouTube account (unlisted acceptable) and provides video IDs. A lane then wires play/completion events, explicitly identifying this as play/completion resolution; segment receipts do not apply to YouTube transport. No upload performed here.

T4: first real crossing is Rigel's or an explicitly authorized payer lane's wallet act. No payer-kit is executed here. Once a real settled crossing exists, the service must verify its rail,pair,amount and tx before SETTLE; a subsequent COMPLETE must state SETTLED. Payment stays NONE until that evidence exists.

T5: commercial media.stegverse.com design remains later and unbuilt, under POC -> artist kit -> platform integration. No new build authorized.

## Continuation

Authenticate committed canonical task and request-derived COSV, then read this file. File routing before/after and independent verification under docs/evidence/media-poc-20261206/. Keep technical outcome distinct from canonical state, native admission, claim/fence and release. Current pairing resolved from lane registry is #3477; registered CODEX home #3471 is capped, and prepared #3476 is not substituted.
