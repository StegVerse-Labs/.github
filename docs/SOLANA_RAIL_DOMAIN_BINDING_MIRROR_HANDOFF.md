# Solana rail domain binding mirror handoff

Goal requested by principal: SOLANA-RAIL-DOMAIN-BINDING-001.
Registry read: StegVerse-Labs/.github main d2863a1702faacf1ee2383af46b62d95c4ed2c2d; aggregate G353, 149 tasks; no matching task or shard. COSV unissued; no canonical coordination state asserted. This handoff records direct principal-authorized infrastructure work and does not mint Registry or WorkerCoordinator authority.

## Authorized scope

Instruction CODEX__INSTRUCTIONS__SOLANA_RAIL_DOMAIN_BINDING__01, supplied directly by the principal 2026-11-28: add proxied CNAME solana.stegverse.org to the existing named tunnel serving 4lph4.stegverse.org, then add ingress to http://127.0.0.1:8817. Preserve all other DNS records and ingress rules, their relative order, all origin settings, tunnel token and rail service. No new tunnel. Four public GET checks: /health 200 contains 0R10N15 Solana rail (USDC); /offer 200 contains full-eval; /status.json 200 kind component-self-report and chain.verdict MATCH, report chain.terminal_anchor; /replay 200 verdict MATCH.

## Provider discovery

Cloudflare zone stegverse.org 89dc31816007ab82c8e0ae5c235a32cb; account 8185a1dd97f5ec1443b3b61e4111a97f. Existing tunnel 8374 / 0aec1441-924f-4cb6-bcb8-b9c251511a6c is healthy, remote_config=true, config_src=cloudflare. Existing 4lph4 CNAME points to 0aec1441-924f-4cb6-bcb8-b9c251511a6c.cfargotunnel.com. Configuration v14 has 26 named ingress rules and terminal http_status:404. Solana DNS and ingress absent. Add the new rule immediately before catch-all, leaving all preexisting entries intact.

## Continuation

Provider mutations and public verification pending. On failure retain a six-field non-ALLOW naming DNS propagation, ingress, or origin reachability precisely. Coordinator owns StegStatus row and public-origin KV follow-ons; do not perform them. Existing watches untouched. Registry owner must reconcile the requested task through its native registration path; never borrow a sibling Goal/COSV or replay successful provider writes for registration.
