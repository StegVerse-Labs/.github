#!/usr/bin/env python3
"""Offline independent verifier for the F08 v2 NON_ALLOW observation.

Neither imports the candidate nor calls a network, signs, or writes anything.
Supply the immutable JSONL bytes and independently pinned checkpoint/attestation.
A replay pass is deliberately NOT evidence of coordinator absence or settlement.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

SCHEMA = 'stegverse.machine-economy-8374.receipt/v2'
REASONS = {'INVALID_DISPOSITION', 'INVALID_REQUEST', 'NON_ALLOW_UNSPECIFIED', 'NOT_YET_AUTHORIZED', 'POLICY_DECLINED'}

def require(predicate, message):
    if not predicate:
        raise ValueError(message)

def canon(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(',', ':')).encode('utf-8')

def digest(obj):
    return hashlib.sha256(canon(obj)).hexdigest()

def git_blob(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest()

def hex64(value):
    return isinstance(value, str) and re.fullmatch('[a-f0-9]{64}', value) is not None

def verify(raw, attestation):
    if 'nonpayment_operation' in attestation:
        attestation = attestation['nonpayment_operation']
    pin = attestation['second']['checkpoint']
    first = attestation['first']['checkpoint']
    genesis = attestation['retained_genesis']
    rows = [json.loads(x) for x in raw.splitlines()]
    require(raw == b''.join(canon(x)+b'\n' for x in rows), 'noncanonical bytes')
    require(len(rows) == pin['count'] == 2, 'checkpoint count mismatch')
    require(genesis['count'] == 0 and genesis['head'] == 'GENESIS' and genesis['blob_sha'] == git_blob(b''), 'bad genesis')
    require(first['count'] == 1 and first['blob_sha'] == git_blob(canon(rows[0])+b'\n'), 'bad intermediate blob pin')
    previous, ids = 'GENESIS', set()
    for i, row in enumerate(rows, 1):
        require(set(row) == {'schema','ledger_id','sequence','previous_sha256','act_id','crossing','receipt_sha256'}, 'receipt shape invalid')
        require(row['schema'] == SCHEMA and row['ledger_id'] == pin['ledger_id'] and type(row['sequence']) is int and row['sequence'] == i and row['previous_sha256'] == previous, 'continuity mismatch')
        require(hex64(row['act_id']) and row['act_id'] not in ids, 'duplicate/invalid act')
        ids.add(row['act_id'])
        c = row['crossing']
        require(set(c) == {'request_sha256','disposition','reason_code'} and hex64(c['request_sha256']) and c['disposition'] == 'NON_ALLOW' and c['reason_code'] in REASONS, 'unexpected crossing')
        require(row['receipt_sha256'] == digest({k:v for k,v in row.items() if k != 'receipt_sha256'}), 'receipt digest mismatch')
        previous = row['receipt_sha256']
        if i == 1:
            require(previous == first['head'], 'first checkpoint head mismatch')
    require(previous == pin['head'] and git_blob(raw) == pin['blob_sha'], 'terminal checkpoint mismatch')
    require(attestation['stale_pin_refused'] is True and attestation['duplicate_refused'] is True, 'negative observation missing')
    require(attestation['settlement'] == 'NOT_EXECUTED', 'non-payment scope mismatch')
    return {'schema':'stegverse.f08.independent-observation-replay/v1','verdict':'MATCH','receipt_count':len(rows),'terminal_head':previous,'git_blob':git_blob(raw),'revision':pin['revision'],'non_allow_count':len(rows),'settlement':'NOT_EXECUTED','absence_discharge':'NOT_ESTABLISHED','negative_cases':'ATTESTED_NOT_RERUN','writes_executed':0}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('receipts', type=Path)
    parser.add_argument('checkpoint_attestation', type=Path)
    a = parser.parse_args()
    try:
        result = verify(a.receipts.read_bytes(), json.loads(a.checkpoint_attestation.read_text(encoding='utf-8')))
    except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        print(json.dumps({'verdict':'FAIL_CLOSED','error':str(exc),'writes_executed':0}))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
