"""Run python3 scripts/sf5_selfcheck.py from repository root. No network."""
import unittest
from pathlib import Path
import sf5_read as sf


class Example(unittest.TestCase):
    def setUp(self):
        self.obs = sf.estimator.load(Path('control/worker-cost-observations.json'))
        worker = dict(self.obs['records'][0], external_entity_job_ref='job')
        self.obs['records'][0] = worker
        b = dict(worker, event_id='job', claim_fence_ref='f', commit_sha='c',
                 source_evidence_digest='d', lane_id='a', organization_receipt_ref='r1',
                 outcome='COMPLETED')
        amount = dict(provider='p', account='a', currency='USD', period='2026-12', minor=7)
        self.rows = dict(bindings=b, invoice_controls=dict(amount, invoice_ref='i'),
                         verified_usage=dict(amount, event_id='job', receipt_ref='u',
                                             task_id=b['task_id'], claim_fence_ref='f', invoice_ref='i',
                                             provider_usage_id='j'),
                         acceptances=dict(b, reviewer_id='peer', reviewer_lane_id='b', decision='ACCEPTED',
                                          acceptance_id='id', receipt_ref='review'),
                         settlements=dict(rail='demo', receipt_id='test', status='SETTLED',
                                          kind='external', fee=2, fee_receipt='fee',
                                          lane='a', nonprincipal_ref='verified-by-fixture',
                                          evidence_digest='e', **amount))

    def export_batch(self, root, batch_id):
        manifest = [dict(evidence_type='sf5.'+k, content=v, encoding='canonical-json')
                    for k,v in self.rows.items()]
        return dict(schema='stegverse.master-records.organization-batch-submission/v1',
                    batch=dict(batch_id=batch_id, ordered_receipt_hashes=['r1','r2']),
                    organization_receipts=[dict(receipt_sha256='r'+i, source_transition_id=i)
                                           for i in '12'],
                    source_receipts=[dict(transition_id=i,
                                          schema='stegverse.canonical-state-transition-receipt/v1',
                                          required_evidence_manifest=manifest if i=='2' else [])
                                     for i in '12'])

    def run_read(self, allow=True):
        return sf.read_state(self, None, 'demo', self.obs, ['a','b'], lambda *_: allow)

    def test_observed(self):
        result = self.run_read()
        self.assertEqual(result['observed_flows'][0]['partial_net_minor'], -2)
        self.assertEqual(result['accepted_task_receipts'], 1)
        self.assertFalse(result['month_closed'])

    def test_missing_origin(self):
        self.assertRaises(ValueError, self.run_read, False)

    def test_self_review(self):
        self.rows['acceptances']['reviewer_id'] = self.rows['bindings']['worker_id']
        self.assertRaises(ValueError, self.run_read)

    def test_wrong_epoch(self):
        self.rows['bindings']['heartbeat_epoch'] = -1
        self.assertRaises(ValueError, self.run_read)

    def test_orphan(self):
        self.rows['bindings']['organization_receipt_ref'] = 'missing'
        self.assertRaises(ValueError, self.run_read)

    def test_invoice(self):
        self.rows['invoice_controls']['minor'] = 8
        self.assertRaises(ValueError, self.run_read)

    def test_internal(self):
        self.rows['settlements'].update(kind='internal', from_lane='b')
        rows = self.run_read()['observed_flows']
        self.assertEqual(sum(r['partial_net_minor'] for r in rows), -7)


if __name__ == '__main__':
    unittest.main()
