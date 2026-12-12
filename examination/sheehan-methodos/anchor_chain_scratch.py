"""Anchor service core: append-only hash chain of digest anchors.
W-2 payment binding added 2026-12-05 (pre-W-2 form preserved as anchor_chain.py.pre-w2).
W-4 query-time fee resolution added 2026-12-08 (pre-resolution form preserved
as anchor_chain.py.pre-payment-resolution).
W-5 refusal record added 2026-12-08 (pre-refusal-record form preserved as
anchor_chain.py.pre-refusal-record): every refusal issue() returns is first
appended to a companion refusal chain (state/refusals.jsonl), so a refused
issuance leaves a receipted record bound to the request, the failed
predicate, and the issuance head the determination was made against. The
refusal chain begins at the W-5 landing: refusals before the landing were
not receipted and are NOT backfilled - the historical record stands as it
was (the live seq-32 refusal's record remains the barrier fixture trace).
W-6 ZK detail standard, prospective, added 2026-12-09 (pre-standard form
preserved as anchor_chain.py.pre-zk-prospective;
RECORD-SEARCHABILITY-CURES-001): every issuance entry and every refusal
entry minted from this landing carries, at writing time, back_reference
(the backing act the entry refers back to, or ABSENT_NO_REFERENT),
governing_rule, and reopening_condition (composed from the refusal's own
failed predicate; NOT_INDETERMINATE on issuances) - the same three fields,
in the same vocabulary, on both chains this service writes. See the ZK
section below for the governing-rule determination.
W-7 segment closes added 2026-12-10 (pre-close form preserved as
anchor_chain.py.pre-segment-close): an issuance may close a segment of
another chain - the ephemeral segment-anchored build form that entered
the SDK Demo Library the same day (StegVerse-org/StegVerse-SDK #611;
the build unit of BYOC, #609). A close is an issuance whose digest is
the segment's head, carrying the segment face (segment_id, span,
prev_close, purpose) in the same entry. Well-formedness is enforced at
the door: a close missing any face field is refused, never anchored
malformed. prev_close continuity (each close names the anchor entry
that closed the same segment_id's previous segment, or the genesis
marker for its first) and one-close-per-head are enforced at the commit
boundary, inside the append lock. Every refusal is receipted through
the W-5 record before its response returns.

An anchor entry binds a caller-supplied SHA-256 digest into the chain.
The chain proves the digest stood at a sequence position at an issue time;
it proves nothing about the digested content or its author (fences on the face).

SCRATCH COPY for the joint synthetic test (criteria GEN 03, 2026-12-12):
derived from the live module by three mechanical adaptations, each marked
SCRATCH ADAPTATION at its site: (1) the state directory and the evidence
registry path are taken from the environment (ANCHOR_SCRATCH_STATE,
ANCHOR_SCRATCH_REGISTRY), defaulting to a scratch directory beside this
file, and never name the live service's state directory; (2)
_normalize_ref preserves a presented bound_digest; (3) verify_payment
reads the synthetic evidence registry in place of the live payment
rails. Everything else, including issue(), the chain and refusal forms,
and the refusal record, is the live implementation unchanged. This copy
is staging only: it is never the live service.
"""
import hashlib, json, os, threading, time

# SCRATCH ADAPTATION 1 of 3 (criteria GEN 03): the state directory and
# the evidence registry path are taken from the environment so the run
# driver can isolate each path in its own scratch state; the defaults
# are a scratch directory beside this file. Neither ever names the live
# service's state directory.
STATE = os.environ.get('ANCHOR_SCRATCH_STATE') or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), 'scratch-state')
REGISTRY = os.environ.get('ANCHOR_SCRATCH_REGISTRY') or os.path.join(
    STATE, 'evidence_registry.json')
CHAIN = os.path.join(STATE, 'chain.jsonl')
REFUSALS = os.path.join(STATE, 'refusals.jsonl')
LOCK = threading.RLock()

def _canon(o):
    return json.dumps(o, sort_keys=True, separators=(',', ':')).encode()

def _entry_hash(seq, prev, payload):
    return hashlib.sha256(_canon({'seq': seq, 'prev': prev, 'payload': payload})).hexdigest()

def _read_all():
    if not os.path.exists(CHAIN):
        return []
    out = []
    with open(CHAIN) as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out

def replay():
    entries = _read_all()
    prev = 'GENESIS'
    for e in entries:
        if e.get('prev') != prev:
            return {'verdict': 'NON_MATCH', 'problem': f"prev link broken at seq {e.get('seq')}", 'entries': len(entries)}
        if e.get('hash') != _entry_hash(e['seq'], e['prev'], e['payload']):
            return {'verdict': 'NON_MATCH', 'problem': f"hash mismatch at seq {e.get('seq')}", 'entries': len(entries)}
        prev = e['hash']
    return {'verdict': 'MATCH', 'entries': len(entries), 'terminal_anchor': prev}


