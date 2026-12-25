# F08 — source-custody and absence-test handoff (non-authorizing)

## Current standing
- Goal MACHINE-ECONOMY-CHOICE-001 remains PROPOSED. F08 is staged in #3625 and fallback #3637, not registered on main G432. #3637 exact head 3756518ccb8747a2acc9dbf7582ffe11d09df432 has six successful CI workflows; Coordination must choose the mutually exclusive registration route.
- Candidate #3636 is draft review, corrected head d488248ea65c1f9b9246c2938ab0ebbf69329819, not a discharge or deployment. Original #3609 remains draft.
- The isolated synthetic non-payment v2 operation used the exact candidate code and actual GitHub file API; two NON_ALLOW receipts replay and stale/deduplicated acts were refused. No production ledger or payment was touched.
- Coordinator power state was not independently observed. There is no absence result.

## Source handover required from the existing source holder
Existing Muse workspace: ~/workspace/machine-economy-endpoint (issue #3600). From existing authorized GitHub/KV carriage, provide a read-only source export of the actual running version:
1. endpoint.py, public_proxy.py, x402_specimen.py, install.sh, and the source-only transitive modules/manifest needed for those files. No live config, key files, environment dumps, tokens, private receipt contents, sealed SKAP material or signer credentials.
2. Record exact SHA-256 and byte size for each source file, active service source path/immutable build revision and observed date. Verify byte equality at the receiving surface; secret-scan allowlisted files before carriage. Do not replace a live source identity with an older specimen. Current issue #3600 filed endpoint digest prefix is 37290ec0; the recovered historical sandbox endpoint is 6361910e... and is explicitly NOT that source.
3. Retain source bytes and manifest in existing authorized GitHub/KV custody, linked to #3600. A source copy is not authority, migration, or operation.
4. Use one approved offer to derive both discovery spellings, both payment-required envelopes, the actual ingress recipient check, and OpenAPI/llms quote metadata. Do not silently activate a flat fee: verified facilitator mode or realized-cost upper bound plus margin is required. No payment/listing submission.

## Registration reconciliation
#3625 rides on #3622 and superseded #3621 (#3629 is the replacement). The staged G432 omits two current-main rows: SITE-RECHECK-CLAIM-COSV-REMEDIATION-001 and SITE-SOCIAL-PRESENCE-BOOTSTRAP-REMEDIATION-001. Never merge that omission. Coordination must rederive the batch on the current registry tip, preserve all prior rows, and validate exact head; or authorize an F08-only registration and exclude F08 from the batch. The independently rederived F08 record, vector, index shard and scope seal are byte-identical to the staged four files. The F08-only G432-to-G433 one-row fallback #3637 derives 230 tasks, preserves all 229 predecessor rows, and has six successful exact-head workflows, including the native transition verifier and collision check-in. It mints no operation authority.

## F08 absence gate
Require the authorized non-author lane and holder-controlled nonpayment operation, approved migration of the actual legacy production receipt chain with independently retained checkpoint pins, and proof of a coordinator VM power-off interval from its existing authoritative infrastructure record. Schedule the test only after readiness and with the source holder's approved continuity/restore procedure. During that same evidenced interval, invoke a specifically admitted non-payment act on the actual alternate operational surface and read back the committed receipt independently. Reject replay-only read, synthetic ledger, HTTP 402, tunnel disconnection, and a coordinator assertion as discharge evidence. Never perform signing, settlement, transfers, refunds or listing submissions in this test.

## Independent archived source comparison
`evidence/source_history_recovery.json` enumerates 12 endpoint versions at the full SV-LLM/sandbox machine-economy-8374 branch history. None match the filed endpoint prefix 37290ec0. The x402_specimen.py full SHA-256 matches the filed November digest; public_proxy.py lacks an independently filed active-source digest. None establishes live custody. `evidence/verify_nonpayment_evidence.py` independently replays the isolated receipt bytes against the retained observation checkpoint without network calls, mutation or monetary operations.

## Completion-pass evidence

Exact source candidate CI run 51710342199 passed, including required verification. Registration #3637 also passed all six exact-head workflows. The residual 44-row batch was rederived on hypothetical G433 without F08, giving G434 274 rows (177 derived paths byte-verified); this is a prep artifact, not a successor PR or an original-owner admission. Independent source checkpoint readback is now `evidence/legacy_checkpoint_review.json` (1,690 entries, 442 disclosed structural problems exactly accounted, raw strict continuity not clean). The matching reference projection is not v2 migration. The existing source holder must still attest the running source bytes and approve the actual migration, native holder claim and VM-down verification. Do not operate from the synthetic ledger or treat read-only replay as F08 discharge.
