# Gig Board domain binding mirror handoff

Goal Task ID: `GIG-BOARD-DOMAIN-BINDING-001`
COSV ID: `10100000111000`
Canonical coordination state: `PROPOSED`; completion claimed/validated false; native claim/fence null.
Registry: G354 / 150 tasks at `dbb4d22fc75c7b0e89b0831cab262295a00d4b83` (PR #3488).
Task record: `data/canonical-task-records/GIG-BOARD-DOMAIN-BINDING-001.json`.
Scope seal: `control/goal-scope-seals/GIG-BOARD-DOMAIN-BINDING-001.json`, digest `sha256:25173f451e22b75e902e25e0d87b2c0e9cd834e147e92f7d5acd484aa9161679`.
Frontier: https://github.com/StegVerse-Labs/.github/issues/3477

## Authorization and checkout

The principal handed over `CODEX__INSTRUCTIONS__GIG_BOARD_BINDING_AND_RATCHET__001` (issued 2026-12-02 09:43 CST) and expressly directs this additions-only public binding. Registration return #3477/7348779573 resolves the former missing-identity predicate; prior proposal-only statements in PR #3487 are superseded by the committed identity above.

Reader #3477/7350920351 and selector/checkout #3477/7350931982 record this CODEX worker cycle. Checkout expires 2026-12-02 12:00 America/Chicago or literal release earlier. This is a coordination/source checkout; no authentic WorkerCoordinator claim/fence or canonical admission is asserted. Canonical state is preserved until its owner reconciles actual execution evidence.

## Scope and acceptance

Add one proxied CNAME `gig-board.stegverse.com` to `0aec1441-924f-4cb6-bcb8-b9c251511a6c.cfargotunnel.com`, and one exact-host ingress on remotely managed tunnel `0aec1441-924f-4cb6-bcb8-b9c251511a6c` to `http://127.0.0.1:8831`. Preserve every existing DNS record, ingress object/order, and other tunnel setting. No host, service-content, credential, or new hosting changes.

| Public path | Status | Required content |
| --- | --- | --- |
| /health | 200 | gig-board service |
| /api.json | 200 | machine-readable gig-board contract |
| /api/gigs | 200 | GIG-AVATAR-001 |
| /replay | 200 | MATCH; retain observed chain anchor |

Coordinator independently performs all four acceptance reads after CODEX files provider receipts. Executor reads alone do not confer non-author verification or canonical completion.

## Provider preflight

Account `8185a1dd97f5ec1443b3b61e4111a97f`; zone `c7a44c2af0040daf731b07c792ee677c`. Fresh API read found zero exact-name DNS records and no existing Gig Board ingress. Tunnel version 18 has 37 rules including the final `http_status:404` catch-all. Insert exactly one rule immediately before that final rule. Re-read immediately before writing and abort on changed predecessor state; read back both resources and compare preserved settings/rules after writing.

## Paired ratchet repair

The principal also directs regeneration of `.stegverse/test-sets.json` using `python3 scripts/test_set_selection.py generate --spec .stegverse/test-set-spec.json --out .stegverse/test-sets.json`. Existing owner remains `ENTERPRISE-HOST-PROVIDER-ERADICATION-001`, COSV `40000100100000`; its canonical handoff is `docs/ENTERPRISE_HOST_PROVIDER_ERADICATION_MIRROR_HANDOFF.md`. No duplicate repair task is created. This generation adds the missing `receipts/admissible-source-generation-capability/generation-results/**` entry to `surface_graph`; sets and inputs are unchanged. Require an actual successful main Test suite ratchet run before calling that repair discharged; failed historical runs 46903552086 and 46904083808 are provenance.

## Continuation

Record DNS id, tunnel version/readback, preservation comparison, four external read receipts, exact source/CI results and unresolved predicates under `evidence/gig-board-domain-binding-20261202/` and on #3477. Any failed predicate gets failure_code, failed_predicate, required_evidence_or_repair, retry_entrypoint, owning_existing_goal and next_attempt. Preserve existing HOME activation owner #3443/7004226908 and the 40-manifest self-audit backlog; do not imply prepared #3476 is operative.

Session Prompt Count: 2 (instructions plus execution request). Goal Prompt Count: 2/20 observed across the prior binding request and this continuation; no reset at registration. Prior request explicitly reported one qualifying prompt with earlier cumulative history unconfirmed. Four actionable watches unchanged. Manual Work: None.

## Executed provider result — 2026-12-02

DNS record `21c5678f3fabecef380926f2d0ae611e` was created at `2026-12-02T15:49:49.392972Z` and read back with the exact proxied CNAME target. Tunnel version 18 -> 19 adds the one ingress; all 37 prior rules/order and all other settings compare equal after removing that addition. The tunnel API reports healthy; connector `832684b0-83d5-4655-bef1-1e6e8445c012` runs cloudflared 2026.11.1 with active connections.

All four fresh public reads returned HTTP 502 Cloudflare Bad Gateway. Required service, contract, gig and MATCH acceptance remains false; replay anchor is unobserved. Literal receipts: [provider-and-public-readback.json](../evidence/gig-board-domain-binding-20261202/provider-and-public-readback.json). Existing origin owner received the six-field `GIG_BOARD_PUBLIC_ORIGIN_BAD_GATEWAY` repair on #3477/7351026048: inspect the listener, Host header and cloudflared logs in the actual connector namespace, then restore the existing path and return local/public receipts. Leave the correct binding intact. Coordinator independent acceptance remains owed; no tag/release/propagation or canonical completion is claimed.

## G354 remainder dispositions

Plan only, immutable predecessor `dbb4d22fc75c7b0e89b0831cab262295a00d4b83`, G354/150. Exactly 40 row-less manifests (39 identities, two TestFlight manifests) were processed. Seventeen refuse `REGISTRY_GENERATION_NOT_OBSERVED_TIP`; 23 refuse `REGISTRATION_REQUEST_SCHEMA_INVALID`. Each literal receipt includes its six-field remediation. [Complete dispositions](../evidence/gig-board-domain-binding-20261202/g354-registration-plan-dispositions.json) are returned to the existing Registry owner; no registration request, aggregate, shard or vector was applied or changed. The independent coordination-pattern census remains separate existing validator work.

The existing HOME activation #3443/7004226908 remains maintainer-owned. The live registry still resolves capped #3471; prepared #3476 is not operative. Existing maintainer must rebase its prepared candidate on the verified current registry, preserve #3477 pairing, amend only the operative home line and dated note, then publish raw readback/hash and carry actual queue/claim state. This continuation creates no replacement task or watch.
