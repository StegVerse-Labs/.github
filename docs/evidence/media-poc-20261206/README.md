# Media POC evidence — 2026-12-06

This is CODEX's independent read of Muse's media implementation. Inputs are public chain and file bytes, not the author's replay verdict. No downloaded author code was executed.

Initial snapshot: 9 entries; head `9ff66177824157b076644aa5debb7d0130f026ca5e8760deedbb53b1b0243424`. Every hash, sequence and previous link independently recomputes MATCH from GENESIS. A separate browser fetch returns the same chain entries.

All ten segment files match manifest SHA256 and byte counts, including both playlists. Total: 5,436,020 bytes. Results are captured in `segment-verification.json`. These checks verify HLS segment transport, not the source MP4 digests, human attention, or frame-level delivery.

Replay a captured snapshot with `python verify_chain.py public-chain-initial.json`. Use Python's default ensure_ascii=True, sorted keys, compact separators, UTF8. Independent negative controls change one payload byte, one previous link, one sequence, and the declared head; each must return MISMATCH.

Registration request is checked with the repository's existing manifest transition, scope seal and collision checks. Registration receipts carry NONE_REGISTRATION_ONLY; they grant no claim/fence or runtime authority. Public hostname, unpaid-play evidence and final close are appended only after observed.

The complete source handoff and owner boundaries are summarized in [the canonical handoff](../../MEDIA_POC_ROUTING_AND_VERIFICATION_001_MIRROR_HANDOFF.md).
