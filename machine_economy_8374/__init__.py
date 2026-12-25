"""Repository-carried F08 conditional record candidate; no runtime authority."""
from .ledger import (
    ReceiptError, MissingLedger, CheckpointMismatch, ConditionalConflict,
    DuplicateAct, IndeterminateWrite, Checkpoint, MigrationSource, GenesisPermit, Snapshot,
    CommitResult, ConditionalStore, initialize, append_crossing, fold_receipts,
    verify_receipts,
)
from .github_store import GitHubContentsStore
