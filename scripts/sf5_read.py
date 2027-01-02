"""Read-only SF-5 joins. Call only from the owner of the authenticated inputs.

The custody export verifies retention. verify_origin is the existing owner's
independent trust decision for each exact evidence item, including the task
scope, provider control, payer, currency, period, and effective fence.
There is no default allow, authority transition, projection write or scheduler.
"""
from collections import Counter, defaultdict

if __package__:
    from . import estimate_worker_cost_basis as estimator
else:
    import estimate_worker_cost_basis as estimator

# Outcomes an acceptance may count. An accepted failure is a true record, not an accepted task.
ACCEPTABLE_OUTCOMES = ('COMPLETED', 'SUCCEEDED')


def require(ok):
    if not ok: raise ValueError('Missing or conflicting evidence')

def unique(rows,fields):
    result={}
    for r in rows:
        k=tuple(r[f] for f in fields)
        require(all(k) and result.setdefault(k,r)==r)
    return result

def check_lanes(lanes):
    require(lanes and len(set(lanes)) == len(lanes) and 'UNASSIGNED' not in lanes)


def check_binding(b, lanes):
    """One binding's own fields. A writer must hold the same rule: a retained row cannot be corrected."""
    require(all(b.get(k) for k in ('event_id', 'claim_fence_ref', 'commit_sha', 'source_evidence_digest',
                                   'organization_receipt_ref', 'outcome')) and b.get('lane_id') in lanes)


def check_acceptance(a, b, lanes):
    """One acceptance against the binding it names."""
    require(a.get('decision') == 'ACCEPTED' and a.get('reviewer_id')
            and a['reviewer_id'] != b['worker_id'] and a.get('receipt_ref'))
    # No lane verifies its own exercise: another worker of the same lane is not independent.
    require(a.get('reviewer_lane_id') in lanes and a['reviewer_lane_id'] != b['lane_id'])
    require(all(a.get(k) == b[k] for k in ('event_id','goal_id','task_id','commit_sha','source_evidence_digest','claim_fence_ref')))


def reconcile(src):
    # Per invoice, not per month: one account can be invoiced more than once in a period.
    fields=['provider','account','currency','period','invoice_ref']
    controls=unique(src['invoice_controls'],fields)
    rows=unique(src['verified_usage'],['provider','account','provider_usage_id'])
    sums=Counter()
    for r in rows.values():
        require(type(r['minor'])==int and r['minor']>=0 and r['receipt_ref'] and r.get('invoice_ref'))
        sums[tuple(r[f] for f in fields)]+=r['minor']
    require(set(sums)==set(controls))
    for key,r in controls.items():
        require(type(r['minor'])==int and r['minor']==sums[key])
    return [dict(zip(fields,k),minor=v) for k,v in sorted(sums.items())]

def allocation(src,ev):
    # Only preverified exports. This routine checks joins and control totals, not signatures.
    reconcile(src)
    by_id={x['event_id']:x for x in ev}
    out=Counter()
    for r in unique(src['verified_usage'],['provider','account','provider_usage_id']).values():
        e=by_id.get(r.get('event_id'))
        lane='UNASSIGNED'
        if e is not None and e['lane_id']:
            require(r.get('claim_fence_ref')==e['claim_fence_ref'] and r.get('task_id')==e['task_id'])
            lane=e['lane_id']
        category='FAILED_OR_CANCELLED' if e and e['outcome'] in ('FAILED','CANCELLED') else 'OTHER_OR_UNKNOWN'
        out[lane,r['currency'],r['period'],category]+=r['minor']
    return [dict(lane=l,currency=c,period=p,category=k,minor=n) for (l,c,p,k),n in sorted(out.items())]

