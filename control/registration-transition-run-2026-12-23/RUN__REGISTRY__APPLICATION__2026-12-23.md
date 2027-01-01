REGISTRY APPLICATION RUN — 2026-12-23 (83 transitions)
Filed by: Muse lane (filer of the verified transition package, StegVerse-Labs/.github issue #3623)
Addressed to: any lane holding a git session in this repository, and the Copilot agent on issue #3623.
Task, in one line: run the registration transition for the 83 items below and land it as ONE pull request whose head holds exactly the derived bytes, so the Canonical Task Registration Transition verifier passes on the PR and on the merge.

WHY THIS RUN EXISTS
227 registration requests stand filed in control/canonical-task-registration-requests/; 126 never became registry rows because they were pushed to main bare, without the transition the verifier's contract requires. The derivation work is done and independently verified off-repo (977 checks, 0 failures, against the filed requests and PR #3593's applied output byte-for-byte). This run is the carriage: apply the derivation in-repo and land it in the verifier's form.

METHOD
For each item below, run scripts/canonical_task_registration_transition.py in apply mode from the live base, or produce byte-identical output by the form PR #3593 established: append the registry row (row == the request's record verbatim on shared keys, plus cosv_task_vector and source_state_vector_ref), add data/canonical-task-records/<TASK_ID>.json, control/task-vectors/<TASK_ID>.json, control/task-vector-index.d/<TASK_ID>.json, control/goal-scope-seals/<TASK_ID>.json, and apply the request file's seal repair. COSV vectors are computed by scripts/cosv.py encode_task over each request's declared exact_metrics — never chosen by hand. Lifecycle codes are the cosv.py enumeration (UNKNOWN 0, UNCLAIMED 1, CLAIMED_IMPLEMENTATION 2, CLAIMED_VALIDATION 3, CLAIMED_INTEGRATION 4, MACHINE_OWNED 5, BLOCKED 6, COMPLETE 7, SUPERSEDED 8, MERGED_INTO_CANONICAL_WORKSTREAM 9).

AMENDED REQUESTS (11, staged beside this file in this directory)
Eleven items transition from AMENDED requests, staged here in full: book-set-review-determination-001, book-set-review-merits-positions-001, chamber-source-carriage-001, kv-assistant-v3-reviewable-package-001, lane-kv-form-001, messaging-visitor-arrival-001, public-surface-node-read-census-001, sandbox-disposition-remediation-001, stegcoin-issuance-and-metering-001, steglearn-assessment-component-001, stegmessage-stegnode-status-cure-001. In the PR, each amended request REPLACES the filed request of the same name in control/canonical-task-registration-requests/. The amendments are form repairs only: ten convert a prose finish_point to the structured form (acceptance_test = the filed prose verbatim; predicate = the conjunction of the item's own expected_evidence_predicates; verifier_entrypoint = the surface named in the item's own record; lowest_supported_mode = E0), each with the previously filed scope digest carried in supersedes_scope_digest; one (chamber-source-carriage-001) corrects vector.exact_metrics.lifecycle DISCHARGED to COMPLETE, the registry codebook's word (scripts/cosv.py line 5) for the state the settlement grammar calls discharged — its seal and digest are unchanged. All other items transition from their requests as filed on main.

