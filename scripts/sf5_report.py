"""SF-5 state report: what the record supports, and what still keeps it from production.

A reader, never a grant: `production` is always False here, whatever it is passed.
Its inputs come from the caller, so it cannot authenticate them. Activation is a
separate act by the owner of the verified records. It takes the output of sf5_rail.replay and, where the
owner of the authenticated records has run it, sf5_read.read_state. The
named predicates say what is still missing. An unknown is reported as unknown,
never as zero.
"""
SOURCES = {'external': ['SF-1', 'SF-2', 'SF-3'], 'internal': ['SF-4']}


def predicates(rail, lanes, state):
    """What production reporting needs. True means the input shows it, not that it was verified."""
    flows = state['observed_flows'] if state else []
    return {
        'RAIL_REPLAYED': bool(rail and rail['entries']),
        'RAIL_ELIGIBLE_FOR_CLOSE': bool(rail) and rail['eligible_for_close'] is True,
        'EVERY_SETTLEMENT_HAS_AN_AMOUNT': bool(rail) and not rail['amount_missing'],
        'REFUNDS_UNDISPUTED': bool(rail) and not rail['disputed_refund_sources'],
        'REFUND_RETURNS_VERIFIED': bool(rail) and (rail['refund_returns_verified'] is True or not rail['refund_records']),
        'WORKER_USAGE_BOUND': bool(state and state['bound_events']),
        'INDEPENDENT_ACCEPTANCE_RECORDED': bool(state and state['accepted_task_receipts']),
        'NO_UNASSIGNED_USAGE': bool(flows) and all(r['lane'] != 'UNASSIGNED' for r in flows),
        'EVERY_LANE_KNOWN': bool(flows) and all(r['lane'] in lanes for r in flows),
        'PAYER_INDEPENDENCE_VERIFIED': bool(state) and state['external_net'] is not None,
        'PRODUCTION_DISPOSITION_VERIFIED': False,  # nothing here can verify one
    }


def report(rail, lanes, state=None):
    checks = predicates(rail, lanes, state)
    failed = [name for name, held in checks.items() if not held]
    rows = {}
    for lane in lanes:
        observed = [r for r in state['observed_flows'] if r['lane'] == lane] if state else []
        rows[lane] = dict(observed_flows=observed, monthly_gap=None,
                          gap_basis='partial observations' if observed else 'no authenticated usage, revenue or acceptance bound to this lane',
                          expected_to_close=SOURCES)
    return dict(schema='stegverse.sf5.state-report/v1', production=False, failed_predicates=failed,
                predicates=checks, lanes=rows, month_closed=False, authority_effect='NONE',
                rail=None if rail is None else dict(
                    settled_records=rail['settled_records'], gross_observed_micro_usdc=rail['gross_observed_micro_usdc'],
                    refunds_owed_micro_usdc=rail['refundable_micro_usdc'], refund_sources=rail['refund_sources'],
                    amount_missing=rail['amount_missing'], external_net_micro_usdc=None))


def main(argv=None):
    import argparse, json
    from datetime import datetime
    from pathlib import Path
    if __package__:
        from . import sf5_rail
    else:
        import sf5_rail
    p = argparse.ArgumentParser(description='SF-5 report over a published chain export. Reads files only.')
    for name in ('export', 'manifest', 'dcac', 'dcac-head', 'start', 'end'):
        p.add_argument('--' + name, required=True)
    p.add_argument('--lane', action='append', required=True)
    a = p.parse_args(argv)
    rail = sf5_rail.replay(Path(a.export).read_bytes(), json.loads(Path(a.manifest).read_text()),
                           json.loads(Path(a.dcac).read_text()), a.dcac_head,
                           datetime.fromisoformat(a.start), datetime.fromisoformat(a.end))
    print(json.dumps(report(rail, a.lane), indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
