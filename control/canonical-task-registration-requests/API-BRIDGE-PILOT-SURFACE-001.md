CANONICAL TASK REGISTRATION REQUEST
authority: NONE_REGISTRATION_ONLY — this request proposes a registry row; the transition (row, generation, coordination state) is derived by the registry maintainer's act and is not effected by this filing.

task_id: API-BRIDGE-PILOT-SURFACE-001
repository: StegVerse-Labs/kv-workspace-app
issue: StegVerse-Labs/kv-workspace-app#25 (build issue; Copilot assigned; WIP PR #26 verified by readback at filing)
scope_digest: sha256:3f3c0682df0205f8eb6a3d9dadc84aee9f71303eadba73bba0a78d57842c0751
sealed_scope (canonical JSON, sorted keys, separators (',',':'), raw UTF-8 — the digest above is computed over exactly this object):
{
  "task_id": "API-BRIDGE-PILOT-SURFACE-001",
  "repository": "StegVerse-Labs/kv-workspace-app",
  "issue": 25,
  "scope": "The API Bridge pilot surface in EOS: a settings page carrying every fillable field for setup, then locked (Installer: ProjectID, NodeID; Customer: Client, NodeID; Lane Selection; Envelope established in Stegs from the customer's starting funding). Installer reviews all customer receipt chains anchored and interlaced to the Installer Anchor Chain; customer reviews only their own chain. Lane Selection carries all forked segment information to and from the Lane with Steg cost information; the EOS lane (local weighted models) is the default. Pricing derivation is live, never static: the average lane cost reflects current lane costs as they change; a monthly prepay is charged at the stated rate at the time of prepay, which governs the prepaid period; the Bridge aggregates usage over a singular API across customers when determining pricing; per-customer accounting reconciles usage paid against usage consumed. Discharge includes the providers' volume pricing terms determined from their own published terms as a sourced table."
}

summary: The API Bridge pilot surface in EOS, per the principal's specification of 2026-12-30: settings-lock setup (Installer/Customer/Lane Selection/Envelope), installer and customer review scopes over chains anchored and interlaced to the Installer Anchor Chain, the EOS lane on local weighted models as default, the envelope established in Stegs from the customer's starting funding, and the live pricing derivation (never static; stated rate at prepay governs the period; aggregation over a singular API; paid-vs-consumed reconciliation), with the providers' volume pricing terms as a required predecessor determination inside the discharge.