def flows(src,ev):
    # Inputs must be verified by native owners before this function. No self-issued evidence.
    buckets=defaultdict(Counter)
    linked={e['event_id']:e for e in ev if e.get('lane_id')}
    for b in src['bindings']:
        e=linked[b['event_id']]
        require(b['source_evidence_digest']==e['source_evidence_digest'] and b['organization_receipt_ref'])
    for r in allocation(src,ev):
        buckets[r['lane'],r['period'],r['currency']]['usage']+=r['minor']
    for s in unique(src.get('settlements',[]),['rail','receipt_id']).values():
        require(s['status']=='SETTLED' and s['evidence_digest'] and type(s['minor']) is int and s['minor']>0)
        lane=s['lane']
        require(lane in src['lanes'] and s['currency'] and s['period'])
        key=(lane,s['period'],s['currency'])
        if s['kind']=='external':
            require(s['nonprincipal_ref'] and s['fee_receipt'] and type(s['fee']) is int and 0<=s['fee']<=s['minor'])
            buckets[key]['external_after_fee']+=s['minor']-s['fee']
        else:
            require(s['kind']=='internal' and s['from_lane'] in src['lanes'] and s['from_lane']!=lane)
            buckets[key]['internal_in']+=s['minor']
            buckets[s['from_lane'],*key[1:]]['internal_out']+=s['minor']
    returns=set()
    for r in unique(src.get('refunds',[]),['rail','settlement_receipt_id']).values():
        # One row per refunded settlement. It counts against the lane whether owed or returned.
        require(r['lane'] in src['lanes'] and r['currency'] and r['period'] and type(r['minor']) is int and r['minor']>0)
        require(r['standing'] in ('OWED','RETURNED') and r['refund_receipt_ref'])
        if r['standing']=='RETURNED':
            require(r['return_ref'] and (r['rail'],r['return_ref']) not in returns)
            returns.add((r['rail'],r['return_ref']))
        buckets[r['lane'],r['period'],r['currency']]['refund_'+r['standing'].lower()]+=r['minor']
    out=[]
    for (lane,period,currency),v in sorted(buckets.items()):
        out.append(dict(lane=lane,period=period,currency=currency,observed_minor=dict(v),
            partial_net_minor=v['external_after_fee']+v['internal_in']-v['internal_out']-v['usage']-v['refund_owed']-v['refund_returned'],
            complete_month_gap=None))
    return out


def read_state(custody, root, batch_id, observations, lanes, verify_origin):
    """Use organization_batch_custody.export_batch in the resident process.

    A canonical-json item of type sf5.<collection> holds one record.
    Others stay opaque. The owner verifies each record against retained
    evidence, never a boolean embedded in that record.
    """
    envelope = custody.export_batch(root, batch_id)
    require(envelope['schema'] == 'stegverse.master-records.organization-batch-submission/v1')
    batch = envelope['batch']
    org = envelope['organization_receipts']
    source = envelope['source_receipts']
    require(batch['batch_id'] == batch_id and len(org) == len(source) > 0)
    require([r['receipt_sha256'] for r in org] == batch['ordered_receipt_hashes'])
    require(len(set(batch['ordered_receipt_hashes'])) == len(org))
    tables = {k: [] for k in ('bindings', 'invoice_controls', 'verified_usage',
                              'settlements', 'refunds', 'acceptances')}
    check_lanes(lanes)
    for position, (receipt, transition) in enumerate(zip(org, source)):
        require(receipt['source_transition_id'] == transition['transition_id'])
        if transition['schema'] != 'stegverse.canonical-state-transition-receipt/v1':
            continue
        for item in transition['required_evidence_manifest']:
            kind = item['evidence_type']
            if not kind.startswith('sf5.'):
                continue
            table = kind[4:]
            require(table in tables and item['encoding'] == 'canonical-json')
            require(verify_origin(receipt, transition, item) is True)
            row = dict(item['content'])
            if table == 'bindings':
                require(row['organization_receipt_ref'] in batch['ordered_receipt_hashes'][:position])
            tables[table].append(row)

    obs = unique(observations['records'], ['goal_id','task_id','worker_id','transition_id','transition_sequence','heartbeat_epoch'])
    events = unique(tables['bindings'], ['event_id'])
    for b in events.values():
        key = tuple(b[k] for k in ('goal_id','task_id','worker_id','transition_id','transition_sequence','heartbeat_epoch'))
        check_binding(b, lanes)
        require(key in obs)
        require(obs[key]['external_entity_job_ref'] == b['event_id'])
    for u in tables['verified_usage']:
        if u.get('event_id'):
            require((u['event_id'],) in events)
    accepted, not_counted = set(), []
    for a in unique(tables['acceptances'], ['acceptance_id']).values():
        b = events[(a['event_id'],)]
        check_acceptance(a, b, lanes)
        if b['outcome'] in ACCEPTABLE_OUTCOMES:
            accepted.add((b['goal_id'], b['task_id']))
        else:
            not_counted.append(a['acceptance_id'])
    rows = flows(dict(tables, lanes=lanes), list(events.values()))
    return dict(batch_id=batch_id, observed_flows=rows, bound_events=len(events),
                accepted_task_receipts=len(accepted), acceptances_not_counted=sorted(not_counted), worker_basis=estimator.build(observations),
                month_closed=False, external_net=None, authority_effect='NONE')


