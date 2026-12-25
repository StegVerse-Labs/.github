"""F08 conditional receipt ledger candidate; no authority or settlement effects.

A caller must obtain an independently retained checkpoint and an authenticated
backend. No local-path fallback, implicit initialization, poller, or retries.
The GitHub adapter uses the Contents API's per-file expected blob SHA.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Protocol
import base64, hashlib, json, re

SCHEMA = "stegverse.machine-economy-8374.receipt/v2"
GENESIS = "GENESIS"
_OUTCOMES = {"ALLOW", "NON_ALLOW"}
_REASONS = {"INVALID_DISPOSITION","INVALID_REQUEST","NON_ALLOW_UNSPECIFIED","NOT_YET_AUTHORIZED","POLICY_DECLINED"}

class ReceiptError(ValueError): pass
class MissingLedger(ReceiptError): pass
class CheckpointMismatch(ReceiptError): pass
class ConditionalConflict(ReceiptError): pass
class DuplicateAct(ReceiptError): pass
class IndeterminateWrite(ReceiptError): pass

def _digest(x):
    return isinstance(x,str) and re.fullmatch(r"[0-9a-f]{64}",x) is not None

def _canonical_json(value):
    try:
        return json.dumps(value,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(",",":")).encode("utf-8")
    except (TypeError,ValueError) as exc: raise ReceiptError("value is not canonical JSON") from exc

def _sha256(value): return hashlib.sha256(_canonical_json(value)).hexdigest()
def _receipt_hash(receipt): return _sha256({k:v for k,v in receipt.items() if k!="receipt_sha256"})
def git_blob_sha(raw): return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()

@dataclass(frozen=True)
class MigrationSource:
    """Independent legacy checkpoint + deterministic mapping evidence reference.

    Does not assert that migration or mapping has occurred. A verified source
    export/mapping must be provided and retained outside the candidate ledger.
    """
    source_schema: str
    source_count: int
    source_head: str
    source_export_sha256: str
    source_revision: str
    mapping_sha256: str
    def __post_init__(self):
        if not self.source_schema or type(self.source_count) is not int or self.source_count<=0: raise ReceiptError("invalid migration source")
        if not all(_digest(x) for x in (self.source_head,self.source_export_sha256,self.mapping_sha256)): raise ReceiptError("migration source must pin head/export/mapping")
        if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}",self.source_revision): raise ReceiptError("migration requires immutable revision")
    @property
    def ledger_id(self):
        return "migration:"+_sha256(self.__dict__)

@dataclass(frozen=True)
class Checkpoint:
    """Pin supplied from an independent record; never sourced from the file being checked.

    source_ref names the retained checkpoint evidence; revision identifies
    the immutable repository commit or equivalent KV proof. source_ref is a
    pointer, not authentication: caller must establish its standing first.
    """
    ledger_id: str
    count: int
    head: str
    blob_sha: str
    revision: str
    source_ref: str
    migration: MigrationSource|None = None
    def __post_init__(self):
        if isinstance(self.ledger_id,str) and self.ledger_id.startswith("migration:") and (not isinstance(self.migration,MigrationSource) or self.ledger_id!=self.migration.ledger_id or self.count==0): raise ReceiptError("migration source binding required")
        if self.migration is not None and self.ledger_id!=self.migration.ledger_id: raise ReceiptError("migration lineage mismatch")
        if not isinstance(self.ledger_id,str) or not re.fullmatch(r"[A-Za-z0-9._:-]{1,128}",self.ledger_id): raise ReceiptError("invalid ledger identity")
        if type(self.count) is not int or self.count<0: raise ReceiptError("invalid count")
        if (self.count==0 and self.head!=GENESIS) or (self.count>0 and not _digest(self.head)): raise ReceiptError("invalid checkpoint head")
        if not isinstance(self.blob_sha,str) or not re.fullmatch(r"[0-9a-f]{40}",self.blob_sha): raise ReceiptError("invalid Git blob pin")
        if not isinstance(self.revision,str) or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}",self.revision): raise ReceiptError("immutable revision required")
        if not isinstance(self.source_ref,str) or not self.source_ref.strip(): raise ReceiptError("independent source reference required")

@dataclass(frozen=True)
class GenesisPermit:
    """Explicit fresh initialization only. Not a migration permit."""
    ledger_id: str
    source_ref: str
    revision: str
    def __post_init__(self):
        Checkpoint(self.ledger_id,0,GENESIS,git_blob_sha(b""),self.revision,self.source_ref)

@dataclass(frozen=True)
class Snapshot:
    raw: bytes
    blob_sha: str
    def __post_init__(self):
        if not isinstance(self.raw,bytes) or git_blob_sha(self.raw)!=self.blob_sha: raise ReceiptError("snapshot blob mismatch")

@dataclass(frozen=True)
class CommitResult:
    blob_sha: str
    revision: str

class ConditionalStore(Protocol):
    def read(self) -> Snapshot: ...
    def compare_and_swap(self, expected_blob: str|None, raw: bytes) -> CommitResult: ...

def _parse(raw):
    if raw==b"": return []
    if not raw.endswith(b"\n"): raise ReceiptError("incomplete record")
    try:
        records=[json.loads(line) for line in raw.splitlines()]
    except (UnicodeError,ValueError) as exc: raise ReceiptError("record parse failure") from exc
    if any(not isinstance(x,dict) for x in records): raise ReceiptError("invalid record")
    # No duplicate fields or alternate encoding: exact generated representation.
    if raw!=b"".join(_canonical_json(x)+b"\n" for x in records): raise ReceiptError("non-canonical record")
    return records

def verify_receipts(receipts, ledger_id):
    prev=GENESIS; ids=set()
    for seq,r in enumerate(receipts,1):
        if not isinstance(r,dict) or set(r)!={"schema","ledger_id","sequence","previous_sha256","act_id","crossing","receipt_sha256"}: raise ReceiptError("invalid receipt fields")
        if (r["schema"]!=SCHEMA or r["ledger_id"]!=ledger_id or type(r["sequence"]) is not int or r["sequence"]!=seq or r["previous_sha256"]!=prev): raise ReceiptError("invalid receipt continuity")
        if not _digest(r["act_id"]) or r["act_id"] in ids: raise ReceiptError("invalid or repeated act identity")
        ids.add(r["act_id"])
        c=r["crossing"]
        if not isinstance(c,dict) or set(c)!={"request_sha256","disposition","reason_code"} or not _digest(c["request_sha256"]): raise ReceiptError("invalid crossing")
        if not isinstance(c["disposition"],str) or c["disposition"] not in _OUTCOMES or (c["disposition"]=="ALLOW" and c["reason_code"] is not None) or (c["disposition"]=="NON_ALLOW" and (not isinstance(c["reason_code"],str) or c["reason_code"] not in _REASONS)): raise ReceiptError("invalid outcome")
        if not _digest(r["receipt_sha256"]) or _receipt_hash(r)!=r["receipt_sha256"]: raise ReceiptError("hash mismatch")
        prev=r["receipt_sha256"]
    return prev

def _checked(store, expected):
    if not isinstance(expected,Checkpoint): raise ReceiptError("trusted checkpoint required")
    snap=store.read()  # MissingLedger remains a failure; never interpret as genesis.
    records=_parse(snap.raw)
    head=verify_receipts(records,expected.ledger_id)
    if len(records)!=expected.count or head!=expected.head or snap.blob_sha!=expected.blob_sha: raise CheckpointMismatch("standing count/head/blob differs from independently supplied pin")
    return snap,records

def initialize(store, permit):
    """Explicit empty genesis; a preexisting record must not be replaced."""
    if not isinstance(permit,GenesisPermit): raise ReceiptError("explicit genesis permit required")
    try: store.read()
    except MissingLedger: pass
    else: raise ConditionalConflict("ledger already exists")
    out=store.compare_and_swap(None,b"")
    if out.blob_sha!=git_blob_sha(b""): raise IndeterminateWrite("unexpected committed blob")
    return Checkpoint(permit.ledger_id,0,GENESIS,out.blob_sha,out.revision,permit.source_ref)

def fold_receipts(store, expected):
    _,records=_checked(store,expected)
    counts={"ALLOW":0,"NON_ALLOW":0}
    for r in records: counts[r["crossing"]["disposition"]]+=1
    return {"receipt_count":len(records),"last_receipt_sha256":expected.head,"disposition_counts":counts,"checkpoint_revision":expected.revision}

def append_crossing(store, expected, *, act_id, request, disposition, reason_code=None):
    """Compare-and-append a single act; caller retains and independently pins new head.

    Duplicate identities are refused, even with different content. Concurrent
    losers get explicit conflict, not a new sequence or unbounded retry.
    Dispositions are assertions, not holder authentication or actual settlement.
    """
    if not _digest(act_id): raise ReceiptError("stable public act digest required")
    snap,records=_checked(store,expected)
    if any(r["act_id"]==act_id for r in records): raise DuplicateAct("act ID already committed")
    valid=isinstance(request,dict) and set(request)=={"request_sha256"} and _digest(request.get("request_sha256"))
    rd=request["request_sha256"] if valid else _sha256({"invalid_request":True})
    if not isinstance(disposition,str) or disposition not in _OUTCOMES: disposition,reason_code="NON_ALLOW","INVALID_DISPOSITION"
    elif not valid: disposition,reason_code="NON_ALLOW","INVALID_REQUEST"
    elif disposition=="ALLOW": reason_code=None
    elif not isinstance(reason_code,str) or reason_code not in _REASONS: reason_code="NON_ALLOW_UNSPECIFIED"
    receipt={"schema":SCHEMA,"ledger_id":expected.ledger_id,"sequence":expected.count+1,"previous_sha256":expected.head,"act_id":act_id,"crossing":{"request_sha256":rd,"disposition":disposition,"reason_code":reason_code}}
    receipt["receipt_sha256"]=_receipt_hash(receipt)
    proposed=snap.raw+_canonical_json(receipt)+b"\n"
    verify_receipts(records+[receipt],expected.ledger_id)
    result=store.compare_and_swap(snap.blob_sha,proposed)
    if result.blob_sha!=git_blob_sha(proposed): raise IndeterminateWrite("unexpected committed blob")
    pin=Checkpoint(expected.ledger_id,expected.count+1,receipt["receipt_sha256"],result.blob_sha,result.revision,expected.source_ref,expected.migration)
    return receipt,pin