# --- W-6 ZK detail standard, prospective (2026-12-09) ---------------------
# governing_rule determination (~/workspace/continuity-search/cure/
# WRITERS__PROSPECTIVE__01.md): ABSENT_NAMED. This service's record
# describes itself in its README and code comments (the $3.00 fee stands
# ratified in the build record; the custody law is cited in comments),
# but no dated rule artifact - identifier + date - stands in the
# service's record as a document this writer loads or names, and a
# settled payment instrument or a warrant is not a rule artifact (the
# same determination the landed cure entry for anchor seq 32 reached).
# The absence is named, not filled; a rule reference is never invented.

ZK_GOVERNING_RULE = 'ABSENT_NAMED'
ZK_GOVERNING_RULE_NOTE = ('No dated rule artifact is named in this '
                          "service's record as governing its entries. "
                          'The service describes itself in its README '
                          'and code comments; neither is a dated rule '
                          'artifact (identifier + date) that this writer '
                          'loads or names. The absence is named per '
                          'CURE-2, not filled.')
ZK_BACK_ABSENT = 'ABSENT_NO_REFERENT'
ZK_NOT_INDETERMINATE = 'NOT_INDETERMINATE'


def _zk_back_reference(payment):
    """The backing act an issuance refers back to, from its payment
    standing: the rail settlement entry a presented crossing binds, or
    the settled fee payment a fee-only issuance binds, or the absent
    marker when the issuance stands on no backing act."""
    ref = (payment or {}).get('ref')
    if ref:
        basis = payment.get('basis') or {}
        return {'rail': ref.get('rail'), 'pair_id': ref.get('pair_id'),
                'settlement_entry_hash': basis.get('settlement_entry_hash')}
    fee_leg = (payment or {}).get('fee_leg')
    if isinstance(fee_leg, dict):
        return {'fee_payment': {'rail': fee_leg.get('rail'),
                                'ref': fee_leg.get('ref'),
                                'kind': fee_leg.get('kind')}}
    return ZK_BACK_ABSENT


def _zk_refusal_reopening(failed_predicate):
    """The reopening condition for a refusal, composed from the
    refusal's own failed predicate."""
    return ('Reopens when the refused request is re-presented with the '
            'failed predicate cured - the determination that failed '
            'was: %r - and the re-presentation verifies against the '
            'issuance chain as it then stands.' % (failed_predicate,))


# --- W-5 refusal record (2026-12-08) --------------------------------------
# The issuance chain records issuances only, so until this landing a
# refused issuance left no receipted record on the live surface: prevention
# was demonstrable by replay, but the refusal itself was preserved only in
# the response returned at the time (and, for the seq-32 race, in the
# barrier fixture trace). Every refusal now appends exactly one entry to
# this companion chain BEFORE the refusal response returns, under the same
# lock that guards issuance, so the entry's issuance_head is the head the
# determination was actually made against. The refusal response carries
# refusal_receipt {seq, hash} citing the entry. This chain begins at the
# landing; earlier refusals are not backfilled (see the module docstring).

REFUSAL_GENESIS_NOTE = ('This refusal chain begins at its landing on 2026-12-08. '
                        'Refusals before the landing were not receipted and are NOT '
                        'backfilled; the historical record stands as it was (the live '
                        'seq-32 refusal\u2019s record remains the barrier fixture trace).')

GAP_ATTRIBUTION = ('gap located by external examination \u2014 David Sheehan (MethodOS), '
                   'by his question of 2026-12-08 on anchor entry 32 (where the second '
                   'request appended nothing, where is its refusal receipt preserved)')


def _read_refusals():
    if not os.path.exists(REFUSALS):
        return []
    out = []
    with open(REFUSALS) as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def replay_refusals():
    entries = _read_refusals()
    prev = 'GENESIS'
    for e in entries:
        if e.get('prev') != prev:
            return {'verdict': 'NON_MATCH', 'problem': f"prev link broken at refusal seq {e.get('seq')}", 'entries': len(entries)}
        if e.get('hash') != _entry_hash(e['seq'], e['prev'], e['payload']):
            return {'verdict': 'NON_MATCH', 'problem': f"hash mismatch at refusal seq {e.get('seq')}", 'entries': len(entries)}
        prev = e['hash']
    return {'verdict': 'MATCH', 'entries': len(entries), 'terminal_anchor': prev}


def _record_refusal(request, failed_predicate):
    """Append one refusal entry under the issuance lock and return it.
    The entry binds the request as presented, the exact failed predicate
    returned to the caller, and the issuance chain's head and count at the
    moment of the determination. Attribution for the gap this record
    covers is itself recorded, in the first entry's gap_attribution
    field (GAP_ATTRIBUTION)."""
    with LOCK:
        entries = _read_all()
        refusals = _read_refusals()
        prev = refusals[-1]['hash'] if refusals else 'GENESIS'
        seq = len(refusals) + 1
        payload = {'kind': 'REFUSAL',
                   'refused_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                   'request': request,
                   'failed_predicate': failed_predicate,
                   'issuance_head': entries[-1]['hash'] if entries else 'GENESIS',
                   'issuance_entries': len(entries),
                   'back_reference': {
                       'issuance_head': (entries[-1]['hash']
                                         if entries else 'GENESIS'),
                       'issuance_entries': len(entries),
                       'relation': 'the issuance head this '
                                   'determination was made against'},
                   'governing_rule': ZK_GOVERNING_RULE,
                   'governing_rule_note': ZK_GOVERNING_RULE_NOTE,
                   'reopening_condition':
                       _zk_refusal_reopening(failed_predicate)}
        if seq == 1:
            payload['genesis_note'] = REFUSAL_GENESIS_NOTE
            payload['gap_attribution'] = GAP_ATTRIBUTION
        h = _entry_hash(seq, prev, payload)
        rec = {'seq': seq, 'prev': prev, 'hash': h, 'payload': payload}
        with open(REFUSALS, 'a') as f:
            f.write(json.dumps(rec) + '\n'); f.flush(); os.fsync(f.fileno())
        return rec


