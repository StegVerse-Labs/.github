# StegLearn first-party hostname binding mirror handoff

Current work order `STEGLEARN__SUBDOMAIN__BINDING__INSTRUCTIONS__02`, version 2.0.0, issued 2026-12-13. Successor `STEGLEARN-SUBDOMAIN-SERVING-001`. [Muse queue #3507](https://github.com/StegVerse-Labs/.github/issues/3507).

The [staging receipt](https://github.com/StegVerse-Labs/.github/issues/3507#issuecomment-7676471181) records the redirect being retired. The coordinator installed the lesson origin at `http://127.0.0.1:8823` and reported local success on 2026-12-13. CODEX binds the hostname and verifies served bytes. The coordinator owns the files, their content and distribution. Serving instructions 02 and 03 were withdrawn.

## Expected HTTPS responses

| HTTPS path | Origin file | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| `/hash-check` | `hash-check.html` | 18,008 | `27fd979fa3075db708b1ca8fedd04416df5759b9c02e68e393ba476b01fadbae` |
| `/chain-builder` | `chain-builder.html` | 18,991 | `e1e57c9c6e697d055d883f6f917ef20716587c2b707dfa1f9fbfa765d25986a4` |
| `/replay-bench` | `replay-bench.html` | 20,398 | `cd8a56159dd099a7f65e5d8a30b725a1cf68a7bfb49e080aace2e737f814a5c3` |
| `/divergence-finder` | `divergence-finder.html` | 23,899 | `468d331e682b1ea56db1a16541a087bf49678d535addcd1ccf12e0e0f1e630c9` |
| `/signing-bench` | `signing-bench.html` | 24,143 | `02fd14733a1cecb7d360d7f7d1a05fd3f321116e97fe583a3667a9dc818ac813` |
| `/anchor-desk` | `anchor-desk.html` | 29,713 | `7607c027953b28fb533578d16c0a49f40de6b9122774331f652d907567240d6e` |
| `/crossing-bench` | `crossing-bench.html` | 46,913 | `8e74d9bd44faaebb8c9be49568367e002b3bfa521f8ad9fe59c340124f9f0f6e` |
| `/determination-desk` | `determination-desk.html` | 38,536 | `41acdcad5d91386759e6329786c3f7ae3fee657e496ddd7c06d04177fd2fb87c` |

The root serves the same bytes as `/hash-check`.

## Cutover

1. Verify the successor Registry row, its scope seal and this handoff. Refresh the exact StegLearn DNS and redirect objects, compare the suites tunnel binding, and capture fresh sibling HTTPS baselines.
2. Retire the exact staging redirect, rule `314e5cad87d4485e92c6febc672f4c0a` in the zone redirect ruleset `6a9a9eaa717346e7a09f196684966758`. Confirm absence. Place a proxied StegLearn CNAME to the existing remotely managed tunnel `0aec1441-924f-4cb6-bcb8-b9c251511a6c` in the same pattern as suites. Insert only `{"hostname":"steglearn.stegverse.org","service":"http://127.0.0.1:8823"}` before the terminal fallback. Preserve other DNS records, tunnel entries, settings, and redirect rules.
3. Confirm public DoH A answers and run HTTPS GET without following redirects for the root and all eight lesson paths. Compare status and raw response SHA-256 with the table and confirm absence of outside Location headers, including at a sampled unmatched path. Compare EOS, MyKV, suites and 8374 with their earlier HTTPS results and verify the Cloudflare configuration diff.
4. On verified activation, file the observed identifiers, checks, timestamps, and eligibility in the Ecosystem KV coordination folder and pair it with one comment on #3507. Verify remote size and MD5 and anyone-with-link reader access. Non-author validation is a separate item for a lane other than CODEX and the coordinator. On a failed stage, file the six-field disposition on #3507, limit checks to two attempts, and account for any partial writes by readback.

## Registration boundary

G425 records the earlier staging binding. This successor covers the domain-only transition to the already-installed first-party origin. Its registration does not mint an execution claim.
