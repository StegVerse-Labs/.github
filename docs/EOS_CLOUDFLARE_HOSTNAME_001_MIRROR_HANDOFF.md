# EOS Cloudflare hostname mirror handoff

Task coordinate: `EOS-CLOUDFLARE-HOSTNAME-001` (principal-issued; **not canonical at G355**).
Canonical Goal Task ID / COSV: UNASSIGNED. No identity or vector borrowed.
Canonical state: no EOS row; technical hostname work DISCHARGED.
Source instruction: `control/canonical-task-registration-requests/EOS__CLOUDFLARE__HOSTNAME__CODEX__01.json`, blob `50844364969566d94b60d4155beb14bdd03b5764`.

## Authorization and executed scope

The principal explicitly authorized the EOS-only exception to pre-registration execution in this session. This exception permits the requested Cloudflare provider change only. No native Task Registry admission, WorkerCoordinator claim/fence, or independent validation is asserted.

On 2026-12-02 at 22:13 CST, added exactly one proxied CNAME `eos.stegverse.org` to the same named tunnel target as 8374 and mykv, and exactly one ingress `eos.stegverse.org -> http://localhost:8828` immediately before the existing fallback. Tunnel `8374`, id `0aec1441-924f-4cb6-bcb8-b9c251511a6c`, configuration version19 ->20. DNS id `ac04ca18ac88869ef9dbdd24f5b7d629`.

Immediately before PUT, a fresh API read equaled the complete version19 predecessor and confirmed no exact-name DNS record. After PUT, removing the single EOS rule from the readback produced an object equal to the predecessor: all38 existing ingress rules, their relative order, and all other settings preserved. No token, credential, certificate or protocol endpoint was called; no origin/systemd change.

## Actual external verification

These are executor observations from the Codex cloud runtime via public HTTPS, outside the origin node. No local-node service request supplied these results. Checks completed at 2026-12-03T04:13:40–41Z.

| URL | HTTP status | Body excerpt |
| --- | --- | --- |
| https://cloudflare-dns.com/dns-query?name=eos.stegverse.org&type=A | 200 | Status0; A104.26.13.185,172.67.69.60,104.26.12.185 |
| https://eos.stegverse.org/health | 200 | status ok; service eos-app; port8828; app_chain MATCH; chamber_chain MATCH |
| https://eos.stegverse.org/api.json | 200 | service eos-app; endpoints include GET /health and POST /ask |
| https://8374.stegverse.org/health | 200 | status ok; service machine-economy-endpoint |

Full bodies and provider receipts: [provider-and-public-readback.json](../evidence/eos-hostname-20261202/provider-and-public-readback.json).
Baseline default urllib User-Agent reads returned EOS503 upstream-connect failure and 8374 403/error1010. The successful public reads use ordinary Mozilla/5.0 User-Agent, no credentials, no access bypass, no alternate hostname or tunnel.

## Registration remainder

The complete G355 aggregate151 rows and shard-directory listing contain no EOS identity. The existing instructions file is not a valid registration manifest. Running the unmodified canonical registration transition in plan mode on its exact fetched bytes returns `REGISTRATION_REQUEST_SCHEMA_INVALID`: missing schema, request_id, observed_registry_generation, record, vector, authority_effect; unexpected instruction-envelope properties. This is a registration-tool refusal, **not a Cloudflare API refusal**; Cloudflare mutations succeeded.

Existing Registry owner: convert this existing request into the schema-defined registration manifest, preserve the original principal instructions as source evidence, reconcile current-generation collisions and scope seal, derive exact COSV metrics from evidence, plan/apply/verify through the existing owner process, then return actual aggregate/shard/vector/seal commit references. No second hostname request or provider replay is needed. EOS public binding already passes acceptance.

CHECKED OUT: principal-issued EOS-only hostname addition, direct exception; coordination/source representation only.
DISCHARGED: exact DNS/ingress addition, preservation comparison and all4 public checks.
EVIDENCE: provider-and-public-readback JSON and #3477 discharge.
REMAINDER: canonical registration/reconciliation only; no EOS runtime repair indicated by these checks. Owner retains canonical completion and non-author validation.
Manual Work: None. No tag/release/propagation task applies to this routing-only change. All four actionable watches unchanged.
Session Prompt Count:4 (standing-instructions prompt, initial task, repeated task, explicit exception). Goal Prompt Count:3/20 recovery coordinate, cumulative canonical count pending owner reconciliation; no parent counter reset.


## Continuation check — 2026-12-03

Fresh complete Registry read remains G355/151, with no EOS-CLOUDFLARE-HOSTNAME-001 row. PR3492 remains open/unmerged at source head0d84a0d4627dc5c40809d9c062b02237f64623a3 before this continuation; its discussion contains no review or owner return. Pairing3477 was read through805 comments/tail7370242750: the only EOS-specific filings are the original reader7367373282 and discharge7367435504; no EOS registration return is present. Escrow's later result belongs to its separate hostname work and grants no EOS identity or authority.

The existing registration remainder stands: Registry owner repairs the existing instruction-envelope request and returns actual committed identity/COSV/aggregate/shard/vector/seal pointers. Consume the already-completed provider/public receipts; no repeat DNS/ingress write, additional watch, duplicate task, native claim or completion inference. No Cloudflare reads/writes or origin operations were performed in this continuation. This check does not re-date the public HTTP observations from2026-12-02.

Session Prompt Count:6 (including the intervening typo and corrected Yes); Goal Prompt Count:4/20 recovery coordinate. Manual Work:None. Existing provider/source checkout remains released; all four actionable watches unchanged.