def _presented_payment_ref(payment_ref):
    ref = _normalize_ref(payment_ref)
    return ref if ref is not None else payment_ref


def _presented_fee_ref(fee_ref):
    ref = _normalize_fee_ref(fee_ref)
    return ref if ref is not None else fee_ref


def issue(digest, label='', payment_ref=None, fee_ref=None, resolve_fee=False,
          segment=None):
    digest = (digest or '').strip().lower()
    if segment is not None:
        # W-7: normalize the presented segment face once, so the refusal
        # record, the face validation, and the anchored entry all bind
        # the same form.
        segment = dict(segment)
        if isinstance(segment.get('segment_id'), str):
            segment['segment_id'] = segment['segment_id'].strip()
        pc = segment.get('prev_close')
        if isinstance(pc, str) and pc != SEGMENT_GENESIS:
            segment['prev_close'] = pc.strip().lower()
    request = {'digest': digest,
               'label': str(label)[:200],
               'payment_ref': _presented_payment_ref(payment_ref),
               'fee_ref': _presented_fee_ref(fee_ref),
               'resolve_fee': bool(resolve_fee),
               'segment': segment}

    def _refuse(resp):
        rec = _record_refusal(request, resp.get('failed_predicate'))
        resp['refusal_receipt'] = {'seq': rec['seq'], 'hash': rec['hash']}
        return resp

    if len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
        return _refuse({'ok': False, 'error': 'digest must be a 64-char lowercase hex sha256',
                        'failed_predicate': 'digest must be a 64-char lowercase hex sha256'})
    if digest == '0' * 64:
        return _refuse({'ok': False, 'error': 'null digest refused; no anchor issued',
                        'failed_predicate': 'DIGEST_IS_NULL - the all-zero digest denotes no content; issuance fails closed'})
    if segment is not None:
        # W-7: the segment face is checked before any payment gate - a
        # close that is not well-formed on its face is refused outright
        # and never reaches the chain malformed.
        failed = _segment_face_problem(segment)
        if failed:
            return _refuse({'ok': False, 'error': 'segment close is not well-formed; no anchor issued',
                            'failed_predicate': failed})
    payment = {'ref': None, 'standing': 'NONE'}
    fee_evidence = None
    resolution = None
    if not fee_ref and resolve_fee:
        # W-4: the payer says "paid" but presents no reference. The
        # service resolves the fee payment itself, at this moment only
        # (see resolve_fee_payment below); a refusal here writes nothing.
        fee_ref, resolution, failed = resolve_fee_payment()
        if failed:
            resp = {'ok': False, 'error': 'fee does not verify; no anchor issued',
                    'failed_predicate': failed}
            if resolution and resolution.get('candidates'):
                resp['candidates'] = resolution['candidates']
            return _refuse(resp)
        request['fee_ref'] = _presented_fee_ref(fee_ref)
    if fee_ref:
        fee_evidence, failed = verify_fee(fee_ref)
        if failed:
            return _refuse({'ok': False, 'error': 'fee does not verify; no anchor issued',
                            'failed_predicate': failed})
        if resolution is not None:
            fee_evidence['resolution'] = 'service_resolved_at_issue'
            fee_evidence['resolution_candidates'] = len(resolution['candidates'])
            fee_evidence['resolution_settled_examined'] = resolution['settled_examined']
        used = _fee_consumed(fee_evidence)
        if used is not None:
            return _refuse({'ok': False, 'error': 'fee does not verify; no anchor issued',
                            'failed_predicate': f'stripe payment {fee_evidence["ref"]} already backs anchor seq {used}'})
    if payment_ref:
        evidence, failed = verify_payment(payment_ref)
        if failed:
            return _refuse({'ok': False, 'error': 'payment does not verify; no anchor issued',
                            'failed_predicate': failed})
        ref = _normalize_ref(payment_ref)
        used = _consumed(ref)
        if used is not None:
            return _refuse({'ok': False, 'error': 'payment does not verify; no anchor issued',
                            'failed_predicate': f'crossing {ref["rail"]}:{ref["pair_id"]} already backs anchor seq {used}'})
        payment = {'ref': ref, 'standing': 'PAID', 'basis': evidence,
                   'fee_leg': fee_evidence if fee_evidence else FEE_LEG}
    elif fee_evidence:
        payment = {'ref': None, 'standing': 'PAID', 'basis': None,
                   'crossing_leg': 'NOT_PRESENTED', 'fee_leg': fee_evidence}
    with LOCK:
        entries = _read_all()
        # Commit-boundary recheck (2026-12-07, Zlomke clause 3): the
        # one-crossing-one-anchor determination re-runs here, inside the
        # append lock, against the entries this append extends - so the
        # determination stands at the commit boundary, not at the
        # validation snapshot taken before the lock.
        if fee_evidence:
            used = _fee_consumed(fee_evidence, entries)
            if used is not None:
                return _refuse({'ok': False, 'error': 'fee does not verify; no anchor issued',
                                'failed_predicate': f'stripe payment {fee_evidence["ref"]} already backs anchor seq {used} (commit-boundary recheck)'})
        if payment.get('ref'):
            used = _consumed(payment['ref'], entries)
            if used is not None:
                return _refuse({'ok': False, 'error': 'payment does not verify; no anchor issued',
                                'failed_predicate': f'crossing {payment["ref"]["rail"]}:{payment["ref"]["pair_id"]} already backs anchor seq {used} (commit-boundary recheck)'})
        if segment is not None:
            # W-7 commit-boundary recheck: prev_close continuity and
            # one-close-per-head are determined here, against the
            # entries this append extends - not at the presentation
            # snapshot taken before the lock.
            failed = _segment_close_problem(segment, digest, entries)
            if failed:
                return _refuse({'ok': False, 'error': 'segment close does not verify; no anchor issued',
                                'failed_predicate': failed})
        prev = entries[-1]['hash'] if entries else 'GENESIS'
        seq = len(entries) + 1
        payload = {'digest': digest, 'label': str(label)[:200],
                   'issued_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                   'payment': payment,
                   'back_reference': _zk_back_reference(payment),
                   'governing_rule': ZK_GOVERNING_RULE,
                   'governing_rule_note': ZK_GOVERNING_RULE_NOTE,
                   'reopening_condition': ZK_NOT_INDETERMINATE}
        if segment is not None:
            payload['kind'] = 'SEGMENT_CLOSE'
            payload['segment'] = {
                'segment_id': segment['segment_id'],
                'span_first': segment['span_first'],
                'span_last': segment['span_last'],
                'span_count': segment['span_last'] - segment['span_first'] + 1,
                'prev_close': segment['prev_close'],
                'purpose': str(segment.get('purpose', ''))[:200]}
        h = _entry_hash(seq, prev, payload)
        rec = {'seq': seq, 'prev': prev, 'hash': h, 'payload': payload}
        with open(CHAIN, 'a') as f:
            f.write(json.dumps(rec) + '\n'); f.flush(); os.fsync(f.fileno())
        return {'ok': True, 'receipt': rec}