def deliver_work(custody, transition, binding, usage, controls, acceptances, observations,
                 lanes, verify_authority, verify_origin):
    """Deliver a binding or list of bindings with complete invoice controls.

    The resident owner supplies canonical_state_transition_custody, its existing
    transition context including the supplied writer hb_epoch, a verifier of that exact submission and an independent
    verifier for the original evidence. Never infer trust from exported fields.
    A returned native boundary is not a successful delivery.
    """
    import hashlib
    import json

    def encode(row):
        return json.dumps(row, sort_keys=True, separators=(',', ':'), ensure_ascii=False,
                          allow_nan=False).encode()

    def snapshot(row):
        return json.loads(encode(row))

    context = snapshot(transition)
    # The carrier supplies its epoch, distinct from historical worker evidence.
    require(type(context.get('hb_epoch')) is int and context['hb_epoch'] >= 0)
    require(context['transition_id'] and context['recorded_at']
            and context['governance_decision_ref_where_applicable'])
    require('required_evidence_manifest' not in context)
    data = snapshot(dict(bindings=binding if isinstance(binding, list) else [binding], verified_usage=usage,
                         invoice_controls=controls, acceptances=acceptances))
    check_lanes(lanes)
    fields = ('goal_id', 'task_id', 'worker_id', 'transition_id', 'transition_sequence', 'heartbeat_epoch')
    unique(observations['records'], fields)
    events = unique(data['bindings'], ['event_id'])
    require(events and len(events) == len(data['bindings']))
    for b in events.values():
        check_binding(b, lanes)
        require(b['worker_id'] and all(b[k] is not None for k in fields))
        matches = [x for x in observations['records'] if x.get('external_entity_job_ref') == b['event_id']]
        require(len(matches) == 1 and all(matches[0][k] == b[k] for k in fields))
    subject = context['subject_or_correlation_id']
    require(subject and (len(events) > 1 or subject == data['bindings'][0]['task_id']))
    require({(u['event_id'],) for u in data['verified_usage']} == set(events))
    require({(a['event_id'],) for a in data['acceptances']} == set(events))
    for u in data['verified_usage']:
        b = events[(u['event_id'],)]
        require(u['task_id'] == b['task_id'] and u['claim_fence_ref'] == b['claim_fence_ref'])
    reconcile(data)
    for a in unique(data['acceptances'], ['acceptance_id']).values():
        check_acceptance(a, events[(a['event_id'],)], lanes)
    items = {}
    for table, rows in data.items():
        for row in rows:
            digest = hashlib.sha256(encode(row)).hexdigest()
            key = 'sf5.' + table + '.' + digest
            items[key] = dict(evidence_id=key, evidence_type='sf5.' + table,
                              origin_transition_id=context['transition_id'],
                              encoding='canonical-json', sha256=digest, content=row)
    manifest = [items[key] for key in sorted(items)]
    require(verify_authority(snapshot(context), snapshot(manifest)) is True)
    for item in manifest:
        require(verify_origin(None, snapshot(context), snapshot(item)) is True)
    writer_epoch = context.pop('hb_epoch')
    receipt = custody.build_state_receipt(required_evidence_manifest=snapshot(manifest), **snapshot(context))
    require(receipt['schema'] == 'stegverse.canonical-state-transition-receipt/v1')
    require(all(receipt[k] == v for k, v in context.items()))
    require(encode(receipt['required_evidence_manifest']) == encode(manifest))
    return custody.submit_state_receipt(receipt, hb_epoch=writer_epoch)
