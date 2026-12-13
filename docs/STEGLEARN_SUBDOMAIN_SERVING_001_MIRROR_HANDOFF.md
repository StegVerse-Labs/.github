# StegLearn direct-serving mirror handoff

Work order `STEGLEARN__SUBDOMAIN__SERVING__INSTRUCTIONS__03`, issued 2026-12-13. Proposed successor `STEGLEARN-SUBDOMAIN-SERVING-001`. [Muse queue #3507](https://github.com/StegVerse-Labs/.github/issues/3507).

The [first binding receipt](https://github.com/StegVerse-Labs/.github/issues/3507#issuecomment-7676471181) preserves the earlier redirect as provenance. The direct-serving work orders an in-place cutover to eight immutable HTML files. It excludes edits to lesson content, changes to other hostnames, and distribution of lesson addresses.

## Source material

Revision 03 supersedes revision 02 and supplies eight `materials.files` entries, each with `content_base64`, `bytes`, and `sha256`. The inline handoff available to CODEX shows a truncation marker beginning inside `signing-bench.html` and resuming inside the following lesson payload. The eight-file intake has therefore not been verified. Retrieve the complete revision 03 JSON through #3507 and verify the original embedded payloads.

| HTTPS path | Embedded file | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| `/hash-check` | `hash-check.html` | 18,008 | `27fd979fa3075db708b1ca8fedd04416df5759b9c02e68e393ba476b01fadbae` |
| `/chain-builder` | `chain-builder.html` | 18,991 | `e1e57c9c6e697d055d883f6f917ef20716587c2b707dfa1f9fbfa765d25986a4` |
| `/replay-bench` | `replay-bench.html` | 20,398 | `cd8a56159dd099a7f65e5d8a30b725a1cf68a7bfb49e080aace2e737f814a5c3` |
| `/divergence-finder` | `divergence-finder.html` | 23,899 | `468d331e682b1ea56db1a16541a087bf49678d535addcd1ccf12e0e0f1e630c9` |
| `/signing-bench` | `signing-bench.html` | 24,143 | `02fd14733a1cecb7d360d7f7d1a05fd3f321116e97fe583a3667a9dc818ac813` |
| `/anchor-desk` | `anchor-desk.html` | 29,713 | `7607c027953b28fb533578d16c0a49f40de6b9122774331f652d907567240d6e` |
| `/crossing-bench` | `crossing-bench.html` | 46,913 | `8e74d9bd44faaebb8c9be49568367e002b3bfa521f8ad9fe59c340124f9f0f6e` |
| `/determination-desk` | `determination-desk.html` | 38,536 | `41acdcad5d91386759e6329786c3f7ae3fee657e496ddd7c06d04177fd2fb87c` |

The root path serves the same bytes as `/hash-check`.

## Cutover

1. Verify the canonical successor row and shard and this handoff. Parse the complete revision 03 JSON, require each of the eight exact filenames once, and strictly decode each `content_base64` into raw bytes. Verify each byte count and SHA-256 against the table before any deployment. Preserve content and verify the private-data and external-request constraints against the export. Read fresh DNS, routes, redirect and sibling baselines.
2. Deploy only the verified lesson bytes on a first-party Cloudflare serving mechanism. A dedicated Worker on the exact hostname and paths is one option. Reuse the current proxied DNS record if the target mechanism allows it. Route the root and exact eight paths to raw HTML bytes, set the HTML media type, and use a plain 404 without Location for unmatched paths. Check the serving mechanism and route first. The last observed redirect was rule `314e5cad87d4485e92c6febc672f4c0a` in zone ruleset `6a9a9eaa717346e7a09f196684966758`. Once the serving path is staged and ready, retire that exact redirect without editing other rules.
3. Make HTTPS GETs without following redirects at all nine paths. Require HTTP 200, no Location header, the expected UTF-8 HTML document, and SHA-256 of each raw response body matching the source table. Include an unknown-path probe for absence of external redirects. Confirm sibling HTTPS observations for EOS, MyKV and 8374 and compare the provider readback to the predecessor.
4. Pair the mechanism, identifiers, V1–V5 and served hashes in the Ecosystem KV coordination folder and on #3507. Record failures there with an exact retry predicate. Preserve the source hashes and the earlier redirect receipt.

## Registration boundary

G425 contains `STEGLEARN-SUBDOMAIN-BINDING-001`, limited to the first binding. Its goal does not cover the eight-page direct serving. This candidate uses that binding only as predecessor coordination context. The last verified Cloudflare baseline has the exact-host redirect, its proxied DNS record and no overlapping Worker route. No provider writes occurred during preparation.