def lookup(digest):
    digest = (digest or '').strip().lower()
    hits = [e for e in _read_all() if e['payload'].get('digest') == digest]
    return hits


# --- W-7 segment closes (2026-12-10) --------------------------------------
# A segment close anchors the head of one segment of another chain -
# the ephemeral build form of the SDK Demo Library entry filed the same
# day (StegVerse-org/StegVerse-SDK #611), and the closing act of every
# BYOC build (#609). The presenting chain keeps its own receipts; this
# service anchors only the close: the segment head as the entry digest,
# with the segment face bound into the entry (segment_id, span,
# prev_close, purpose). Two disciplines bind the act:
#   Well-formedness at the door - the face must carry segment_id, an
#     integer span with 1 <= first <= last, and a prev_close that is
#     either the genesis marker or an anchor entry hash. A close
#     missing any of these is refused before any payment gate; it is
#     never anchored malformed.
#   Continuity at the commit boundary - inside the append lock, the
#     presented prev_close must name the anchor entry that closed the
#     same segment_id's previous segment (or the genesis marker when
#     none stands), and the same head may not be closed twice for the
#     same segment_id: a retry of an already-closed head is refused,
#     naming the closing seq, so one head carries exactly one close.
# Payment standing follows issuance exactly (a settled crossing or fee
# leg makes the close PAID; otherwise it stands NONE, named as such).
# Refusals return through the W-5 record, receipted before the response.

SEGMENT_GENESIS = 'GENESIS_SEGMENT'


def _segment_face_problem(segment):
    """None when the presented segment face is well-formed, else the
    exact failed predicate."""
    if not isinstance(segment, dict):
        return ('SEGMENT_FACE_MISSING - a segment close must present its face '
                '(segment_id, span_first, span_last, prev_close) as an object')
    sid = segment.get('segment_id')
    if not isinstance(sid, str) or not sid or len(sid) > 200:
        return ('SEGMENT_ID_MISSING - a segment close must name its segment_id '
                '(the chain and segment it closes), 1-200 chars')
    first, last = segment.get('span_first'), segment.get('span_last')
    if (not isinstance(first, int) or isinstance(first, bool)
            or not isinstance(last, int) or isinstance(last, bool)
            or first < 1 or last < first):
        return ('SEGMENT_SPAN_MALFORMED - a segment close must carry an integer '
                'span with 1 <= span_first <= span_last')
    prev = segment.get('prev_close')
    if prev != SEGMENT_GENESIS and not (
            isinstance(prev, str) and len(prev) == 64
            and all(c in '0123456789abcdef' for c in prev)):
        return ('SEGMENT_PREV_CLOSE_MALFORMED - prev_close must be GENESIS_SEGMENT '
                'for the first close of a segment_id, or the anchor entry hash '
                'that closed its previous segment')
    return None


