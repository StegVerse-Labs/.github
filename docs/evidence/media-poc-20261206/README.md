# Media POC evidence — 2026-12-06

This is CODEX's independent read of Muse's media implementation. Inputs are public chain and file bytes, not the author's replay verdict. No author replay/checker implementation or payer client was run. The browser executes the served player client when exercising playback.

Initial snapshot: 9 entries; head `9ff66177824157b076644aa5debb7d0130f026ca5e8760deedbb53b1b0243424`. Every hash, sequence and previous link independently recomputes MATCH from GENESIS. A separate browser fetch returns the same chain entries.

All ten segment files match manifest SHA256 and byte counts, including both playlists. Total: 5,436,020 bytes. Results are captured in `segment-verification.json`. These checks verify HLS segment transport, not the source MP4 digests, human attention, or frame-level delivery.

Replay a captured snapshot with `python verify_chain.py public-chain-initial.json`. Use Python's default ensure_ascii=True, sorted keys, compact separators, UTF8. Independent negative controls change one payload byte, one previous link, one sequence, and the declared head; each must return MISMATCH.

Registration request is checked with the repository's existing manifest transition, scope seal and collision checks. Registration receipts carry NONE_REGISTRATION_ONLY; they grant no claim/fence or runtime authority. Public hostname, unpaid-play evidence and final close are appended only after observed.

The complete source handoff and owner boundaries are summarized in [the canonical handoff](../../MEDIA_POC_ROUTING_AND_VERIFICATION_001_MIRROR_HANDOFF.md).

## Final public result

T1/T2 technical evidence is filed; canonical G395 state remains PROPOSED pending its governed transition. `independent-verdict.json` recomputes18 entries MATCH at head905a606298708cf748586d0da32e52fe0c819f0b288ab33bd3b18e73b7299693. The original9-entry prefix is unchanged. Replay with `python verify_chain.py public-chain.json`.

`routing-receipt.json` records v21->v22, preserved40 prior ingress rules and30 prior DNS records. `browser-playback.json` records actual Chrome play-12, delivery5/5, COMPLETE18,425/75 split and payment NONE. `public-host-capture.json` holds equal fresh chain reads from both hostnames and rehashed original10 segment files from the new hostname.

`source-findings.json` and `client-source-checks.json` bound native-HLS and YouTube limitations; they do not claim device or YouTube runtime verification. `CODEX_MEDIA_POC_CLOSE_20261206.json` is the machine-readable continuation. A first browser failed to load the existing CDN player engine; the second browser ran the unmodified served page and completed playback. No source patch or payment act was needed.
