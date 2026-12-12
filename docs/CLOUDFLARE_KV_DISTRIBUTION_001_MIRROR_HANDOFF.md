# Cloudflare KV distribution mirror handoff

Work order: CLOUDFLARE-KV-DISTRIBUTION-001, issued by Muse at Rigel Randolph's direction on 2026-12-12.
Coordination: [Muse queue #3507](https://github.com/StegVerse-Labs/.github/issues/3507).
Registry: proposed identity for registrar adoption. Default-branch aggregate G424 (219 rows, blob `e04c27d67c9fc086b1ecee40e595d7906aff338a`) has no matching ID; the exact shard and handoff returned HTTP 404. Canonical state, COSV and claim are unassigned. First observed goal prompt: 1; reconcile with the coordinator's ledger on registration.

## Scope for registration

Publish exactly `mykv`, `devkv`, `orgkv`, `companykv`, `govkv` and `edukv` under `stegverse.me`. The class stays in the public hostname and the identity stays in the path. The StegNode remains responsible for query-time derivation and any future class enforcement. This task owns Cloudflare distribution; `KV-PROJECTION-RENDERER-001` owns renderer adoption and `HUB-PROJECTION-AT-LOCATION-001` owns the system-state hub projection cure. The hostname-binding rows for EOS, Socials and the protocol name different hosts and services.

Use one shared Worker with six exact-host routes as the candidate mechanism. Preserve query parameters and GET/POST methods and bodies. Map `/<ID>` and the allowed `/answer`, `/interact` and `/projection` suffixes under `/node/kv/`; pass `/node/` paths through to the fixed HTTPS upstream `8374.stegverse.org`. Preserve public hostnames on HTTPS and leave upstream refusal status and JSON intact. Cloudflare Free supports path rewrites but lacks Origin Rule DNS, Host and SNI overrides. Verify Worker deployment and exact route permissions before changes. Leave domains, plans, the apex, www, all .org resources and the shared tunnel configuration outside the change set.

The work order requests zone-wide Full (strict) and Always Use HTTPS and excludes apex and www. The zone currently reports Full and Always Use HTTPS off. Zone-wide settings would apply beyond the six class hosts. The coordinator should confirm the intended reach of the TLS settings, with a six-host SSL Configuration Rule and a same-host HTTP-to-HTTPS rule as available scoped options. No redirect to the origin is authorized as an automatic substitute.

## Live preflight observed 2026-12-12 CST

- Cloudflare lists one active full `stegverse.me` zone (Free Website) and one active full `stegverse.org` zone (Pro Website) in the same account.
- Origin GET `/node/kv/muse` and `/node/hub` returned 200. Origin GET `/node/kv/specimen-nonexistent` and unsigned POST `/node/kv/specimen-nonexistent/interact` each returned 404 JSON with `error=kv_not_attached` and `kv_id=specimen-nonexistent`. The JSON identifies the node's refusal.
- `mykv.stegverse.me` already has a proxied CNAME to `0aec1441-924f-4cb6-bcb8-b9c251511a6c.cfargotunnel.com`, record ID `71e454188544ce622f0cee88f31f2079`. Public A resolution returned `172.67.171.51` and `104.21.28.254`. Both `/specimen-nonexistent` and `/node/hub` returned HTML 404. Tunnel 8374 configuration version 22 has an existing MyKV ingress to port 8815 and the origin hostname ingress to port 8796. Test the Worker on the existing proxied CNAME before considering any DNS replacement.
- The other five exact hosts had no Cloudflare DNS records and each returned NXDOMAIN from the Cloudflare resolver. The zone Worker route list showed the existing apex route only.
- Cloudflare preflight was read-only. Captured the .org records and ruleset version baseline, its empty Worker route list and shared tunnel ingress version. No class route, DNS record or TLS setting was created or updated.

## Resume and discharge

1. Registrar adopts the scoped goal and handoff through the existing registration workflow, derives the COSV and files the canonical Registry and shard readback. Confirm the TLS setting scope and return the eligible execution route to CODEX or a Cloudflare-capable lane.
2. Re-read the canonical Registry and handoff, then refresh existing DNS, route, rules, SSL, tunnel and successful origin baselines. Reuse or add proxied records only for the six named classes. Stage the already-proxied MyKV host first with the common Worker; test it before adding the other hosts. Retain the existing DNS record and tunnel entry if the Worker route provides the required behavior. Stop and file the provider predicate if the needed capability is unavailable.
3. For each class, record DNS type, target, proxy state and ID; Worker route kind, pattern and ID; resolver and certificate results; the exact status and JSON of the unknown-KV GET; and presence or absence of a Location header. Verify passing through `/node/hub` and all four route shapes. Perform the unsigned MyKV POST and compare its refusal to the origin baseline. Perform .org DNS, rules, route and tunnel readback against the fresh predecessor and report the comparison.
4. File verified results on #3507. Discharge requires origin responses on the public class hostnames and an unchanged .org configuration, including the shared tunnel.

References: [Task Registration Guide](TASK_REGISTRATION_GUIDE.md) · [Workers routes](https://developers.cloudflare.com/workers/configuration/routing/) · [Origin Rules](https://developers.cloudflare.com/rules/origin-rules/) · [Configuration Rule settings](https://developers.cloudflare.com/rules/configuration-rules/settings/#ssl) · [Always Use HTTPS](https://developers.cloudflare.com/ssl/edge-certificates/additional-options/always-use-https/).
