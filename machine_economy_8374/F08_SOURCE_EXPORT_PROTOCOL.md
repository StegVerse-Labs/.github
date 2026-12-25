# F08 — source-custody and absence-test handoff (non-authorizing)

## Current standing
- Goal MACHINE-ECONOMY-CHOICE-001 remains PROPOSED. F08 is staged in #3625, not registered on main G431.
- Candidate #3636 is draft review, not a discharge or deployment. Original #3609 remains draft.
- The isolated synthetic non-payment v2 operation used the exact candidate code and actual GitHub file API; two NON_ALLOW receipts replay and stale/deduplicated acts were refused. No production ledger or payment was touched.
- Coordinator power state was not independently observed. There is no absence result.

## Source handover required from the existing source holder
Existing Muse workspace: ~/workspace/machine-economy-endpoint (issue #3600). From existing authorized GitHub/KV carriage, provide a read-only source export of the actual running version:
1. endpoint.py, public_proxy.py, x402_specimen.py, install.sh, and the source-only transitive modules/manifest needed for those files. No live config, key files, environment dumps, tokens, private receipt contents, sealed SKAP material or signer credentials.
2. Record exact SHA-256 and byte size for each source file, active service source path/immutable build revision and observed date. Verify byte equality at the receiving surface; secret-scan allowlisted files before carriage. Do not replace a live source identity with an older specimen. Current issue #3600 filed endpoint digest prefix is 37290ec0; the recovered historical sandbox endpoint is 6361910e... and is explicitly NOT that source.
3. Retain source bytes and manifest in existing authorized GitHub/KV custody, linked to #3600. A source copy is not authority, migration, or operation.
4. Use one approved offer to derive both discovery spellings, both payment-required envelopes, the actual ingress recipient check, and OpenAPI/llms quote metadata. Do not silently activate a flat fee: verified facilitator mode or realized-cost upper bound plus margin is required. No payment/listing submission.

## Registration reconciliation
#3625 rides on #3622 and superseded #3621 (#3629 is the replacement). The staged G432 omits the current main row SITE-RECHECK-CLAIM-COSV-REMEDIATION-001. Never merge that omission. Coordination must rederive the batch on the current registry tip, preserve all prior rows, and validate exact head; or authorize an F08-only registration and exclude F08 from the batch. The independently rederived F08 record, vector, index shard and scope seal are byte-identical to the staged four files. A one-row plan produced G432 / 229 tasks on the pinned G431 aggregate and engine inputs; it is not a full-checkout CI result and mints no authority.

## F08 absence gate
Require the authorized non-author lane and holder-controlled nonpayment operation, approved migration of the actual legacy production receipt chain with independently retained checkpoint pins, and proof of a coordinator VM power-off interval from its existing authoritative infrastructure record. Schedule the test only after readiness and with the source holder's approved continuity/restore procedure. During that same evidenced interval, invoke a specifically admitted non-payment act on the actual alternate operational surface and read back the committed receipt independently. Reject replay-only read, synthetic ledger, HTTP 402, tunnel disconnection, and a coordinator assertion as discharge evidence. Never perform signing, settlement, transfers, refunds or listing submissions in this test.
