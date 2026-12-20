# Escrow public hostname handoff

Requested work identifier: ESCROW-CLOUDFLARE-HOSTNAME-001 (not yet a canonical Registry Goal Task ID).

## Authority and current truth
The principal explicitly authorized this escrow-only exception to prior canonical registration in this session on 2026-12-03. Current canonical aggregate generation 355 (151 records; blob 3fe259edf832bf4caaa1a049efbc9dce8029e89f) contains no exact requested ID. COSV and canonical lifecycle remain unassigned; no native admission or WorkerCoordinator claim/fence is asserted.

## Authorized change
Add only escrow.stegverse.com to the existing remotely configured Cloudflare tunnel 8374, pointing to http://localhost:8807, and create its proxied CNAME to that tunnel. Preserve all existing ingress entries and their relative order, the terminal fallback, and every other configuration property. Do not change credentials, protocol settings, service code, service token or service state.

## Discharge
Public non-node checks: DNS A answer; GET /health 200 with doc-escrow; GET /api.json 200 with doc-escrow; GET /verify/ESC-6631D8782FCB 200 metadata with role specification and bytes 37231, no document bytes; POST /deposit with empty JSON and no board token 403; GET https://8374.stegverse.org/health 200. Publish URL, status and body excerpt per check on StegVerse-Labs/.github issue #3477 with CHECKED OUT / DISCHARGED / EVIDENCE / REMAINDER.

## Execution state
Preflight: named tunnel healthy, remotely configured, configuration version 20, 39 ingress rules including terminal 404. Required ecosystem hosts match. No existing escrow DNS record or ingress entry. No mutations at this handoff's creation. Result will be recorded on #3477 and appended here.

## Continuation
Use actual public results and Cloudflare configuration readback. Never substitute a new route, alternate hostname or node-local verification. Registration reconciliation goes to existing Registry owner #3195; do not invent a canonical ID or COSV.

## Filed result — 2026-12-03

ESCROW-CLOUDFLARE-HOSTNAME-001 — PUBLIC HOSTNAME RESULT / DISCHARGE
CODEX / direct principal task. Principal explicitly authorized this escrow-only pre-registration exception in-session. Requested identifier is absent from canonical Registry generation 355 (151 tasks; aggregate blob 3fe259edf832bf4caaa1a049efbc9dce8029e89f); it is not represented here as a canonical Goal ID/COSV.

CHECKED OUT: 1 narrowly authorized hostname-add item.
DISCHARGED: 1 hostname addition; stated completion predicate PASS (public health 200/doc-escrow and tokenless POST /deposit 403). Five of six requested verification steps pass. Standing-deposit metadata step FAILS independently; no all-checks-pass claim.

IMPLEMENTED:
- Existing healthy remotely configured tunnel 8374, UUID 0aec1441-924f-4cb6-bcb8-b9c251511a6c.
- Added only escrow.stegverse.com -> http://localhost:8807 immediately before existing terminal http_status:404.
- Cloudflare PUT /accounts/<account>/cfd_tunnel/<tunnel>/configurations: success=true, errors=[]; version20 ->21, ingress39 ->40.
- Fresh readback with the new escrow entry removed is exactly equal to the entire pre-change configuration, including all 39 prior rules in their original relative order and all other configuration properties.
- Created only proxied CNAME escrow.stegverse.com -> 0aec1441-924f-4cb6-bcb8-b9c251511a6c.cfargotunnel.com, TTL auto (1). DNS API success=true/errors=[]; record444d69c96a9c9bb4df18babcb5902df3.
- No service code/token/state/credential/protocol modification; no authenticated POST, deposit, release or document read; no alternate route.

EVIDENCE — external execution environment, not the service node; public HTTPS, normal TLS verification; 2026-12-03 00:42:55–00:43:51 America/Chicago (06:42:55–06:43:51Z):
| Verify step | URL / method | HTTP status | Body excerpt / result |
| --- | --- | --- | --- |
| DNS | GET https://cloudflare-dns.com/dns-query?name=escrow.stegverse.com&type=A | 200 | Status:0; A answers 172.67.143.111 and 104.21.71.53 |
| DNS independent resolver | GET https://dns.google/resolve?name=escrow.stegverse.com&type=A | 200 | Status:0; same two A answers |
| Health | GET https://escrow.stegverse.com/health | 200 | {"service":"doc-escrow","status":"ok"} |
| Contract | GET https://escrow.stegverse.com/api.json | 200 | "service":"doc-escrow"; "Every POST requires the board token header."; shapes only |
| Standing deposit | GET https://escrow.stegverse.com/verify/ESC-6631D8782FCB | 403 | {"error":"board token required"}; required 200/role specification/37231-byte metadata NOT observed; no document bytes returned |
| Custody | POST https://escrow.stegverse.com/deposit — empty JSON {}, Content-Type application/json, no board-token header | 403 | {"error":"board token required"} |
| No regression | GET https://8374.stegverse.org/health | 200 | {"status":"ok","service":"machine-economy-endpoint"} |

Observation limits:
- Default Python User-Agent initially received Cloudflare edge403/error code1010 on both old and new health hosts. Browser User-Agent obtained the application responses above; no edge/security setting was changed.
- An initial concurrent metadata GET returned501 "Unsupported method ('{}GET')". Two later separate exact-path GETs and one no-cache/query-marked GET consistently returned the service403 above. Cause not established; no service repair attempted.
- Local libc DNS resolution in the external executor failed; two public DoH resolver readbacks independently establish the requested public A answers.

REMAINDER:
failure_code: ESCROW_PUBLIC_VERIFY_METADATA_REQUIRES_BOARD_TOKEN
failed_predicate: GET https://escrow.stegverse.com/verify/ESC-6631D8782FCB expected200 metadata but returns403 {"error":"board token required"} from the public path
required_evidence_or_repair: Existing doc-escrow service owner reconciles advertised GET verification policy versus actual token requirement and returns an authorized disposition; any service change is separate work outside this hostname-only instruction. Preserve custody gates. Coordinator also carries Registry identity reconciliation to existing owner #3195; do not invent a canonical ID/COSV.
retry_entrypoint: This discharge and docs/ESCROW_CLOUDFLARE_HOSTNAME_001_MIRROR_HANDOFF.md on codex/escrow-hostname-20261203; after an actual owner return, repeat only the unmet metadata check
owning_existing_goal: Requested work identifier ESCROW-CLOUDFLARE-HOSTNAME-001; canonical Goal ID/COSV unassigned; original coordinator/service owner retains service-policy work and Registry owner #3195 retains registration
next_attempt: Original coordinator/service owner consumes this exact response and files the narrow policy correction or accepted revised check; hostname/DNS addition is complete and must not be repeated

No source/native/runtime/singleton claim retained. No full lane-cycle/global queue exhaustion, canonical lifecycle transition, release/tag or propagation claim. Four actionable watches unchanged. Manual Work: None.


Authoritative discharge filing: https://github.com/StegVerse-Labs/.github/issues/3477#issuecomment-7370242750
