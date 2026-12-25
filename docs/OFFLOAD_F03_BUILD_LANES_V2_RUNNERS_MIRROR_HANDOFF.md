# OFFLOAD F03 · Build Lanes v2 runners

## Home and current grade

Designated runners home: `StegVerse-Labs/.github`, under `build-lanes-v2/`.
This repository is the coordination and source-carriage target for this work;
this designation does not claim that the runner tree has been carried or
operated. The original `~/workspace/build-lanes-v2` tree is not present in this
checkout, so `runner.py`, the eight provider lane configurations, `entry/`, and
`self-checks/` cannot be verified or moved here from this branch.

The function remains **not built and not discharged**. This PR records the home
and acceptance boundary only. No live cycle has been run or numbered, and no
evidence of operation with the coordinator VM down is available. The
coordinator-workspace dependency therefore remains.

## Operating boundary

The target uses repository state and GitHub/KV receipts, with lane-seat
crossings performed on GitHub surfaces. State is reconstructed from the
coordination record at read time; a heartbeat is observation only. There is no
wall-clock polling runtime, standing server, or external machine in this
design. A cycle counts only when its numbered close is filed to the
coordination record.

Custody material, including the warrant key and SKAP sealed material, must not
enter this repository, a workflow, or a secret store created for this work.
No personal information is part of the runner or its receipts. No workflow or
secret was added by this change.

## Remaining acceptance evidence

- Carry and review the actual runner tree and its eight lane configurations in
  this repository; preserve its self-checks and verify they contain no custody
  material or personal information.
- Establish an event/state-transition based GitHub/KV operation with no
  coordinator-host dependency and no timer-based polling.
- Record a numbered, lane-seat cycle close for each configuration, including
  its GitHub execution evidence and a coordination-record reference.
- Verify at least one live operation while the coordinator VM is verifiably
  down on a surface controlled by the principal. Source carriage, dry
  self-checks, or this document alone do not meet that predicate.

Until those artifacts exist, report F03 as **picked up**, not built or
discharged.