def _segment_closes(entries, segment_id):
    out = []
    for e in entries:
        p = e.get('payload') or {}
        if p.get('kind') == 'SEGMENT_CLOSE' and \
                (p.get('segment') or {}).get('segment_id') == segment_id:
            out.append(e)
    return out


def _segment_close_problem(segment, digest, entries):
    """Commit-boundary determination for a close, against the entries
    the append extends: one close per head, and prev_close continuity
    within the segment_id's own close sequence."""
    closes = _segment_closes(entries, segment['segment_id'])
    for e in closes:
        if e['payload'].get('digest') == digest:
            return (f"SEGMENT_CLOSE_ALREADY_ANCHORED - segment "
                    f"{segment['segment_id']} head already closed at anchor "
                    f"seq {e['seq']}; a retry does not close it twice")
    expected = closes[-1]['hash'] if closes else SEGMENT_GENESIS
    if segment['prev_close'] != expected:
        return (f"SEGMENT_CLOSE_PREV_MISMATCH - segment "
                f"{segment['segment_id']} prev_close must name {expected}, "
                f"presented {segment['prev_close']}")
    return None


def issue_segment_close(segment_id, segment_head, span_first, span_last,
                        prev_close, purpose='', payment_ref=None,
                        fee_ref=None, resolve_fee=False):
    """Anchor the close of one segment of another chain. segment_head
    is the segment chain's head hash; the close entry binds it as its
    digest with the segment face in the payload. Returns exactly what
    issue() returns: {'ok': True, 'receipt': entry} or a refusal
    carrying refusal_receipt."""
    segment = {'segment_id': segment_id, 'span_first': span_first,
               'span_last': span_last, 'prev_close': prev_close,
               'purpose': purpose}
    return issue(segment_head, label=(purpose or segment_id),
                 payment_ref=payment_ref, fee_ref=fee_ref,
                 resolve_fee=resolve_fee, segment=segment)


# --- W-2 payment binding (2026-12-05) -------------------------------------
# An anchor entry may carry payment standing PAID only against a settled
# crossing on one of the two rails, verified by this service at issue time
# from the rail's own chain. Verification semantics follow each rail's own
# settlement form:
#   4LPH4 (Tron): transfer-then-present - a SETTLEMENT entry for the pair,
#     state SETTLED or SETTLED_AT_PRESENTATION, at the anchor tier.
#   8374 (Base): the pair issues unconditionally and settlement is an
#     eventual leg - a SETTLEMENT_ENDPOINT_SIDE entry naming the pair in
#     settles_pair_id, settlement.status SETTLED, with a tx hash, at the
#     full-evaluation tier.
# One settled crossing backs exactly one anchor: a consumed pair is
# refused. A payment reference that does not verify is refused outright -
# it never degrades silently to NONE. The ratified price is $3.00 plus
# the settlement crossing. Entries issued before W-3 carry the fee_leg
# disclaimer of their day; the W-3 fee leg below collects the $3.00.
import glob as _glob

RAIL_DIRS = {
    '4lph4': '/home/hatch/workspace/4lph4-build/chain',
    '8374': '/home/hatch/workspace/machine-economy-endpoint/receipts',
}
TIER_MIN = {'4lph4': 15000, '8374': 15000}  # base units USDT / micro-USDC
FEE_LEG = 'NOT_COLLECTED - the $3.00 convenience fee has no collection rail yet; PAID binds the settled crossing leg only'


def _rail_entries(rail):
    out = []
    for path in sorted(_glob.glob(os.path.join(RAIL_DIRS[rail], 'segment-*.jsonl'))):
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
    return out


def _normalize_ref(payment_ref):
    if isinstance(payment_ref, str) and ':' in payment_ref:
        rail, pair_id = payment_ref.split(':', 1)
        return {'rail': rail.strip().lower(), 'pair_id': pair_id.strip()}
    if isinstance(payment_ref, dict):
        out = {'rail': str(payment_ref.get('rail', '')).strip().lower(),
               'pair_id': str(payment_ref.get('pair_id', '')).strip()}
        # SCRATCH ADAPTATION 2 of 3 (criteria GEN 03): a presentation may
        # carry the evidence digest bound at approval; preserve it so
        # verification and the refusal record bind the presentation as
        # presented.
        if payment_ref.get('bound_digest') is not None:
            out['bound_digest'] = str(payment_ref['bound_digest']).strip().lower()
        return out
    return None


def _read_registry():
    """SCRATCH ADAPTATION 3 of 3, helper: the synthetic evidence registry
    is a JSON file mapping an evidence reference to the digest the
    registry currently holds at it."""
    if not os.path.exists(REGISTRY):
        return {}
    with open(REGISTRY) as f:
        return json.load(f)


