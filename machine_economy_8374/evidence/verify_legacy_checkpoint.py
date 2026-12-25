#!/usr/bin/env python3
"""Independent offline audit of 8374 receipt-chain-rules/1 and disclosed structural accounting.
Read the two bracketing manifests and full exact NDJSON export. No network, writes,
settlement, signing, source migration or authority. Never copy raw authorizations into evidence.
"""
import argparse, collections, hashlib, json
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def canonical(o):
    return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def unique(pairs):
    d = {}
    for k,v in pairs:
        require(k not in d, 'duplicate JSON key')
        d[k] = v
    return d


def load(raw):
    return json.loads(raw, object_pairs_hook=unique)


def verify(raw, before, after):
    for k in ('entries','pairs','terminal_anchor','export_bytes','segment_details','rules'):
        require(before.get(k) == after.get(k), 'bracketing manifest drift: '+k)
    require(before['rules'] == 'receipt-chain-rules/1', 'unexpected rule')
    require(len(raw) == before['export_bytes'] and raw.endswith(b'\n'), 'incomplete export')
    start = 0
    segments = []
    for s in before['segment_details']:
        chunk = raw[start:start+s['bytes']]; start += s['bytes']
        require(sha(chunk)==s['sha256'] and len(chunk.splitlines())==s['entries'] and s['torn_tail_bytes']==0, 'segment mismatch: '+s['name'])
        segments.append({'name':s['name'],'entries':s['entries'],'sha256':s['sha256']})
    require(start==len(raw), 'segment lengths not complete')
    rows = [load(line) for line in raw.splitlines()]
    require(len(rows)==before['entries'], 'entry count mismatch')
    pair = collections.defaultdict(list); definitions=collections.defaultdict(list); nonce={}; prev='GENESIS'; structural={}; gaps=[]; breaks=[]; refs=[]
    for n,r in enumerate(rows,1):
        require(isinstance(r,dict) and all(k in r for k in ('i','prev','content','hash')), 'record shape')
        c=r['content']; require(isinstance(c,dict) and type(r['i']) is int, 'entry type')
        require(sha(r['prev'].encode()+canonical(c))==r['hash'], f'entry {n}: hash mismatch')
        if r['i'] != n:
            structural[f'entry {n}: index gap (stored {r["i"]})']=[n]; gaps.append((n,n-r['i']))
        if r['prev'] != prev:
            structural[f'entry {n}: prev linkage broken']=[n]; breaks.append(n)
        prev=r['hash']; pid=c.get('pair_id')
        if pid is not None: pair[pid].append((n,r))
        pay=c.get('payment')
        if isinstance(pay,dict) and pay.get('nonce'):
            tok=str(pay['nonce']).lower(); owner=nonce.setdefault(tok,pid); require(owner==pid,'nonce stands under different pair IDs')
        cure=c.get('cure')
        if isinstance(cure,dict):
            for d in cure.get('accounts_structural_problems',[]):
                if isinstance(d,dict) and d.get('check'): definitions[d['check']].append((pid,n,d.get('file_entries')))
        refs.append([n,r['i'],r['prev'],r['hash'],pid,c.get('index_in_pair')])
    require(prev==before['terminal_anchor'] and len(pair)==before['pairs'], 'head/pair count mismatch')
    def fragment(a,b):
        i,x=a;j,y=b
        return j==i+1 and x['content'].get('index_in_pair')==0 and y['content'].get('index_in_pair')==1 and y['content'].get('pair_anchor')==x['hash'] and y['prev']==x['hash']
    whole=set(); repeated=[]
    for pid,members in pair.items():
        if len(members)==2:
            require(fragment(*members),'unaccountable pair structure: '+pid);whole.add(pid)
        else:
            structural[f'{pid}: {len(members)} members, pair unmatched']=[n for n,_ in members]
            require(len(members)%2==0 and all(fragment(members[i],members[i+1]) for i in range(0,len(members),2)), 'malformed repeated-pair fragments: '+pid)
            fragment_nonces=[]
            for i in range(0,len(members),2):
                ns={str(x[1]['content']['payment']['nonce']).lower() for x in members[i:i+2] if isinstance(x[1]['content'].get('payment'),dict) and x[1]['content']['payment'].get('nonce')}
                fragment_nonces.append(ns)
            require(sum(map(len,fragment_nonces))==len(set().union(*fragment_nonces)),'nonce repeated across duplicate-pair fragments')
            repeated.append({'pair_id':pid,'positions':structural[f'{pid}: {len(members)} members, pair unmatched'],'fragments_verified':len(members)//2})
    if gaps:
        require(len({o for _,o in gaps})==1 and all(b[0]==a[0]+1 for a,b in zip(gaps,gaps[1:])), 'nonconstant/noncontiguous offset region')
    require(not breaks or bool(gaps) and breaks==[gaps[0][0]], 'link break not at offset region origin')
    accounted=[]
    for problem, positions in sorted(structural.items()):
        options=definitions.get(problem,[]); valid=[]
        for pid,n,named_positions in options:
            if pid in whole and named_positions == positions:
                ppos=[k for k,_ in pair[pid]]
                matches={pos for p,pos,pp in options if p==pid and pp==positions}
                if matches==set(ppos): valid.append(pid)
        require(len(set(valid))==1,'missing or ambiguous whole-pair accounting: '+problem)
        accounted.append({'check':problem,'file_positions':positions,'cure_pair':valid[0]})
    require(set(definitions)==set(structural),'unmatched historical declaration')
    # A stable map of legacy record references, not rewritten entries or a v2 act ledger.
    projection=sha(canonical({'schema':'stegverse.legacy-entry-reference-projection/v1','source_export_sha256':sha(raw),'references':refs}))
    return {'schema':'stegverse.f08.legacy-checkpoint-review/v1','verdict':'ACCOUNTED_STRUCTURAL_MATCH' if accounted else 'STRICT_MATCH','rules':before['rules'],'raw_strict_match':not structural,'entry_count':len(rows),'pair_id_count':len(pair),'singleton_count':sum(c.get('pair_id') is None for c in (r['content'] for r in rows)),'terminal_head':prev,'source_export_sha256':sha(raw),'export_bytes':len(raw),'segments':segments,'structural_problems':len(structural),'accounted_problems':len(accounted),'cure_pair_count':len({x['cure_pair'] for x in accounted}),'accounting_sha256':sha(canonical(accounted)),'index_offset_region':{'first_position':gaps[0][0],'last_position':gaps[-1][0],'offset':gaps[0][1]} if gaps else None,'link_break_positions':breaks,'repeated_pair_ids':repeated,'reference_projection_sha256':projection,'reference_projection_count':len(refs),'source_holder_attestation':'UNAVAILABLE','migration_authority':'NONE','migration_mapping_status':'REFERENCE_PROJECTION_ONLY_NOT_V2_MIGRATION','coordinator_absence':'NOT_OBSERVED','payment_or_listing_executed':False}


def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('export',type=Path);a.add_argument('manifest_before',type=Path);a.add_argument('manifest_after',type=Path);q=a.parse_args()
    try: out=verify(q.export.read_bytes(),load(q.manifest_before.read_bytes()),load(q.manifest_after.read_bytes()))
    except (ValueError,KeyError,TypeError,OSError,IndexError) as e:
        print(json.dumps({'verdict':'FAIL_CLOSED','failure':str(e),'authority_effect':'NONE'}));return 1
    print(json.dumps(out,indent=2,sort_keys=True));return 0


if __name__=='__main__': raise SystemExit(main())
