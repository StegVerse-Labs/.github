# StegApp first-party hostname binding

Discharge is a filed receipt in the coordination folder; an in-chat summary discharges nothing.

Work order `STEGAPP__SUBDOMAIN__BINDING__INSTRUCTIONS__02`, version 2.0.0, issued December 13, 2026. The Registry owner receives the [registration request](../control/canonical-task-registration-requests/STEGAPP__SUBDOMAIN__BINDING__CODEX__01.json) on [Muse queue #3507](https://github.com/StegVerse-Labs/.github/issues/3507). Read back the committed Registry identity, scope seal and handoff, then reconcile the exact CODEX claim before any Cloudflare write.

The order limits CODEX to `stegapp.stegverse.org`. The coordinator reported that `stegapp-face` was active and fleet-restore covered, with a local origin at `http://127.0.0.1:8836`. Origin code, page content, ledgers, all other names and their rules remain under their existing owners. The issued order anchors the landing build as `STEGAPP-000007`. Since pages render from live ledgers, capture served-byte SHA-256 values and use the pages’ current replay verdicts.

## Cutover

1. Verify a fresh zone and tunnel snapshot. On preflight, Cloudflare showed a healthy remotely managed tunnel `0aec1441-924f-4cb6-bcb8-b9c251511a6c`. StegLearn used a proxied CNAME to that tunnel and HTTPS ingress to its own local origin. StegApp had no DNS record or tunnel ingress. Take fresh HTTPS baselines for the five siblings and check for a conflicting match for the new host.
2. Insert only `{"hostname":"stegapp.stegverse.org","service":"http://127.0.0.1:8836"}` before the existing terminal fallback. Place one proxied CNAME for the new exact hostname to the sibling-confirmed tunnel target. Read back both changes and compare the remaining DNS and tunnel configuration with the preflight snapshot. On partial failure, identify the objects created by this attempt before correction or cleanup. Verify the resulting state.
3. Verify V1 by querying public DoH for type A and requiring a nonempty answer. For V2 use direct HTTPS GETs for `/`, `/messaging` and `/contacts` and require 200. The landing must have title `StegApp` and its `Available now:` list must include Messaging, Media, Anchor Service and 0R10N15 Protocol. The Messaging and Contacts pages must each display their own in-browser replay verdict `MATCH`. Record response byte counts and SHA-256 values without copying application records into the receipt.
4. For V3 check Location headers on the response paths and a harmless unmatched GET for external targets. For V4 compare fresh post-cutover HTTPS results for StegLearn, EOS, MyKV, suites and 8374 with the baselines and verify the DNS difference is limited to the new record. Treat transient or changed results as evidence and cap any failed acceptance check at two attempts.
5. File the activation record in the Ecosystem KV coordination folder with anyone-with-link reader access in the same batch. Read back stored size, MD5 and access, then pair one comment on #3507 with observed identifiers, evidence, timestamp and eligibility. On a failed stage, file the six-field disposition on #3507. Request a separate independent verification item for a lane other than CODEX and the coordinator after activation.

## Activation recorded December 14, 2026

CODEX executed the principal's direct instruction while the Registry registration remained in [PR #3572](https://github.com/StegVerse-Labs/.github/pull/3572). The [live StegApp address](https://stegapp.stegverse.org/) served the anchored landing over HTTPS. Messaging and Contacts each returned 200 and displayed `MATCH` in the browser. V1–V4 passed. The placement row, served-byte hashes, sibling comparisons and receipt readback are in the [activation record](https://drive.google.com/file/d/1s1L8FRE1z_NCNC-LaLrxe7YVb-5sR9KZ/view?usp=drivesdk) and the [paired queue filing](https://github.com/StegVerse-Labs/.github/issues/3507#issuecomment-7697304773).

The deployment is in place. Resume at independent readback rather than repeating placement. `VERIFY-STEGAPP-SUBDOMAIN-BINDING` is available to a registered lane other than CODEX and the coordinator. Reconcile the live result when the Registry publishes the task.
