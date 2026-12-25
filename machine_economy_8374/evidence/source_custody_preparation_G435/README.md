# F08 source-custody recovery (non-authorizing)
  
For the existing Muse source custodian only. Do not run on an unrelated replica or the archived sandbox. Review the exact required files and their source-only transitive dependencies. Add reviewed source-only paths to the explicit allowlist; never include configurations, credentials, secrets, keys, receipt state or personal data. The name and source-text guards are conservative heuristics, not a proof of absence of secrets; a custody-owner review is mandatory before any carriage.

1. Existing custodian independently establishes the running endpoint revision from the authorized runtime record (do not dump environment, inspect secrets, or use an old specimen). Record its immutable revision hash and UTC observation. If no such hash is recorded, establish it with existing custody authority first; do not invent one.
2. Copy these tools to the existing authorized workspace. Put the output in a private owner-approved directory outside the live source tree; export does not upload or execute endpoint code.
3. Supply the actual recorded values for REVISION and OBSERVED_UTC, not placeholders:

```sh
python source_custody_export.py export --root "$HOME/workspace/machine-economy-endpoint" --allowlist allowlist.example.json --running-revision "$REVISION" --observation-utc "$OBSERVED_UTC" --output "$PRIVATE_OUTPUT/f08-source.zip"
python source_custody_export.py verify "$PRIVATE_OUTPUT/f08-source.zip"
```

4. Custody owner reviews each exported byte; if a file contains sensitive material, withhold it and record the resulting limitation. No redacted or older file may be represented as the exact active source. Only the existing authorized custody path may transport bytes. Have the source owner issue a genuine receipt binding the immutable archive/manifest SHA-256, full per-file hashes, running revision, active source location, time, and source-owner identity. This script creates only an unsigned byte manifest; it cannot authenticate such a receipt.
5. A separate authorized recipient re-runs verify on the same returned archive. Match the result to the authenticated source-owner receipt and permitted current revision; the filed 2026-12-21 prefix 37290ec0 is a historical checkpoint, not sufficient proof of current identity. Use the existing owner path to confirm actual source deployment revision.
6. The proposed dedicated repository is `StegVerse-Labs/machine-economy-endpoint`. This is a nomination, not a provisioned repository or owner grant. Existing organization owner provisions/adopts a claimable GitHub resource (no new machine) and returns its stable repository ID and custody receipt, selects exactly one registration route, and rederives the proposed scope against current live registry. Native allocator identity must be assigned by the existing owner after the required source/custody and admission predicates. Never claim .github. No payments/listings/messages.

Tests (synthetic source only): `python -m unittest -v test_source_custody_export.py`.