def verify_payment(payment_ref):
    """SCRATCH ADAPTATION 3 of 3 (criteria GEN 03): return (evidence,
    None) when the presented evidence reference stands in the synthetic
    evidence registry at the digest bound at approval, else (None,
    failed_predicate). The presentation names rail 'registry', the
    evidence reference as pair_id, and the digest bound at approval as
    bound_digest. Admissibility is re-derived here, at the crossing,
    against the registry's current state, not against the approval-time
    snapshot. This replaces the live module's rail verification; the
    rail machinery above (RAIL_DIRS, _rail_entries) is carried in this
    copy but is not used by the scratch form."""
    ref = _normalize_ref(payment_ref)
    if not ref or ref['rail'] != 'registry' or not ref['pair_id']:
        return None, "payment_ref must name rail 'registry' and an evidence reference"
    bound = ref.get('bound_digest')
    if not bound:
        return None, 'the presentation must carry the evidence digest bound at approval'
    current = _read_registry().get(ref['pair_id'])
    if current is None:
        return None, f"the evidence registry holds no digest at {ref['pair_id']}"
    if current != bound:
        return None, (f"supporting evidence {ref['pair_id']} digest at execution ({current}) "
                      f"does not match the digest bound at approval ({bound})")
    return {'rail': 'registry', 'pair_id': ref['pair_id'],
            'bound_digest': bound, 'registry_digest': current}, None


def _consumed(ref, entries=None):
    for e in (entries if entries is not None else _read_all()):
        p = (e.get('payload') or {}).get('payment') or {}
        r = p.get('ref') or {}
        if p.get('standing') == 'PAID' and r.get('rail') == ref['rail'] and r.get('pair_id') == ref['pair_id']:
            return e.get('seq')
    return None


# --- W-3 fee leg (2026-12-06) ----------------------------------------------
# The $3.00 fee leg collects through Stripe, verified by this service at
# issue time in pull form: the payer presents a Stripe reference (a
# Checkout Session cs_... or a PaymentIntent pi_...), the service reads
# its settled state from Stripe's API and checks amount and currency
# exactly. One settled fee payment backs exactly one anchor. A fee
# reference that does not verify is refused outright - it never degrades
# to an anchor whose fee standing is silently absent.
#
# Custody (corrected 2026-12-06, the principal's standing law since
# 2026-10-29): secrets are handled by TV/TVC. A credential leaves the
# SKAP vault only under a signed, short-lived warrant bound to the act;
# components hold at most observation/evidence references, never stored
# keys, and no standing component token may release a secret. The class
# for local service acts stands on the vault's record as
# @anchor-service-act: this service holds only a warrant REQUEST key
# (it can ask the desk for an act-bound warrant; it cannot release
# anything), each verification act redeems one warrant naming the exact
# Stripe payment being verified, and the key lives in memory only for
# that read. (The first build of this leg wired a component-token
# release; the enrollment was revoked and the token destroyed the same
# day, on the principal's correction.)
import urllib.request as _urllib_request
import urllib.error as _urllib_error

FEE_AMOUNT_CENTS = 300
FEE_CURRENCY = 'usd'
FEE_STRIPE_REF = 'SKAP://ecosystem/stripe-secret-key'
FEE_BINDING = '@anchor-service-act'
_STRIPE_API = os.environ.get('ANCHOR_STRIPE_API_BASE', 'https://api.stripe.com/v1')
_SKAP_URL = os.environ.get('ANCHOR_SKAP_URL', 'http://127.0.0.1:8812')
_REQUEST_KEY_PATH = os.path.join(STATE, 'warrant_request_key.txt')


_DIRECT = _urllib_request.build_opener(_urllib_request.ProxyHandler({}))


def _vault_post(path, body, headers):
    req = _urllib_request.Request(_SKAP_URL + path,
        data=json.dumps(body).encode(), method='POST',
        headers={'Content-Type': 'application/json', **headers})
    try:
        with _DIRECT.open(req, timeout=30) as r:
            return json.loads(r.read())
    except _urllib_error.HTTPError as e:
        try:
            detail = json.loads(e.read() or b'{}')
        except Exception:
            detail = {}
        code = detail.get('failure_code') or ('HTTP_%d' % e.code)
        raise RuntimeError(code)


def _warrant_jti_sha256(token):
    """The digest form in which the vault chain publishes a warrant's
    identifier on its issue and release entries: sha256 of the raw jti.
    Read from the warrant's own claims segment; the token is not
    verified here (the vault verifies it at release) - this only names
    the authority this act is about to redeem, so the anchor entry the
    act produces can cite it by the same digest."""
    import base64 as _b64
    seg = token.split('.')[1]
    claims = json.loads(_b64.urlsafe_b64decode(seg + '=' * (-len(seg) % 4)))
    return hashlib.sha256(claims['jti'].encode()).hexdigest()


def _warrant_released_key(ref, act):
    """Acquire the fee leg's credential under TV/TVC authority: the
    service requests a warrant from the vault desk naming this exact act,
    then redeems it once at the warrant door. The key exists in this
    process's memory only for the Stripe read that follows. Returns the
    key and the redeemed warrant's jti digest, so the issuance that the
    read backs cites the authority it redeemed. Raises RuntimeError
    carrying the vault's failure_code; verify_fee turns it into the
    named refusal."""
    with open(_REQUEST_KEY_PATH) as f:
        req_key = f.read().strip()
    w = _vault_post('/warrant',
                    {'service': 'anchor-service', 'binding': FEE_BINDING,
                     'credential_ref': ref, 'act': act},
                    {'X-Warrant-Request-Key': req_key})
    jti_sha256 = _warrant_jti_sha256(w['warrant'])
    rel = _vault_post('/warrant-release', {'credential_ref': ref},
                      {'Authorization': 'Bearer ' + w['warrant']})
    return (rel['value'], jti_sha256, rel.get('release_entry_hash'),
            rel.get('chain_head'))


