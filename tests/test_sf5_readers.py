"""SF-5 readers: refunds owed once, independent acceptance, and the production gate.

Offline and synthetic. Nothing here carries economic value or authority.
"""
import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import sf5_rail as rail  # noqa: E402
import sf5_read as read  # noqa: E402
import sf5_report as report  # noqa: E402
import sf5_selfcheck as selfcheck  # noqa: E402

USDC = '0x833589fcd6edb6e08f4c7c32d4f71b54bda02913'


def day(n):
    return datetime(2026, 12, n, tzinfo=timezone.utc)


def chain(refunds, settled=((1, 'tx1', 1808),)):
    """A small export: one pair per settlement and per (day, source tx, amount) refund."""
    lines, prev, pairs = [], 'GENESIS', 0
    acts = [(d, 'SETTLEMENT_ENDPOINT_SIDE', dict(settlement=dict(status='SETTLED', tx_hash=tx, asset=USDC, value_micro_usdc=v)))
            for d, tx, v in settled]
    acts += [(d, 'REFUND_ENDPOINT_SIDE', dict(refund=dict(settlement_tx_hash=tx, refundable_micro_usdc=v))) for d, tx, v in refunds]
    for d, kind, body in acts:
        pairs += 1
        pair = 'PAIR-%06d' % pairs
        for side in (0, 1):
            c = dict(body, kind=kind, pair_id=pair, index_in_pair=side, ts=day(d).isoformat())
            if side:
                c['pair_anchor'] = prev
            h = rail.digest(prev.encode() + rail.canonical(c))
            lines.append(json.dumps(dict(i=len(lines) + 1, prev=prev, content=c, hash=h)).encode() + b'\n')
            prev = h
    raw = b''.join(lines)
    seg = dict(entries=len(lines), bytes=len(raw), sha256=rail.digest(raw))
    return raw, dict(entries=len(lines), export_bytes=len(raw), pairs=pairs, terminal_anchor=prev, segment_details=[seg])


def replay(refunds, start=1, end=31):
    raw, manifest = chain(refunds)
    return rail.replay(raw, manifest, [], 'GENESIS', day(start), day(end))


class Refunds(unittest.TestCase):
    def test_three_records_of_one_settlement_are_owed_once(self):
        r = replay([(2, 'tx1', 500)] * 3)
        self.assertEqual((r['refund_records'], r['refund_sources'], r['refundable_micro_usdc']), (3, 1, 500))
        self.assertEqual(list(r['repeated_refund_pairs'].values()), [['PAIR-000002', 'PAIR-000003', 'PAIR-000004']])

    def test_disagreeing_records_are_disputed_not_summed(self):
        r = replay([(2, 'tx1', 500), (3, 'tx1', 600)])
        self.assertEqual((r['disputed_refund_sources'], r['refundable_micro_usdc']), (['tx1'], 0))

    def test_an_amount_that_is_not_a_positive_integer_is_disputed(self):
        for bad in (-500, 0, None, True, 5.0, '500'):
            r = replay([(2, 'tx1', bad)])
            self.assertEqual((r['disputed_refund_sources'], r['refundable_micro_usdc']), (['tx1'], 0), bad)

    def test_a_repeat_in_a_later_period_is_not_owed_again(self):
        refunds = [(2, 'tx1', 500), (20, 'tx1', 500)]
        self.assertEqual(replay(refunds, 1, 10)['refundable_micro_usdc'], 500)
        self.assertEqual(replay(refunds, 10, 31)['refundable_micro_usdc'], 0)


class Invoices(unittest.TestCase):
    """Usage is matched to the invoice it names, so one account can have several in a month."""

    def src(self, usage, controls):
        group = dict(provider='p', account='a', currency='USD', period='2026-12')
        return dict(verified_usage=[dict(group, provider_usage_id=u, receipt_ref='r', invoice_ref=i, minor=m) for u, i, m in usage],
                    invoice_controls=[dict(group, invoice_ref=i, minor=m) for i, m in controls])

    def test_two_invoices_in_one_month(self):
        rows = read.reconcile(self.src([('u1', 'i1', 7), ('u2', 'i2', 9)], [('i1', 7), ('i2', 9)]))
        self.assertEqual([(r['invoice_ref'], r['minor']) for r in rows], [('i1', 7), ('i2', 9)])

    def test_one_invoice_covers_two_events_at_its_total(self):
        self.assertEqual(read.reconcile(self.src([('u1', 'i1', 7), ('u2', 'i1', 7)], [('i1', 14)]))[0]['minor'], 14)

    def test_mismatches_are_refused(self):
        for usage, controls in (
                ([('u1', 'i1', 7), ('u2', 'i2', 9)], [('i1', 9), ('i2', 7)]),   # same month total, swapped
                ([('u1', 'i1', 7), ('u2', 'i1', 7)], [('i1', 7)]),              # invoice below its usage
                ([('u1', 'i1', 7)], [('i1', 7), ('i2', 9)]),                    # invoice with no usage
                ([('u1', 'i1', 7), ('u2', 'i2', 9)], [('i1', 7)]),              # usage with no invoice
                ([('u1', '', 7)], [('i1', 7)]),                                 # usage naming none
                ([('u1', 'i1', 7)], [('i1', 7), ('i1', 9)])):                   # invoice stated twice
            self.assertRaises(ValueError, read.reconcile, self.src(usage, controls))


