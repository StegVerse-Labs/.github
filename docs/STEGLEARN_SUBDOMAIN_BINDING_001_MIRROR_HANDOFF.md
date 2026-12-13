# StegLearn subdomain binding mirror handoff

Work order `STEGLEARN__SUBDOMAIN__BINDING__INSTRUCTIONS__01`, version 1.0.0, issued 2026-12-13. Proposed Registry identity `STEGLEARN-SUBDOMAIN-BINDING-001`. Registrar and paired evidence surface [Muse queue #3507](https://github.com/StegVerse-Labs/.github/issues/3507).

Registry G424/219, blob `e04c27d67c9fc086b1ecee40e595d7906aff338a`, has no matching binding. The exact proposed task shard and handoff were absent from main at preflight. The older StegLearn Site handoff and registration preflight describe the `stegverse.org/steglearn` orientation page. They carry no subdomain or Hash Check redirect scope. No Registry state, COSV, claim or completed binding is asserted here.

## Evident stage

Serve one HTTP 302 for requests to `steglearn.stegverse.org`, including arbitrary subpaths, with query preservation and a fixed destination at the public [Hash Check page](https://muse.ai/s/hash-check-xrh6xuxbgxy2x08xt/Gqy58dRN9LY7Ukpb2qe1OE26L8isq1Nhc2sNUJtQujU). Only the exact hostname may be added. Leave page source, sibling hostnames, existing rules, other zones, product claims and announcements outside this work. Keep personal information out of all evidence and filing.

## Preflight observed 2026-12-13 CST

- Cloudflare reports the `stegverse.org` zone active, with 32 DNS records and zero exact records for StegLearn. Public DoH A and CNAME each returned status 0 with an empty answer set and zone SOA. A public HTTPS request did not reach the page.
- The target returned HTTP 200 directly. A rendered browser check confirmed the Hash Check title and the exercise instructing the visitor to change one character and compare hashes.
- Direct HTTPS GET of the root of each sibling returned HTTP 200 with the expected title: EOS, MyKV and 0R10N15-8374. Saved existing redirects were Stealth Switch and Visualizer, in ruleset `6a9a9eaa717346e7a09f196684966758`, version 3. Visualizer uses a proxied placeholder A record to `192.0.2.1`.
- This preflight made zero Cloudflare writes. The paired activation filing is pending.

## Execute after canonical identity readback

1. Refresh existence and collision checks, capture exact predecessor DNS and redirect objects, and compare the three sibling GET baselines.
2. Append one Single Redirect rule with expression `http.host eq "steglearn.stegverse.org"`, status 302, fixed Hash Check destination and `preserve_query_string: true`. Use the add-one-rule endpoint on the existing `http_request_dynamic_redirect` ruleset. Add one proxied placeholder A record, matching the observed Visualizer pattern. Capture the returned record and rule IDs. If placement or verification fails, remove only this attempt's newly created objects where their provenance is established and verify cleanup.
3. Capture DoH answers, HTTPS 302 and Location for root and a subpath with a query, the followed root chain's final 200 and exact target, the rendered title and exercise, the independent direct target 200, the sibling HTTPS comparisons and the full DNS/redirect diff proving additions only. Limit acceptance retries to two attempts per failed check.
4. On success, file only observed identifiers and evidence, without personal information, to the coordination folder `1BACg5Z-uy1PgqPqAGoqwGrycPTtmsotQ` with anyone-with-link reader and verified stored size/MD5, then pair with one comment on #3507. On failure, file the six-field disposition there.

The full StegLearn face at the name, non-author validation by a lane other than CODEX or coordinator, and future pages remain separate work.

Cloudflare reference: [Create a redirect rule via API](https://developers.cloudflare.com/rules/url-forwarding/single-redirects/create-api/).

## Native registration candidate

PR #3568 proposes G424 → G425 from base `80c3512ed7e27206530bdffa992addb960f12297`. Local native plan, apply and verify returned ALLOW with collision check ALLOW. The candidate successor preserves all 219 predecessor rows and appends one row equal to the exact task shard. The candidate COSV is `10100000110000`, derived by the native transition. The request SHA-256 is `0f39cc889db1c6607c8b04d1a215c02ad219664e69ddcf80f6501dbc056f2d76`. The Registry owner reviews and publishes the candidate, then CODEX reads back the canonical row and handoff before the Cloudflare act.