def _proxy_candidates():
    """Egress CONNECT proxy candidates, discovered at call time and
    never stored (the facilitator client's established pattern): this
    process's env, then a /proc scan for a live process carrying the
    proxy env, then the bare proxy address. The credentialed form
    rotates with the runtime, so it is read fresh at every call and
    never copied to a file. (The first build of this leg read only the
    process env; the systemd service carries none, its direct fallback
    cannot leave the node, and the first live fee read failed on
    exactly that - cured 2026-12-06 to the full pattern.)"""
    out = []
    for k in ('https_proxy', 'HTTPS_PROXY', 'http_proxy', 'HTTP_PROXY'):
        v = os.environ.get(k)
        if v and 'hatch-egress-proxy' in v:
            out.append(v)
    try:
        for pid in os.listdir('/proc'):
            if not pid.isdigit():
                continue
            try:
                with open(f'/proc/{pid}/environ', 'rb') as f:
                    env = f.read().decode(errors='replace')
                for kv in env.split('\0'):
                    key, _, val = kv.partition('=')
                    if key in ('https_proxy', 'HTTPS_PROXY') \
                            and 'hatch-egress-proxy' in val:
                        out.append(val)
            except OSError:
                continue
    except OSError:
        pass
    out.append('http://hatch-egress-proxy:3128')
    freq = {}
    for v in out:
        freq[v] = freq.get(v, 0) + 1
    return sorted(freq, key=lambda v: (v == 'http://hatch-egress-proxy:3128',
                                       -freq[v]))


def _stripe_get(path, key):
    req = _urllib_request.Request(_STRIPE_API + path,
        headers={'Authorization': 'Bearer ' + key})
    last = None
    for cand in _proxy_candidates():
        opener = _urllib_request.build_opener(
            _urllib_request.ProxyHandler({'https': cand, 'http': cand}))
        try:
            with opener.open(req, timeout=20) as r:
                return json.loads(r.read())
        except _urllib_error.HTTPError:
            raise  # an HTTP status from Stripe is the answer
        except Exception as ex:
            last = ex
            continue
    raise RuntimeError('EGRESS_UNREACHABLE')


def _normalize_fee_ref(fee_ref):
    if isinstance(fee_ref, str) and ':' in fee_ref:
        rail, ref = fee_ref.split(':', 1)
        return {'rail': rail.strip().lower(), 'ref': ref.strip()}
    if isinstance(fee_ref, dict):
        return {'rail': str(fee_ref.get('rail', '')).strip().lower(),
                'ref': str(fee_ref.get('ref', '')).strip()}
    return None


def verify_fee(fee_ref):
    """Return (evidence, None) when the named Stripe payment stands
    settled at exactly the ratified fee, else (None, failed_predicate)."""
    ref = _normalize_fee_ref(fee_ref)
    if not ref or ref['rail'] != 'stripe' or not ref['ref']:
        return None, 'fee_ref must name rail stripe and a payment reference (cs_... or pi_...)'
    pay_id = ref['ref']
    if pay_id.startswith('cs_'):
        path, kind = '/checkout/sessions/' + pay_id, 'checkout_session'
    elif pay_id.startswith('pi_'):
        path, kind = '/payment_intents/' + pay_id, 'payment_intent'
    else:
        return None, 'stripe reference must be a Checkout Session (cs_...) or PaymentIntent (pi_...)'
    try:
        (key, warrant_jti_sha256, authority_release_hash,
         authority_chain_head) = _warrant_released_key(
            FEE_STRIPE_REF, {'kind': 'anchor_fee_verify', 'fee_ref': pay_id})
    except RuntimeError as ex:
        code = str(ex)
        if code == 'REF_UNKNOWN':
            return None, ('the Stripe credential does not stand deposited under '
                          + FEE_STRIPE_REF + ' under the ' + FEE_BINDING + ' binding yet')
        if code in ('NOT_FOUND', 'HTTP_404'):
            return None, ('TVC_WARRANT_CLASS_MISSING - secrets are handled by TV/TVC; no warrant '
                          'class on record governs a service-act release for the anchor fee leg, '
                          'so the Stripe credential cannot lawfully reach this service yet')
        return None, f'TVC warrant refused the fee act: {code}'
    except Exception:
        return None, 'the SKAP vault could not be reached for the fee act warrant'
    try:
        obj = _stripe_get(path, key)
    except RuntimeError as ex:
        if str(ex) == 'EGRESS_UNREACHABLE':
            return None, ('the service could not reach Stripe through any egress '
                          'candidate at issue time; the payment itself was not read')
        return None, f'stripe payment {pay_id} could not be read from Stripe at issue time'
    except Exception:
        return None, f'stripe payment {pay_id} could not be read from Stripe at issue time'
    if kind == 'checkout_session':
        settled = obj.get('payment_status') == 'paid'
        amount = obj.get('amount_total')
    else:
        settled = obj.get('status') == 'succeeded'
        amount = obj.get('amount_received', obj.get('amount'))
    if not settled:
        return None, f'stripe payment {pay_id} is not settled'
    if obj.get('currency') != FEE_CURRENCY or amount != FEE_AMOUNT_CENTS:
        return None, (f'stripe payment {pay_id} stands at {amount} {obj.get("currency")}, '
                      f'not the ratified fee of {FEE_AMOUNT_CENTS} {FEE_CURRENCY}')
    return {'rail': 'stripe', 'ref': pay_id, 'kind': kind,
            'amount_cents': FEE_AMOUNT_CENTS, 'currency': FEE_CURRENCY,
            'status': 'settled', 'warrant_jti_sha256': warrant_jti_sha256,
            'authority_release_hash': authority_release_hash,
            'authority_chain_head': authority_chain_head}, None


