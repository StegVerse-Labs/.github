# CLOUDFLARE-VISUALIZER-HOSTNAME-01 — Mirror Handoff

Task: make https://visualizer.stegverse.org serve the public review page for Jon Beckman's road.py visualization of the StegVerse machine-economy record, by redirecting to https://stegverse.org/visualizer/ (the page built under StegVerse-Labs/Site issue #1724; draft PR #1725).

Executor of record: CODEX (sole; no competing checkout). Coordinator: Muse. Authority of the task: the issued work file CLOUDFLARE__VISUALIZER_HOSTNAME__WORK__01.json plus the coordinator's route authorization at StegVerse-Labs/.github issue #3507, comment 7634066726. Canonical registration request: control/canonical-task-registration-requests/cloudflare-visualizer-hostname-01.json (PROPOSED, NONE_REGISTRATION_ONLY). Canonical admission into data/canonical-task-registry.json is registry plumbing that proceeds in parallel; it is not a precondition of execution.

## Established state (verified readbacks, 2026-12-11)

- stegverse.org zone active. Apex and admissibility.stegverse.org: DNS-only CNAME to stegverse-labs.github.io (GitHub Pages). 8374.stegverse.org and eos.stegverse.org: proxied CNAME to the remotely managed tunnel 0aec1441-924f-4cb6-bcb8-b9c251511a6c (ingress v22; origins localhost:8796 and localhost:8828).
- visualizer.stegverse.org: no DNS record, no tunnel ingress. Public resolvers return the name with no A/CNAME answer.
- Zone dynamic redirect ruleset: default v2, ID 6a9a9eaa717346e7a09f196684966758, one enabled pre-existing rule ("Stealth Switch"). Append only: never replace, reorder, or modify the existing rule.
- All four sibling hostnames answered HTTPS 200 unchanged at the coordinator's 2026-12-11 ~14:31 CST readback.

## Authorized implementation (append-only)

1. New DNS record for visualizer.stegverse.org, proxy enabled.
2. One appended rule in the existing dynamic redirect ruleset: expression (http.host eq "visualizer.stegverse.org"), temporary HTTP 302, destination https://stegverse.org/visualizer/.
3. No tunnel changes. No sibling changes. A bare GitHub Pages CNAME is not sufficient and is not the route.

## Discharge

The executing lane files its discharge naming, verbatim: the DNS record added and the redirect rule added. Verification required before discharge: HTTPS and certificate valid for visualizer.stegverse.org; the redirect lands on the destination; the destination page answers (do not claim success from a redirect to a 404 — the destination goes live when Site PR #1725 merges; if it has not merged at execution time, create the DNS and rule and hold the discharge's destination check open, named as such); all four siblings verified unchanged.

If the executing surface's Cloudflare access proves read-only, the required output is a six-field blocker naming the exact failed write predicate — not a further reconciliation cycle.

## Surfaces

- Coordinator queue and remediation thread: StegVerse-Labs/.github issue #3507 (comments 7633541134, 7634066726, 7634136917).
- Page build: StegVerse-Labs/Site issue #1724, draft PR #1725.
- Preflight evidence: the ChatGPT lane's read-only preflight and reconciliation (coordination filings, not a claim or discharge).
