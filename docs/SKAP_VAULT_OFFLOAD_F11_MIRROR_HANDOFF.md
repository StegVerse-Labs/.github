# OFFLOAD F11 — SKAP vault

This handoff records the custody-bounded target and the present blocker for
StegVerse-Labs/.github#3602. It is not a recovery surface, a vault-code
carriage, or evidence of operation with the coordinator VM down.

## Observed boundary

The issue reports that `skap_vault.py`, `chain.py`, `install.sh`, the vault
chain, and the sealed store are in the Muse coordinator's workspace on the
coordinator VM. The function runs there and is operated from that seat, so it
does not pass the absence test. Those source files and state are not present
in this checkout. No code or state was copied here.

SKAP is principal-custody by design. For this function, independence means the
principal's own access and recovery do not depend on the coordinator VM; it
does not mean lane operation of the vault. The superseded external-host
target is rejected: no VPS, standby Pi/NAS, or other new machine.

## Required target form

- The recovery surface is the positions standing in chamber matter
  `KV-ACCESS-RECOVERY-001`; this repository does not contain or verify that
  matter.
- Carry vault source only under the principal's custody terms. The carriage
  home must first be designated as a private repository or the principal's
  own infrastructure. No destination is designated by this handoff, and no
  public repository is proposed.
- Keep the warrant key and all SKAP sealed material out of repositories,
  workflows, and secret stores created for this work. Only source suitable
  for carriage may move; no vault state or sealed material is carried here.
- Use GitHub repositories, Pages, Actions, and the KV/participant form rather
  than an external machine: state is the query-time fold of receipts, reads
  happen at query time, and each act is a receipted crossing by its holder.
- Keep ingress unconditional; represent work as state transitions. Heartbeat
  is observation only and triggers nothing. Do not add wall-clock polling or
  a standing server where a record and a crossing suffice.
- Any app repository involved must preserve the two-workflow rule and
  face-sync. No app repository or workflow is selected by this handoff.

## Status and discharge

| Function | Status | Missing evidence |
| --- | --- | --- |
| Recovery surface | Not verified | Positions in `KV-ACCESS-RECOVERY-001` are not present in this checkout. |
| Vault source carriage | Not assigned | Principal designation of the private-repository or own-infrastructure destination; source is not present here. |
| Rebuild and operation | Not built | Custody-bounded carriage, rebuild, and operation from the designated surface. |
| Absence test | Not discharged | Replayable evidence that the coordinator VM is verifiably down while the principal independently accesses and recovers the vault from the designated surface. |

Source carriage, this filing, or a report from the coordinator is not
discharge. Do not report a later grade for any function based on another
function's evidence. Discharge requires the absence evidence on a surface the
principal controls, such as a merged PR, workflow run, published Site page, or
a lane's own close filed from its own seat.
