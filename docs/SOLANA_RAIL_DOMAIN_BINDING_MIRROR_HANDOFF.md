# Solana rail domain binding mirror handoff

Goal requested by principal: SOLANA-RAIL-DOMAIN-BINDING-001.
Registry read: StegVerse-Labs/.github main d2863a1702faacf1ee2383af46b62d95c4ed2c2d; aggregate G353, 149 tasks; no matching task or shard. COSV unissued; no canonical coordination state asserted. This handoff records direct principal-authorized infrastructure work and does not mint Registry or WorkerCoordinator authority.

## Authorized scope

Instruction CODEX__INSTRUCTIONS__SOLANA_RAIL_DOMAIN_BINDING__01, supplied directly by the principal 2026-11-28: add proxied CNAME solana.stegverse.org to the existing named tunnel serving 4lph4.stegverse.org, then add ingress to http://127.0.0.1:8817. Preserve all other DNS records and ingress rules, their relative order, all origin settings, tunnel token and rail service. No new tunnel. Four public GET checks: /health 200 contains 0R10N15 Solana rail (USDC); /offer 200 contains full-eval; /status.json 200 kind component-self-report and chain.verdict MATCH, report chain.terminal_anchor; /replay 200 verdict MATCH.

## Provider discovery

Cloudflare zone stegverse.org 89dc31816007ab82c8e0ae5c235a32cb; account 8185a1dd97f5ec1443b3b61e4111a97f. Existing tunnel 8374 / 0aec1441-924f-4cb6-bcb8-b9c251511a6c is healthy, remote_config=true, config_src=cloudflare. Existing 4lph4 CNAME points to 0aec1441-924f-4cb6-bcb8-b9c251511a6c.cfargotunnel.com. Configuration v14 has 26 named ingress rules and terminal http_status:404. Solana DNS and ingress absent. Add the new rule immediately before catch-all, leaving all preexisting entries intact.

## Continuation

Provider mutations and public verification pending. On failure retain a six-field non-ALLOW naming DNS propagation, ingress, or origin reachability precisely. Coordinator owns StegStatus row and public-origin KV follow-ons; do not perform them. Existing watches untouched. Registry owner must reconcile the requested task through its native registration path; never borrow a sibling Goal/COSV or replay successful provider writes for registration.

## Actual result — 2026-11-28 22:53 America/Chicago

DISCHARGED: all four technical verification predicates PASS. Proxied CNAME record 20eb815dc9e3ac232e4435fafe58d38b created at 2026-11-29T04:52:27.984711Z. Existing tunnel 8374 configuration v14 -> v15 at 04:52:28.355781Z adds only solana.stegverse.org -> http://127.0.0.1:8817 immediately before terminal 404. Cloudflare reread proves all 19 preexisting DNS records identical and entire previous configuration identical after removing the one new rule. Token, service, host settings and port untouched.

Public GET readback at 04:52:59Z: /health HTTP 200 with exact service identity; /offer HTTP 200 with full-eval; /status.json HTTP 200 with kind=component-self-report, chain.verdict=MATCH; /replay HTTP 200 with verdict=MATCH. status.json chain.terminal_anchor=da4d1d76dd2bd9eb81b2d50c47a93a4de2490bafc574aec0f0763297699031ac. Full bodies, SHA256 values and provider before/after comparison retained in docs/evidence/solana-rail-domain-binding-20261128.json and its provider evidence file. Initial Python-urllib edge 403/1010 was resolved by normal Mozilla/5.0 GET; no security configuration changed. Earlier pre-binding reads returned 503 and were not discharge evidence.

## Native registration reconciliation

The existing manifest-directed registration path returned ALLOW for plan, apply and exact-byte verify against G353. This is a review-branch candidate, not canonical main acceptance. Derived candidate successor G354 adds SOLANA-RAIL-DOMAIN-BINDING-001 with COSV 10100000100000, state PROPOSED, completion claimed=false/validated=false and null claim/fence. Receipts in docs/evidence/solana-registration-{apply,verify}-20261128.json. Registration is state representation only; infrastructure execution was directly authorized by the principal. No native execution authority, claim or completion is asserted.

Session Prompt Count 2; Goal Prompt Count 1/20. No queue claim held or to release. No manual work. No further provider writes required. Next existing-owner step: consume the filed technical discharge for canonical acceptance and coordinator-owned StegStatus/public-origin KV follow-ons, without replaying successful binding writes. Preserve all four watches and existing goal counters.

Publication condition: automatic approval review rejected a direct main push because the broad shared-branch Registry/evidence mutation lacked explicit authorization. The safer disposition is a reviewable PR. Main remains G353 without this Goal until that PR is merged; the successful Cloudflare binding must not be replayed. Technical evidence remains PASS; candidate COSV/state are not canonical until merged.

Review PR scope: evidence, README, handoff and registration proposal only. Derived Registry successor files were verified locally and await existing-owner registration publication; this PR does not change the aggregate Registry.

## CODEX-R021 — dated evidence maintenance (2026-12-20 CST)

CC-CHAT-R34 [independent HOLD](https://github.com/StegVerse-Labs/.github/pull/3483#issuecomment-7886858097) found the saved four body hashes and paired candidate receipt hashes consistent; it did not rerun the public endpoints. At main `9bd539371aaf75627ed2fb8453b3cbf5ad82d9e2` the aggregate remains G430 / 227, and SOLANA-RAIL-DOMAIN-BINDING-001 remains absent. The G353/G354 references above are dated original observations, never current registration or a native claim. The original request and its apply/verify evidence are retained as historical receipts, not a current ALLOW. R-1/R-3: the registrar and Coordination must serialize and regenerate the request against the admitted tip; no generation is minted here. The previously stated 47 registration/scope tests PASS lacks an exact command and head; withdraw that claim as current/replayable test evidence (N-1). No fresh runtime or test execution is asserted. R-4: integrate the main README with the original Solana addition, preserving both histories and all five evidence/proposal blobs. No provider mutation, task admission, scope change, merge or release.
