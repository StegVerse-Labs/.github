# Registry application residue mirror handoff

Goal Task ID: REGISTRY-APPLICATION-RESIDUE-001
COSV ID: 10900000110000
Canonical coordination state: PROPOSED (G395; 190 tasks, current readback).
Canonical record: data/canonical-task-records/REGISTRY-APPLICATION-RESIDUE-001.json
Operative queue: Ecosystem KV Drive 1nX-_igV79ZM-VkSBh9WdUCGpX6bxTmQz, QUEUE__WORK__REGISTRY__APPLICATION__RESIDUE__01.
Owner thread: StegVerse-Labs/.github #3477.

## P2 scoped pickup — filed/released7462723357
CODEX source claim #3477/7462643255, cycle7462625101, reader7462638653, Session Prompt2.
Native WorkerCoordinator claim/fence remain null; this is a coordination-class source proposal.
The G394 aggregate and exact shard agree. The source queue's 17-item residue is the completion contract; this pickup covers E17 only and does not close the parent.

E17 instructs the originator to remove the CODEX machine instruction ESCROW__CLOUDFLARE__HOSTNAME__CODEX__01.json from control/canonical-task-registration-requests because it is not a registration request and its hostname-add work was already discharged. Continue existing CODEX PR3493 and retain the instruction bytes at docs/instructions/ESCROW__CLOUDFLARE__HOSTNAME__CODEX__01.json. Do not execute the archived instruction.

## Pre-change evidence
Main c1444084bf5a8acf6b82064773bb70c4ac1d2b78.
Instruction blob407f187e8158f9ced1cd76074bb5b17530923c9a; exact JSON has kind=cloudflare_tunnel_public_hostname_add, not a registration schema.
Source queue6146B/SHA256ffe0bfd03104c6b11a16b5648b2fe8a5616bda2b444f299c45cce694e3af4bef.
Original escrow discharge #3477/7370242750 and PR3493's source handoff remain historical evidence, not a new runtime result.
Original PR3493 head85277f8261047ce361aad4ee1e5c5b1c1891354a.

## Required validation
The archived instruction is byte-identical and keeps the same Git blob ID; the active intake path is absent.
All current-main paths outside the explicit move and own documentation survive with identical modes/blob IDs.
The complete canonical aggregate/records/vectors/seals/index paths and every other registration request remain unchanged.
No registration plan/apply is executed on the instruction. It is outside that input type by construction.
Maintain README and this handoff. Report source checks and exact CI separately; an open PR is not a merged intake repair or a terminal task consequence.

## Remaining source owners
Other16 residue items retain their originating lanes, collision owners and actual admission conditions.
D16 legacy TestFlight GEN01 remains with its request originator; G388 GEN02 identity already exists. CODEX does not withdraw a foreign manifest.
D15 SKAP-HOSTNAME request's record/identity/scope mismatch requires original-originator correction and resealing under the native contract; no copied credential-placement record is accepted as the hostname scope.
No reparenting, replacement identity, scope change, reserved act, runtime action or user relay is introduced.

## Counters and closure
Lane cumulative SESSION and this Goal's cumulative prompt total remain UNRECONCILED; two qualifying prompts for this Goal are observed in this conversation (Session Prompts2 and3). Do not reset cumulative lineage or borrow the capped parent budget.
Claim is released only by an actual filed result with its literal anchor.
Native state stays PROPOSED until its actual governed transition changes it.
Manual Work: None.

## Source result — 2026-12-06
The E17 relocation is implemented on existing PR3493, source commit c2c41b5fd3598392dce165d01ff0a752dea3684d, after merging the then-current main c1444084bf5a8acf6b82064773bb70c4ac1d2b78 into the existing own branch. The original escrow handoff is retained.
The instruction keeps blob407f187e8158f9ced1cd76074bb5b17530923c9a at its archival path and is absent from active request intake.
Complete base/candidate trees were compared without truncation: all 796 canonical aggregate/shard/vector/seal/index paths and all 107 other intake paths keep their exact modes and blob IDs. Only the explicit move and own README/handoff additions differ.
Machine-readable evidence: evidence/registry-application-residue-20261206/e17-source-conservation.json.
This is branch source evidence. Default-main cleanup, peer acceptance and final exact-head CI are separate observations; none is inferred from the tree check. No registration, canonical consequence or runtime action was executed.
The existing source-result and claim-release comments on #3477 carry the actual receipt IDs; do not infer a release from expiry or a predicted comment number.

## P3 CI continuation — current truth
OPEN7465567436, READER7465567686, sourceclaim7465567902; SessionPrompt3. G395 row/shard agree, PROPOSED/COSV10900000110000.
Coordination S490 source acceptance7463024286 is consumed at its stated bounds: verdict3697B/SHA2569870f2e4d3e97608c7f69775fe58fc9ed2190f3eec524ee3653db881ed7d1ea4.
Old3fbde0ec ratchet47686627561/job146199507285 failed TEST_SET_MANIFEST_STALE; required-verification146202052328 failed. Prior pending status is superseded.
Current main831fab3826c14b3c41168d5628a947b840301d77 already includes the generated manifest repair from PR3503 merge2d78fc118156bd3de5fe91635396f13ad27b01d1. This continuation brings that main into existingPR3493, retaining its exact generated manifest, spec, test baseline and all canonical/other intake paths; it authors no second manifest repair.
The reviewed instruction/archive/prior evidence are unchanged. Root README preserves current main plus original own additions. Current protected path count800, other intake count108. Previous G394 counts are historical.
New exact-head CI and default-main E17 readback are separate evidence. No native admission, runtime act or parent closure is inferred. Other16 residues retain their owners.
Canonical CI-failure disposition (copies cite this section): failure_code TEST_SET_MANIFEST_STALE; failed_predicate MANIFEST_IS_GENERATED_FROM_THE_SPEC_AT_THIS_HEAD at old3fbde0ec; required_evidence_or_repair consume current-main manifest and pass new exact-head CI; retry_entrypoint PR3493/test-suite-ratchet.yml; owning_existing_goal REGISTRY-APPLICATION-RESIDUE-001 E17 with existing selector owner unchanged; next_attempt refreshed PR head. No tests/baseline/exclusions weakened.
