import base64
import copy
import hashlib
import json
import threading
import unittest
from dataclasses import replace
from pathlib import Path

from machine_economy_8374 import *
from machine_economy_8374.ledger import git_blob_sha, _canonical_json, _receipt_hash, GENESIS
from machine_economy_8374.terms import *

def h(x): return hashlib.sha256(x.encode()).hexdigest()

class ModelStore:
    """In-memory model of GitHub's expected-file-blob compare-and-swap."""
    def __init__(self):
        self.raw=None; self.lock=threading.Lock(); self.n=0; self.barrier=None; self.bad_commit=False
    def read(self):
        with self.lock:
            if self.raw is None: raise MissingLedger()
            snap=Snapshot(self.raw,git_blob_sha(self.raw))
        if self.barrier: self.barrier.wait(timeout=5)
        return snap
    def compare_and_swap(self, expected_blob, raw):
        with self.lock:
            actual=git_blob_sha(self.raw) if self.raw is not None else None
            if actual!=expected_blob: raise ConditionalConflict()
            self.raw=raw;self.n+=1
            return CommitResult('0'*40 if self.bad_commit else git_blob_sha(raw),f'{self.n:040x}')

class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.store=ModelStore()
        self.permit=GenesisPermit("test-f08","independent://fixture", "1"*40)
        self.pin=initialize(self.store,self.permit)
    def add(self,pin=None,act='a',**kwargs):
        args={'act_id':h(act),'request':{'request_sha256':h('request')},'disposition':'ALLOW'}
        args.update(kwargs)
        return append_crossing(self.store,pin or self.pin,**args)
    def test_successor(self):
        r,p=self.add()
        self.assertEqual((r['sequence'],p.count,p.head),(1,1,r['receipt_sha256']))
        _,p2=self.add(p,'b',disposition='NON_ALLOW',reason_code='POLICY_DECLINED')
        self.assertEqual(fold_receipts(self.store,p2)['disposition_counts'],{'ALLOW':1,'NON_ALLOW':1})
    def test_missing_not_genesis(self):
        self.store.raw=None
        with self.assertRaises(MissingLedger): self.add()
    def test_missing_pin(self):
        with self.assertRaises(ReceiptError): fold_receipts(self.store,None)
    def test_genesis_explicit(self):
        with self.assertRaises(ReceiptError): initialize(ModelStore(),None)
        with self.assertRaises(ConditionalConflict): initialize(self.store,self.permit)
    def test_truncation(self):
        _,p=self.add();self.store.raw=b''
        with self.assertRaises(CheckpointMismatch): fold_receipts(self.store,p)
    def test_tamper(self):
        _,p=self.add();self.store.raw=self.store.raw.replace(b'"ALLOW"',b'"NON_ALLOW"')
        with self.assertRaises(ReceiptError): fold_receipts(self.store,p)
    def test_valid_rehash_replacement(self):
        r,p=self.add()
        r['act_id']=h('replacement');r['receipt_sha256']=_receipt_hash(r)
        self.store.raw=_canonical_json(r)+b'\n'
        with self.assertRaises(CheckpointMismatch): fold_receipts(self.store,p)
    def test_duplicate_act(self):
        _,p=self.add()
        with self.assertRaises(DuplicateAct): self.add(p)
    def test_stale_expected(self):
        self.add()
        with self.assertRaises(CheckpointMismatch): self.add(act='b')
    def test_bad_act(self):
        with self.assertRaises(ReceiptError): self.add(act_id='not-a-digest')
    def test_redaction(self):
        r,p=self.add(request={'secret':'TOPSECRET'},reason_code='TOPSECRET')
        self.assertEqual(r['crossing']['reason_code'],'INVALID_REQUEST')
        self.assertNotIn(b'TOPSECRET',self.store.raw)
    def test_incomplete_record(self):
        _,p=self.add();self.store.raw=self.store.raw[:-1]
        with self.assertRaises(ReceiptError): fold_receipts(self.store,p)
    def test_indeterminate_write(self):
        self.store.bad_commit=True
        with self.assertRaises(IndeterminateWrite): self.add()
        with self.assertRaises(CheckpointMismatch): self.add(act='b')
    def test_two_writers(self):
        self.store.barrier=threading.Barrier(2)
        out=[]
        def writer(identity):
            try: out.append((identity,self.add(act=identity)))
            except ConditionalConflict: out.append((identity,'conflict'))
        ts=[threading.Thread(target=writer,args=(x,)) for x in ('a','b')]
        for t in ts:t.start()
        for t in ts:t.join(6)
        self.store.barrier=None
        self.assertEqual(len(out),2)
        self.assertEqual(sum(x[1]=='conflict' for x in out),1)
        winner=next(x[1] for x in out if x[1]!='conflict')
        loser=next(x[0] for x in out if x[1]=='conflict')
        self.assertEqual(fold_receipts(self.store,winner[1])['receipt_count'],1)
        _,p=self.add(winner[1],loser)
        self.assertEqual(fold_receipts(self.store,p)['receipt_count'],2)
    def test_migration_binding(self):
        m=MigrationSource('v1',1,h('legacy-head'),h('legacy-export'),'2'*40,h('map'))
        with self.assertRaises(ReceiptError): Checkpoint(m.ledger_id,1,h('new'),'a'*40,'b'*40,'fixture')
        p=Checkpoint(m.ledger_id,1,h('new'),'a'*40,'b'*40,'fixture',m)
        self.assertEqual(p.migration.source_count,1)
        with self.assertRaises(ReceiptError): replace(p,migration=replace(m,mapping_sha256=h('different')))
    def test_no_migration_as_genesis(self):
        m=MigrationSource('v1',1,h('legacy-head'),h('export'),'2'*40,h('map'))
        with self.assertRaises(ReceiptError): GenesisPermit(m.ledger_id,'fixture','1'*40)