class Rules(selfcheck.Example):
    def test_binding_fields_are_each_required(self):
        for key in ('event_id', 'claim_fence_ref', 'commit_sha', 'source_evidence_digest', 'organization_receipt_ref', 'outcome', 'lane_id'):
            for bad in ('', None):
                self.assertRaises(ValueError, read.check_binding, dict(self.rows['bindings'], **{key: bad}), ['a', 'b'])
            self.assertRaises(ValueError, read.check_binding, {k: v for k, v in self.rows['bindings'].items() if k != key}, ['a', 'b'])

    def test_lane_lists(self):
        read.check_lanes(['a', 'b'])
        for bad in ([], ['a', 'a'], ['a', 'UNASSIGNED']):
            self.assertRaises(ValueError, read.check_lanes, bad)


class Read(selfcheck.Example):
    """The shipped checks run here too, so they run on every pull request."""

    def refund(self, **change):
        self.rows['refunds'] = dict(rail='demo', settlement_receipt_id='test', lane='a', currency='USD', period='2026-12',
                                    minor=3, standing='OWED', refund_receipt_ref='rr', **change)

    def test_failed_work_is_not_accepted_work(self):
        self.rows['bindings']['outcome'] = 'FAILED'
        r = self.run_read()
        self.assertEqual((r['accepted_task_receipts'], r['acceptances_not_counted']), (0, ['id']))

    def test_reviewer_of_the_same_lane_is_refused(self):
        self.rows['acceptances']['reviewer_lane_id'] = 'a'
        self.assertRaises(ValueError, self.run_read)

    def test_refund_owed_lowers_the_net(self):
        self.refund()
        self.assertEqual(self.run_read()['observed_flows'][0]['partial_net_minor'], -5)

    def test_returned_refund_needs_its_transfer(self):
        self.refund(return_ref='')
        self.rows['refunds']['standing'] = 'RETURNED'
        self.assertRaises(ValueError, self.run_read)

    def test_one_transfer_cannot_return_two_refunds(self):
        row = dict(rail='demo', lane='a', currency='USD', period='2026-12', minor=3, standing='RETURNED',
                   refund_receipt_ref='rr', return_ref='0x1')
        src = dict(lanes=['a'], bindings=[], invoice_controls=[], verified_usage=[],
                   refunds=[dict(row, settlement_receipt_id=i) for i in 'xy'])
        self.assertRaises(ValueError, read.flows, src, [])


class Gate(unittest.TestCase):
    def test_rail_alone_is_never_production(self):
        r = report.report(replay([(2, 'tx1', 500)]), ['a'])
        self.assertFalse(r['production'])
        self.assertIn('REFUND_RETURNS_VERIFIED', r['failed_predicates'])
        self.assertIn('WORKER_USAGE_BOUND', r['failed_predicates'])
        self.assertIsNone(r['lanes']['a']['monthly_gap'])

    def test_production_stays_false_on_the_most_favourable_input(self):
        rail_ = dict(replay([]), eligible_for_close=True)
        state = dict(observed_flows=[dict(lane='a')], bound_events=1, accepted_task_receipts=1, external_net=0)
        r = report.report(rail_, ['a'], state)
        self.assertIs(r['production'], False)
        self.assertEqual(r['failed_predicates'], ['PRODUCTION_DISPOSITION_VERIFIED'])

    def test_caller_cannot_supply_a_disposition(self):
        self.assertRaises(TypeError, report.report, replay([]), ['a'], None, dict(decision='ALLOW', receipt_ref='x'))

    def test_ineligible_rail_and_foreign_lane_are_named(self):
        state = dict(observed_flows=[dict(lane='foreign')], bound_events=1, accepted_task_receipts=1, external_net=0)
        failed = report.report(dict(replay([]), broken_links=[5]), ['a'], state)['failed_predicates']
        self.assertIn('RAIL_ELIGIBLE_FOR_CLOSE', failed)
        self.assertIn('EVERY_LANE_KNOWN', failed)


if __name__ == '__main__':
    unittest.main()
