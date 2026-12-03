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