class AdapterTests(unittest.TestCase):
    def test_real_request_shape_and_conflict(self):
        raw=b'fixture\n';sha=git_blob_sha(raw);calls=[]
        def transport(method,path,body):
            calls.append((method,path,body))
            if method=='GET': return 200,{'type':'file','encoding':'base64','content':base64.b64encode(raw).decode(),'sha':sha}
            return 409,{}
        store=GitHubContentsStore(transport,owner='StegVerse-Labs',repo='.github',branch='fixture/test',path='evidence/test.jsonl')
        self.assertEqual(store.read().blob_sha,sha)
        with self.assertRaises(ConditionalConflict): store.compare_and_swap(sha,b'next\n')
        self.assertEqual(calls[1][2]['sha'],sha)
        self.assertEqual(calls[1][2]['branch'],'fixture/test')
    def test_response_mismatch(self):
        store=GitHubContentsStore(lambda *a:(200,{'content':{'sha':'0'*40},'commit':{'sha':'1'*40}}),owner='o',repo='r',branch='b',path='a')
        with self.assertRaises(IndeterminateWrite): store.compare_and_swap('0'*40,b'next')

F=json.loads((Path(__file__).parent/'fixtures/8374_unpaid_capture.json').read_text())
class TermsTests(unittest.TestCase):
    def run_tier(self,tier='receipt-only',mutate=None):
        d=copy.deepcopy(F['challenges'][tier])
        if mutate: mutate(d)
        return reconcile_challenges(d['v1'],d['v2'],F['offer'],tier=tier,observed_at_unix=d['observed_at_unix'])
    def test_manifests_equal(self):
        a=discovery_for_path('/.well-known/x402');b=discovery_for_path('/.well-known/x402.json')
        self.assertEqual(a,b);self.assertEqual(a['resources'],[ORIGIN+'/crossing'])
        self.assertFalse(a['discovery_links']['router_catalog']['payment_required'])
    def test_openapi_quote(self):
        op=reconcile_openapi(F['openapi'])['paths']['/crossing']['post']['x-payment-info']['price']
        self.assertEqual(op['mode'],'quote-required');self.assertNotIn('amount',op)
    def test_both_tiers_recipient_and_total(self):
        for tier,total in [('receipt-only',1996),('full-evaluation',16496)]:
            a,b=self.run_tier(tier)
            self.assertEqual(len(a['accepts']),1);self.assertEqual(len(b['accepts']),1)
            self.assertEqual(int(a['accepts'][0]['maxAmountRequired']),total)
            self.assertEqual(int(b['accepts'][0]['amount']),total)
            self.assertEqual(a['accepts'][0]['amount_usd'],total/1000000)
            assert_recipient(a['accepts'][0],F['offer'])
    def test_unapproved_recipient_ingress(self):
        with self.assertRaises(TermsError): assert_recipient(F['challenges']['receipt-only']['v1']['accepts'][1],F['offer'])
    def test_wrong_amount(self):
        with self.assertRaises(TermsError): self.run_tier(mutate=lambda d:d['v2']['accepts'][0].update(amount='1500'))
    def test_wrong_rail(self):
        with self.assertRaises(TermsError): self.run_tier(mutate=lambda d:d['v2']['accepts'][0].update(network='eip155:1'))
    def test_inconsistent_total(self):
        with self.assertRaises(TermsError): self.run_tier(mutate=lambda d:d['v1']['pricing'].update(total_micro_usdc=1))
    def test_expired_quote(self):
        with self.assertRaises(TermsError): self.run_tier(mutate=lambda d:d.update(observed_at_unix=9999999999))
    def test_facilitator_gate(self):
        p=FlatPriceEvidence('facilitator',1500,'verified://fixture')
        self.assertEqual(receipt_only_flat_price(p,verified_active_mode='facilitator',independently_verified_ref='verified://fixture'),1500)
        with self.assertRaises(TermsError): receipt_only_flat_price(p,verified_active_mode='self-relayer',independently_verified_ref='verified://fixture')
    def test_self_relayer_cost_floor(self):
        with self.assertRaises(TermsError): FlatPriceEvidence('self-relayer',1500,'quote-only')
        with self.assertRaises(TermsError): FlatPriceEvidence('self-relayer',1500,'fixture',1496,5)
        p=FlatPriceEvidence('self-relayer',2000,'verified://fixture',1496,100)
        self.assertEqual(receipt_only_flat_price(p,verified_active_mode='self-relayer',independently_verified_ref='verified://fixture'),2000)

if __name__=='__main__':unittest.main()