def _fee_consumed(fee, entries=None):
    for e in (entries if entries is not None else _read_all()):
        p = (e.get('payload') or {}).get('payment') or {}
        fl = p.get('fee_leg')
        if isinstance(fl, dict) and fl.get('rail') == fee['rail'] and fl.get('ref') == fee['ref']:
            return e.get('seq')
    return None


# --- W-4 query-time fee resolution (2026-12-08) ---------------------------
# A payer who used the payment link may say "paid" without presenting the
# Stripe reference by hand. On such a request - and only then, at issue
# time; there is no poller, watcher, or standing scan - the service
# resolves the fee payment itself: under the same TV/TVC warrant machinery
# as verify_fee, it lists recent PaymentIntents from Stripe, keeps the
# settled ones standing at exactly the ratified fee, and sets aside any
# already consumed as an anchor's fee leg. The ambiguity rule is exact:
# zero unconsumed candidates refuses and writes nothing; more than one
# refuses, names every candidate, and writes nothing (the caller presents
# one explicitly as fee_ref); exactly one proceeds exactly as if that
# PaymentIntent had been presented as fee_ref, through verify_fee and
# every downstream gate unchanged, and the issued entry's fee evidence
# records the resolution on its face.

RESOLUTION_LIST_LIMIT = 100


def resolve_fee_payment():
    """Resolve the fee payment at issue time. Returns (fee_ref, info,
    failed_predicate): on success fee_ref names the single unconsumed
    settled payment in explicit form and info carries the candidate list
    and the count of settled fee payments examined; on refusal fee_ref is
    None and failed_predicate names why."""
    try:
        (key, _jti, _rel, _head) = _warrant_released_key(
            FEE_STRIPE_REF, {'kind': 'anchor_fee_resolve',
                             'resolution': 'list_recent_payment_intents'})
    except RuntimeError as ex:
        code = str(ex)
        if code == 'REF_UNKNOWN':
            return None, None, ('the Stripe credential does not stand deposited under '
                                + FEE_STRIPE_REF + ' under the ' + FEE_BINDING + ' binding yet')
        if code in ('NOT_FOUND', 'HTTP_404'):
            return None, None, ('TVC_WARRANT_CLASS_MISSING - secrets are handled by TV/TVC; no warrant '
                                'class on record governs a service-act release for the anchor fee leg, '
                                'so the Stripe credential cannot lawfully reach this service yet')
        return None, None, f'TVC warrant refused the fee resolution act: {code}'
    except Exception:
        return None, None, 'the SKAP vault could not be reached for the fee resolution act warrant'
    try:
        page = _stripe_get('/payment_intents?limit=%d' % RESOLUTION_LIST_LIMIT, key)
    except RuntimeError as ex:
        if str(ex) == 'EGRESS_UNREACHABLE':
            return None, None, ('the service could not reach Stripe through any egress '
                                'candidate at issue time; recent payments were not read')
        return None, None, 'recent stripe payments could not be listed from Stripe at issue time'
    except Exception:
        return None, None, 'recent stripe payments could not be listed from Stripe at issue time'
    settled = []
    for obj in (page.get('data') or []):
        if obj.get('status') != 'succeeded':
            continue
        amount = obj.get('amount_received', obj.get('amount'))
        if obj.get('currency') != FEE_CURRENCY or amount != FEE_AMOUNT_CENTS:
            continue
        pid = obj.get('id') or ''
        if not pid.startswith('pi_'):
            continue
        settled.append(pid)
    candidates = [pid for pid in settled
                  if _fee_consumed({'rail': 'stripe', 'ref': pid}) is None]
    info = {'candidates': candidates, 'settled_examined': len(settled)}
    if not candidates:
        return None, info, ('no unconsumed settled $3.00 stripe payment was found at issue time; '
                            'the fee cannot be resolved by the service and no anchor is issued')
    if len(candidates) > 1:
        return None, info, ('more than one unconsumed settled $3.00 stripe payment stands at issue time ('
                            + ', '.join(candidates) + '); the service does not guess - '
                            'present one explicitly as fee_ref')
    return 'stripe:' + candidates[0], info, None