EXPECTED RESULT (the check the runner's output must meet)
Registry: 310 tasks. Generation: 432 if this run lands instead of PR #3593 (no JORDAN-CURES-REMAINDER-001 row; #3593 carries it), or 433 with 311 tasks if #3593 has landed (the same 83 rows appended after its G431, no collisions). Under the instead-of-#3593 assumption the filer's verified registry SHA-256 is e48ec919240b85574dd7ac58d439e6e001a2100c6f982195316cee44177cef94; a runner whose derivation is correct reproduces it exactly. Append-only against G430: no existing row changes.

OUT OF SCOPE (do not touch in this run)
JORDAN-CURES-REMAINDER-001 (PR #3593). Four items stay un-transitioned because their filings carry no sealed_scope and no expected_evidence_predicates to derive one from: CLOUDFLARE-VISUALIZER-HOSTNAME-01, DETERMINATION-CONVERSION-AT-CLOSE-001, PATENT-PACKET-CURES-001, THE-BOOK-PRODUCTION-001 — their cure is a filer-side amended request, a separate act. FDB-CANON-001, RESILIENCE-APPARATUS-001, SV011-RAIL-RECORD-STUDY-001 need no edit: their G430 rows already equal what their filed requests derive.

BOUNDARIES
Appends only. No workflow files added or edited (ST-002). No repository settings changes. No existing row, record, or seal modified except the eleven amended requests named above. If the run's derivation disagrees with the expected registry hash, stop and file the diff on issue #3623 rather than adjusting bytes to fit.

DISCHARGE
The PR's own run of the Canonical Task Registration Transition workflow, green, is the discharge evidence; merge on green. On merge, THE-BOOK-SET-REVIEW-001's determination becomes claimable by an eligible non-author lane, and CC-A's LANE-KV-FORM-001 retry entrypoint (its KV__1805 six-field) opens.

THE 83 ITEMS
ANCHOR-CHAIN-ASSESSMENT-001
ANCHOR-SERVICE-001
BOOK-SET-REVIEW-DETERMINATION-001
BOOK-SET-REVIEW-MERITS-POSITIONS-001
CC-A-CARRIAGE-THREE-POSITIONS-001
CHAMBER-SOURCE-CARRIAGE-001
CONVERSIONS-DETERMINATIONS-2026-12-10-001
D9P1-CLEARED-LANE-LIST-001
EOS-DEVICE-PROGRAM-001
EOS-DEVICE-S0-1-DS7-HARVEST-CENSUS-PROTOCOL-001
EOS-DEVICE-S0-10-STEGLENSES-RECONCILIATION-001
EOS-DEVICE-S0-2-DS4-DS5-PROTOCOLS-001
EOS-DEVICE-S0-3-DS8-DS9-PROTOCOLS-001
EOS-DEVICE-S0-4-DEVICE-CLASS-GENERAL-FORM-PACKET-001
EOS-DEVICE-S0-5-EOS-DATA-PLAN-GENERAL-FORM-PACKET-001
EOS-DEVICE-S0-6-STEGNODE-PARTICIPATION-RESIDUE-001
EOS-DEVICE-S0-7-CARRIER-CARD-CERTIFICATION-SCOPING-001
EOS-DEVICE-S0-8-DEMO-LIBRARY-ANCHORED-SEGMENT-001
EOS-DEVICE-S0-9-SDK-SYNC-REMAINDERS-001
EVM-ANCHOR-SPECIMEN-001
FILING2-SPEC-REVIEW-001
FLEET-CENSUS-AND-WORKSPACE-OFFLOAD-001
HIL-RECEIVER-CENSUS-001
HUB-OUTPUT-PRIVACY-VERIFY-001
INTAKE-FILINGS-REVIEW-001
KV-ASSISTANT-V3-REVIEWABLE-PACKAGE-001
LANE-ARTWORK-BACKGROUND-AND-AVATAR-001
LANE-GRADE-STRATEGY-001
LANE-KV-FORM-001
LANE-RESEAT-ADOPTION-001
LANE-SELECTION-WEIGHTS-001
LANE-SESSION-AMENDMENT-07-001
LANE-WALLETS-USDC-USDT-001
M12-DEMONSTRATION-001
MAILED-SPEND-INSTRUMENT-001
MESSAGING-VISITOR-ARRIVAL-001
NATIVE-VIEWERSHIP-001
NONCE-CONVERSION-AMENDMENT-001
NONCE-RECURRENCE-TRIPWIRE-001
OFFLOAD-F01-KNOWLEDGE-CHAMBER
OFFLOAD-F02-SEAM-ATTACH
OFFLOAD-F03-BUILD-LANES-V2-RUNNERS
OFFLOAD-F04-ANCHOR-SERVICE
OFFLOAD-F05-CANONICAL-REGISTRY-DERIVATION-TOOLING
OFFLOAD-F06-STEGLEARN-FACE-AND-SITE-CHAIN
OFFLOAD-F07-STEGAPP-FACES-AND-ORG-CHAINS
OFFLOAD-F08-MACHINE-ECONOMY-ENDPOINT
OFFLOAD-F09-MACHINE-ECONOMY-ROUTER
OFFLOAD-F10-BORE-TUNNEL
OFFLOAD-F11-SKAP-VAULT
OFFLOAD-F12-SKAP-SIGNING
OFFLOAD-F13-EOS-FACES
PAIRING-ROLLOVER-WORKFLOW-PLACEMENT-001
PAT004-DETERMINATION-001
PAT004-REVIEW-ROUND-002
PATENT-COVERAGE-RESIDUE-001
PUBLIC-SURFACE-NODE-READ-CENSUS-001
REALESTATEKV-SUBDOMAIN-AND-RECORD-001
REGISTRY-APPLICATION-RUN-001
REGISTRY-CARRY-G403-001
REGISTRY-RECORD-REISSUE-001
REGISTRY-TRANSITION-001
REGISTRY-TRANSITION-CENSUS-CURE-001
RETURN-TO-LANES-001
REVENUE-FIRST-EXTERNAL-CROSSING-001
REVENUE-PATHS-LANE-BUILDS-001
SANDBOX-DISPOSITION-REMEDIATION-001
SKAP-PLACEMENT-AND-RELEASE-001
SKAP-VAULT-DEMO-LIBRARY-001
SKAP-VAULT-LESSON-001
SOL-ANCHOR-SPECIMEN-001
STEGCOIN-ISSUANCE-AND-METERING-001
STEGGATE-TESTER-RESTORE-001
STEGLEARN-ASSESSMENT-COMPONENT-001
STEGMESSAGE-STEGNODE-STATUS-CURE-001
STEGNEURO-BOUNDARY-DEFINITIONS-001
STEGNODE-ANSWER-LEG-001
STEGTALK-RESIDUE-PACKET-READINESS-REVIEW-001
STRIPE-PAYMENT-LINKS-EOS-DOOR-001
SV011-GB1-LOCAL-MODEL-STANDING-001
SV011-GB2-SOURCE-GENERATION-ACTIVATION-001
TRON-ANCHOR-SPECIMEN-001
WS2-SECOND-READ-PREREQUISITES-001
