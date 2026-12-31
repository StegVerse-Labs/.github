"""Offline SF-5 evidence checks. Production chain data remains outside this module."""
import hashlib
import json
from collections import Counter
from datetime import datetime


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(value):
    return hashlib.sha256(value).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def replay(raw, manifest, dcac, head, start, end):
    lines = raw.splitlines(keepends=True)
    check(len(lines) == manifest['entries'] and len(raw) == manifest['export_bytes'], 'length')
    offset = 0
    for seg in manifest['segment_details']:
        chunk = b''.join(lines[offset:offset + seg['entries']])
        check(digest(chunk) == seg['sha256'] and len(chunk) == seg['bytes'], 'segment')
        offset += seg['entries']
    check(offset == len(lines), 'segment coverage')
    previous = 'GENESIS'
    pair = None
    ids, index, transfers, refunds = Counter(), {}, {}, {}
    negated = set()
    incomplete, breaks, numbering = [], [], 0
    for pos, line in enumerate(lines, 1):
        row = json.loads(line)
        c = row['content']
        if row['prev'] != previous:
            breaks.append(pos)
        numbering += row['i'] != pos
        check(digest(row['prev'].encode() + canonical(c)) == row['hash'], 'entry')
        previous = row['hash']
        index[previous] = c
        negated.update(c.get('negates_pair_ids', []))
        if pair is not None:
            check(c.get('index_in_pair') == 1 and c.get('pair_id') == pair
                  and c['pair_anchor'] == row['prev'], 'broken pair')
            pair = None
            continue
        if 'pair_id' not in c:
            continue
        check(c['index_in_pair'] == 0, 'pair start')
        pair = c['pair_id']
        ids[pair] += 1
        when = datetime.fromisoformat(c['ts'])
        if c['kind'] == 'REFUND_ENDPOINT_SIDE' and when < end:
            r = c['refund']
            refunds.setdefault(r['settlement_tx_hash'], []).append((when, pair, r.get('refundable_micro_usdc')))
        if not start <= when < end:
            continue
        if c['kind'] not in ('SETTLEMENT_ENDPOINT_SIDE', 'RECEIPT_ENDPOINT_SIDE'):
            continue
        s = c.get('settlement') or {}
        if s.get('status') != 'SETTLED':
            continue
        tx = s['tx_hash']
        if not s.get('asset') or type(s.get('value_micro_usdc')) is not int:
            incomplete.append(pair)
            continue
        check(tx and tx not in transfers and s['asset'].lower() ==
              '0x833589fcd6edb6e08f4c7c32d4f71b54bda02913', 'duplicate or wrong asset')
        transfers[tx] = (pair, c.get('settles_pair_id', pair), s['value_micro_usdc'])
    check(pair is None and previous == manifest['terminal_anchor'] and len(ids) == manifest['pairs'], 'head')
    previous = 'GENESIS'
    linked = set()
    for row in dcac:
        check(row['prev'] == previous and digest(canonical({k: row[k] for k in ('seq','prev','payload')})) == row['hash'], 'DCAC')
        previous = row['hash']
        pay = row['payload'].get('payment') or {}
        if pay.get('standing') != 'PAID':
            continue
        basis = pay['basis']
        check(basis['rail'] == '8374', 'unreconciled DCAC payment')
        tx = basis['tx_hash']
        c = index[basis['settlement_entry_hash']]
        check(c['settlement']['tx_hash'] == tx and c['settlement']['status'] == 'SETTLED'
              and c['settles_pair_id'] == basis['pair_id']
              and c['settlement']['value_micro_usdc'] == basis['value_micro_usdc'], 'DCAC link')
        if tx in transfers:
            check(transfers[tx] == (c['pair_id'], basis['pair_id'], basis['value_micro_usdc']), 'transfer')
            linked.add(tx)
    check(previous == head, 'DCAC head')
    valid = {t:v for t,v in transfers.items() if all(ids[i] == 1 and i not in negated for i in v[:2])}
    # A settlement is owed back once, in the period of its first refund record, however many
    # records name it. Records that disagree, or whose amount is not a positive whole number,
    # are listed as disputed, never summed.
    owed, disputed, repeats = {}, [], {}
    for source, records in refunds.items():
        if not start <= records[0][0]:
            continue
        if len(records) > 1:
            repeats[source] = [r[1] for r in records]
        if all(type(r[2]) is int and r[2] > 0 for r in records) and len({r[2] for r in records}) == 1:
            owed[source] = records[0][2]
        else:
            disputed.append(source)
    in_period = [r for records in refunds.values() for r in records if r[0] >= start]
    return dict(broken_links=breaks, ordinal_mismatches=numbering, eligible_for_close=False, entries=len(lines), unique_pair_ids=len(ids), pair_occurrences=sum(ids.values()),
                reused_pair_ids=sorted(k for k,v in ids.items() if v > 1),
                dcac_entries=len(dcac), dcac_paid_links=len(linked), amount_missing=incomplete, settled_records=len(transfers)+len(incomplete),
                unambiguous_records=len(valid), gross_observed_micro_usdc=sum(v[2] for v in valid.values()),
                refund_records=len(in_period), duplicate_refund_keys=len(repeats), repeated_refund_pairs=repeats, refund_links=len(owed.keys() & valid.keys()),
                refund_sources=len(owed), disputed_refund_sources=sorted(disputed), refundable_micro_usdc=sum(owed.values()), refund_returns_verified=False, external_net_micro_usdc=None,
                basis='Receipt timestamps. DCAC references add no revenue. Return legs and payer independence unverified.')
