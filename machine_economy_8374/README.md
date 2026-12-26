# 8374 receipt record — F08 remediation candidate

Scope: source candidate descending from PR #3609 head
`5888b3b5c8adbbfd7af51b8832d5be65b6e8ef12`. No production ledger or
endpoint migration, authorization, payment, listing submission, operation
with coordinator absent, or canonical admission is asserted.

## Replay (Python 3.10+, standard library only)

From repository root:

```sh
python -m unittest discover -s tests -p 'test_machine_economy_8374*.py' -v
```

The offline captured unpaid challenge fixture is dated 2026-12-24 CST.
It is historical evidence only; its quote is expired and cannot authorize
a payment. Example payment responses in the fixture are schema examples,
not observed settlements.

## Record / conditional update

The v2 receipt API requires an independently retained, authenticated
Checkpoint (ledger identity, count, head, Git blob SHA, immutable revision,
and source reference) plus a ConditionalStore. The caller must obtain
that pin from an existing authorized standing record, not from the file
under inspection. The returned successor pin must be independently
retained and authenticated before it becomes a new standing checkpoint.
No local path or implicit genesis exists. A separately authorized fresh
GenesisPermit is needed for empty genesis. Legacy migration requires
a verified source export, exact checkpoint, and deterministic mapping
attestation; this code binds that identity but does not migrate data or
verify the authority behind it.

GitHubContentsStore accepts an authenticated transport from the existing
lane and uses a per-file expected blob SHA. A concurrent stale writer is
refused; an ambiguous write is not retried automatically. Reconcile the
committed revision and act ID before reattempting. Raw request text,
credentials, and free-form reason text are never retained. Stable act IDs
must be bound to holder-authorized acts by the caller, not minted by this
ledger. Dispositions are assertions, not holder authentication or payment
settlement.

## Discovery and payment required (pure projections)

Both manifest spellings use one function; the free router catalog is
separately typed and not advertised as a payable resource. The authenticated
offer is the sole recipient authority; each challenge version must preserve
exactly the approved option set and the same current total. Run the same
recipient guard on payment ingress before verifying or presenting any
authorization. Do not deploy a projection-only fix without that guard.
OpenAPI advertises a quote required, not fixed price. The existing governance
fees remain 500 and 15000 micro-USDC; settlement charge is separate until
a mode/cost-backed flat total is admitted. A receipt-only facilitator price
of 1500 micro-USDC requires verified operating-mode evidence; self-relayer
requires measured upper realized cost plus positive margin, not a gas quote.
Full-evaluation requires separate determination.

## Release gates (not met by these tests)

Exact current live endpoint + proxy source custody, independently authenticated
offer/recipient authority, current mode and cost evidence, governed integration
and exact-head CI, approved legacy migration with independently retained pins,
holder-controlled operation, and F08 absence test with the coordinator VM
verifiably down. Do not close #3600 on a code-only or read-only result. No
new resident server or poller.

## Independent follow-up evidence (proof branch; no operational authority)

- `F08_SOURCE_EXPORT_PROTOCOL.md`: required exact live source, current registration reconciliation, and holder-controlled absence test.
- `evidence/source_history_recovery.json`: full archived operation branch history and documented non-match to the filed live endpoint digest.
- `evidence/nonpayment_operation_test.jsonl` and `evidence/nonpayment_operation_attestation.json`: actual isolated GitHub receipt operation, not production settlement.
- `evidence/verify_nonpayment_evidence.py`: independently recompute count, canonical receipts, chain, and blob against the retained attestation. Run offline from this component: `python evidence/verify_nonpayment_evidence.py evidence/nonpayment_operation_test.jsonl evidence/nonpayment_operation_attestation.json`. Mutation, truncation, and trailing extra bytes refused; this does not rerun attested negative acts or establish VM-down evidence.
- `evidence/f08_gate_reconciliation.json`: final registration, source and absence gate dispositions for this follow-up.

The proof branch is not the production source candidate PR, active registry, or a merge authorization.

### Green exact-head CI and legacy checkpoint recheck

Source #3636 run 51710342199 completed success at `d488248ea65c1f9b9246c2938ab0ebbf69329819` with baseline integrity pass and no new ratchet findings; this does not mean every historical baseline test passed. #3637 six exact-head checks also pass. `evidence/f08_residual_batch_projection.json` is the locally verified hypothetical G433-to-G434 continuation (44 residual requests, explicitly excludes F08); it does not land any rows. `evidence/legacy_checkpoint_review.json` includes the live 1,690-entry source export pin and structural accounting with 442 exact declarations, not an authorized v2 migration. Run `python evidence/verify_legacy_checkpoint.py <export.ndjson> <manifest_before.json> <manifest_after.json>` on separately fetched read-only exact bytes to verify the seal. Raw export is not filed here because it can carry authorization evidence; the verification result is content-addressed. No coordinator-off operation or payment is asserted.

### Operational discharge assessment

`evidence/f08_operational_discharge_assessment_20261224.json` is the exact-tip fail-closed certification review. It certifies only the evidence classification and records `NON_ALLOW` for actual F08 discharge; neither CI nor synthetic conditional append is a production operation or owner admission. The required source-holder and absence-test steps remain in `F08_SOURCE_EXPORT_PROTOCOL.md`.


### F08 native allocator binding reconciliation — 2026-12-25

Read the [machine-readable reconciliation](https://github.com/StegVerse-Labs/.github/blob/chatgpt/f08-nonpayment-proof-20261224/machine_economy_8374/evidence/f08_allocator_binding_reconciliation_G435.json). Registration-only PR [#3637](https://github.com/StegVerse-Labs/.github/pull/3637) now corrects the PROPOSED ingress transition at `c09c2d98e546ba998ca5bd31cd4aff5ab422d699`, native plan/apply/verify ALLOW, original sealed scope unchanged; main G435 has no F08 row. Competing #3639 remains mutually exclusive. Native Organization validator rejects `.github` as nonclaimable; no F08 native task projection or claimable endpoint source home established. Native ledger readback at `919687d55ddebe48761e5b0851d6afdf20609faf` verifies 534 receipts and 1,592 JSON objects scanned with zero exact F08/anticipated native-id matches. Owner must establish authenticated source custody/designate claimable existing resource, prospectively rederive scope, select one registration, issue genuine admission, then native allocator claim/fence and authorized absence operation receipt. Evidence intake contains nulls rather than invented authority. No payments, listings, messages, live operation, or certified discharge.


### F08 source-custody recovery tool and conditional home scope — 2026-12-25

Current main `2437536ca03f5e2fabce3db2485249ba9b531d06` remains G435/232 and lacks F08; existing commercial goal PROPOSED. #3637 exact `c09c2d98e546ba998ca5bd31cd4aff5ab422d699` now has six successful CI workflows; PR is unmerged, current mergeability false, competing #3639 exclusive. The 2026-11-17 owner inventory identifies historical source hashes; the 2026-11-18 build record identifies a different historical revision; neither supplies current running bytes. No source custody return emerged from GitHub/Drive/issue/mail/device readback. Native Organization ledger `f0c29aa313c89a806579abea26dd6b969e010925` replay is ALLOW, 535/535 receipts, 1,595 JSON objects scanned with zero F08 matches.

[Source-holder recovery tool and conditional scope plan](https://github.com/StegVerse-Labs/.github/tree/chatgpt/f08-nonpayment-proof-20261224/machine_economy_8374/evidence/source_custody_preparation_G435) now includes allowlisted local-only unsigned source export, byte verification, ten passing synthetic-source tests, and exact conditional native plan. The nominated dedicated home is `StegVerse-Labs/machine-economy-endpoint` (not yet provisioned or authenticated; no provider ID). It avoids .github nonclaimability and does not repurpose existing applications. Conditional G435 native plan ALLOW derives `sha256:dbbcfd7e27e92acba6978c7723b7900e2aab71d26a1c16c06cfcf59bd905fb0d` scope, same F08 identity and absence predicate; this is not canonical adoption. Source owner must use the existing approved route to return exact active source custody, repository ID, actual scope adoption, authentic ingress and allocator claim/fence. Do not treat source scan, archive byte match, conditional plan or previous CI as authority or absence operation. No live operation, payment, listing, message or discharge.


### F08 session 10 — receipt-return gate and clean handoff (2026-12-25)

[Machine-readable receipt-return gate](evidence/f08_receipt_return_gate_G435_session10.json) records fresh G435 main `2437536ca03f5e2fabce3db2485249ba9b531d06`, 232 rows, goal PROPOSED, F08 absent. Authenticated exact repository lookup for the proposed endpoint home returned 404; no owner custody/adoption return is present in the inspected surfaces. #3637 and #3639 are both reported mergeable but unmerged; their exclusivity and incorrect/unadopted resource scope remain unresolved. Do not merge either merely because GitHub says mergeable. Native Organization ledger `f0c29aa313c89a806579abea26dd6b969e010925` replay ALLOW, 535 receipts, 1,595 JSON objects inspected, no subject/native-id/repository match. Pairing history read was bounded (29 latest visible comments); full #3507 and #3480 comment retrieval unavailable.

Fresh bracketing live manifests and export verified 1,738 entries, 734 pair IDs, 3,746,856 bytes, terminal `b788126482c7e7640d7392639f0ad8701a76f241401f4a898d6512230cb18d13`, export SHA-256 `eb7e92e6d595c88c46fbd96d8695aa4b3c39a11357078f51fb75445dffd4c188`. The original 1,690-entry byte prefix is unchanged; 48 appended entries/24 pairs; all 442 pre-existing structural problems still exactly accounted by 29 cure pairs, strict raw match false. Independent checkpoint verification is NOT migration authority or a coordinator-independent operation.

Session count 10, cumulative goal count 10/20. Resume in a new session with actual authenticated source-holder custody and repository-owner adoption receipt references, not another receipt-assuming prompt. The gate specifies the seven receipt classes and exact required bindings. Conditional scope is only preparation; use actual current generation, owner-selected repository and exclusive registration to rederive scope, then genuine ingress and WorkerCoordinator identity/claim/fence, approved migration/absence window and actual nonpayment receipt with separate independent replay. No self-issued authority, payment, listing, message, production operation or certified discharge. Status NON_ALLOW until all gates are satisfied.


### F08 session 11 — existing owner protocol intake (2026-12-25)

The existing owner request `F08-SOURCE-CUSTODY-ADOPTION-G435` is filed on the original Ecosystem KV coordination surface, account stegverse@gmail.com: [REQUEST__F08__SOURCE_CUSTODY_AND_REPOSITORY_ADOPTION__G435.json](https://drive.google.com/file/d/1qvQmVM3BvY7qj3tFT1qgRk37akdV1R5n/view?usp=drivesdk). Provider metadata reports 5,875 bytes, SHA-256 `f6463676174f86d1493358c7db4e66c004616b183fc17a8bcb7522f06fb067c1`, MD5 `c74abaf5ef043c1538c93cc78c73f883`, exact parent folder `1BACg5Z-uy1PgqPqAGoqwGrycPTtmsotQ`; SHA-256 matches the local bytes. Text extraction unavailable; provider checksum verified. A byte-identical GitHub mirror and carriage evidence are in `machine_economy_8374/evidence/f08_owner_request_G435.json` and `machine_economy_8374/evidence/f08_owner_request_carriage_G435_session11.json`.

This is a non-authorizing request routed to original Muse source custodian, existing repository owner/Coordination and existing CanonicalWork/WorkerCoordinator authorities in order. It binds the exact source export commands and prior proof, selects no registration, creates no repo, confers no authority, sends no message, and performs no operation. Main still G435/232 at `2437536ca03f5e2fabce3db2485249ba9b531d06`, F08 absent; #3600 comment unchanged; new authenticated #3507/#3480 comments since 22:20Z (5/2) no F08 custody/adoption return. Native ledger ref unchanged at `f0c29aa313c89a806579abea26dd6b969e010925`; no connected source device; nominated repo still 404. Owner pickup and returned receipts not observed. No payments/listings, no self-issued authority, no discharge. Session 11 / cumulative 11 of 20; next entry must be triggered by genuine evidence references, not another receipt-assuming prompt.


### F08 session 12 — verified successor and automatic conditional handoff (2026-12-25 CST)

Current main `06160cf180b39a7ed12767e14ebf5ecdc0b9a717` remains registry G435/232, F08 absent, MACHINE-ECONOMY-CHOICE-001 PROPOSED, claim/fence null. Owner intake `F08-SOURCE-CUSTODY-ADOPTION-G435` remains byte-identical on Ecosystem KV (provider SHA-256 `f6463676174f86d1493358c7db4e66c004616b183fc17a8bcb7522f06fb067c1`); #3600 still has one old comment; authenticated recent pairing tails (#3507 seven, #3480 fifteen) and targeted Drive/issue search show no matching return. Nominated repository still 404; no connected source-holder device; both candidate registration PRs remain unmerged.

Fresh native Organization ledger at `f83d33a71bc28a3e3579bb6db47343d49e7e42a2` replays ALLOW, 537 receipts, all 535 preceding receipts retained identically; head `sha256:9f1df7852bd73d1ece66201c2206e7bc43fbc4062933df4b757b0a2554311d56`. All 1,601 JSON objects read with zero matching F08 subject, intake, repo, request ID or provisional native task identity. No claim or fence is inferred. See `machine_economy_8374/evidence/f08_owner_return_watch_G435_session12.json`.

The user requested fresh-session resumption upon genuine owner response. Active conditional continuation `Automation_afac2b2d51a08191b8d4903b2963c786` (“F08 Owner Receipt Continuation”) checks existing authorized surfaces hourly, fresh chat mode, quiet on no change; no standing StegVerse runtime or new infrastructure, no authorization effect. It is an external user-requested continuation check, not execution, a new canonical task, or certification. On authentic substantive return, verify exact custody/adoption, current scope, admission and independent native claim/fence, then the approved nonpayment act during independently verified coordinator absence and receipt replay. Do not shut down the coordinator, move funds or submit listings; no messages; no duplicate acts. Stop watch after certified discharge. Session 12 / goal 12 of 20; clean handoff, next active session resets session count, only actual user prompts count. Operational discharge remains NON_ALLOW.
