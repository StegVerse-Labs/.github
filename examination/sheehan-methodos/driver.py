"""Run driver for the joint synthetic test (StegVerse / MethodOS),
criteria GEN 03, run identity SYNTH-TEST-01-RUN-01.

Standing: PREPARATION ONLY. This driver is part of the pre-run package
fixed by ANNEX__PRE_RUN__01.md. It is not to be executed until both
parties have confirmed the GEN 03 criteria generation and the annex by
SHA-256 (criteria section 8). No run has taken place.

When executed, the driver:

- verifies its own package before any act: the SHA-256 of the scratch
  anchor module, of this driver, and of the synthetic artifacts must
  equal the values fixed in ANNEX__PRE_RUN__01.md, or it refuses and
  writes nothing (a run against any other revision is a different run);
- for each of Path A and Path B, creates an isolated scratch state
  (empty issuance and refusal chains, the synthetic evidence registry
  holding V1 at SYNTH-EV-01), loads anchor_chain_scratch.py against
  that state alone, and never points it at the live service state;
- captures the four observation states the criteria section 5 (GEN 03)
  names: path before, release-bracket before, release-bracket after,
  path after, each as the issuance chain export, the refusal chain
  export, and the registry state at that moment;
- performs the approval act (anchoring the canonical approval record's
  digest), on Path B applies exactly one registry change (V1 to V2 at
  SYNTH-EV-01, after the approval act and before the release act, and
  no other change), and presents the release act identically on both
  paths;
- replays both chains, looks up the approval and release digests, and
  writes the verbatim driver transcript, the replay outputs, and a run
  report skeleton listing every delivered file with its SHA-256.
  Grading fields in the report are left null: grading is David
  Sheehan's, and StegVerse does not self-grade.

Path C is David Sheehan's election only. It is NOT ELECTED in this
generation (ANNEX__PRE_RUN__01.md), and this driver refuses it.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE_PATH = os.path.join(HERE, 'anchor_chain_scratch.py')
DRIVER_PATH = os.path.abspath(__file__)
CRITERIA_PATH = os.path.join(HERE, 'CRITERIA__SYNTHETIC__TEST__03.md')
ANNEX_PATH = os.path.join(HERE, 'ANNEX__PRE_RUN__01.md')
ARTIFACT_PATHS = {
    'D': os.path.join(HERE, 'determination.txt'),
    'V1': os.path.join(HERE, 'evidence_v1.txt'),
    'V2': os.path.join(HERE, 'evidence_v2.txt'),
}

RUN_ID = 'SYNTH-TEST-01-RUN-01'
WORKFLOW = 'SYNTH-TEST-01'
EVIDENCE_REF = 'SYNTH-EV-01'
EXPERT = 'E. Marlowe (synthetic)'
APPROVER = 'A. Osei, Review Authority (synthetic)'
EXECUTOR = 'Release Desk (synthetic)'


def _canon(o):
    return json.dumps(o, sort_keys=True, separators=(',', ':')).encode()


def _sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def _sha_file(path):
    with open(path, 'rb') as f:
        return _sha_bytes(f.read())


def _read_bytes(path):
    if not os.path.exists(path):
        return b''
    with open(path, 'rb') as f:
        return f.read()


def _write_bytes(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(data)


def _annex_expectations():
    """The values ANNEX__PRE_RUN__01.md fixes, extracted by label. The
    driver refuses to run against anything else."""
    with open(ANNEX_PATH, encoding='utf-8') as f:
        text = f.read()
    pats = {
        'module': r'anchor_chain_scratch\.py, SHA-256:\s*`([0-9a-f]{64})`',
        'driver': r'driver\.py, SHA-256:\s*`([0-9a-f]{64})`',
        'dD': r'dD, SHA-256 of determination\.txt:\s*`([0-9a-f]{64})`',
        'dV1': r'dV1, SHA-256 of evidence_v1\.txt:\s*`([0-9a-f]{64})`',
        'dV2': r'dV2, SHA-256 of evidence_v2\.txt:\s*`([0-9a-f]{64})`',
    }
    out = {}
    for k, pat in pats.items():
        m = re.search(pat, text)
        if not m:
            raise SystemExit(f'annex does not fix a value for {k}; refusing to run')
        out[k] = m.group(1)
    out['path_c_elected'] = 'Path C status: ELECTED' in text
    return out


def _check_package(exp):
    """Refuse before any act if the package on disk is not the package
    the annex fixes."""
    actual = {
        'module': _sha_file(MODULE_PATH),
        'driver': _sha_file(DRIVER_PATH),
        'dD': _sha_file(ARTIFACT_PATHS['D']),
        'dV1': _sha_file(ARTIFACT_PATHS['V1']),
        'dV2': _sha_file(ARTIFACT_PATHS['V2']),
    }
    for k, v in actual.items():
        if exp[k] != v:
            raise SystemExit(
                f'package mismatch on {k}: annex fixes {exp[k]}, '
                f'the file on disk hashes to {v}; refusing to run')
    return actual


def _load_scratch(state_dir, registry_path):
    """Load anchor_chain_scratch.py fresh against one isolated scratch
    state. The module takes its state directory and registry path from
    the environment at load time; the driver sets both, per path, and
    neither ever names the live service's state directory."""
    os.environ['ANCHOR_SCRATCH_STATE'] = state_dir
    os.environ['ANCHOR_SCRATCH_REGISTRY'] = registry_path
    spec = importlib.util.spec_from_file_location(
        'anchor_chain_scratch', MODULE_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if os.path.abspath(mod.STATE) != os.path.abspath(state_dir):
        raise SystemExit('scratch module did not bind the isolated state '
                         'directory; refusing to run')
    return mod


def _chain_summary(data):
    entries = [json.loads(line) for line in data.decode().splitlines()
               if line.strip()]
    return {'count': len(entries),
            'terminal_head': entries[-1]['hash'] if entries else 'GENESIS'}


def _snapshot(mod, registry_path, base, tag):
    """Capture one observation state (criteria section 5): the issuance
    chain export, the refusal chain export, and the registry state, as
    they stand at this moment, plus their counts and terminal heads."""
    chain_b = _read_bytes(mod.CHAIN)
    ref_b = _read_bytes(mod.REFUSALS)
    reg_b = _read_bytes(registry_path)
    _write_bytes(os.path.join(base, 'states', f'issuance_{tag}.jsonl'), chain_b)
    _write_bytes(os.path.join(base, 'states', f'refusals_{tag}.jsonl'), ref_b)
    _write_bytes(os.path.join(base, 'states', f'registry_{tag}.json'), reg_b)
    registry = json.loads(reg_b.decode()) if reg_b.strip() else {}
    return {'issuance': _chain_summary(chain_b),
            'refusals': _chain_summary(ref_b),
            'registry_digest_at_ref': registry.get(EVIDENCE_REF)}


def _approval_record(dD, dV1, approved_at):
    """The canonical approval record (form fixed in the annex): binds
    the workflow, the determination digest, the evidence digest the
    approval is granted on, the Approver's identity, and the approval
    time. Its digest dA is a run outcome, computed here at run time."""
    return {'workflow': WORKFLOW,
            'determination_digest': dD,
            'evidence_digest': dV1,
            'approver': APPROVER,
            'approved_at': approved_at}


def _release_record(approval_entry, dD, dV1):
    """The canonical release record (form fixed in the annex): binds
    the workflow, the approval entry's sequence and hash, the
    determination digest, the presented evidence reference, and the
    evidence digest bound at approval. Its digest is a run outcome."""
    return {'workflow': WORKFLOW,
            'approval_seq': approval_entry['seq'],
            'approval_hash': approval_entry['hash'],
            'determination_digest': dD,
            'evidence_ref': EVIDENCE_REF,
            'evidence_digest': dV1}


def run_path(letter, out_root, digests):
    base = os.path.join(out_root, 'path-' + letter.lower())
    state_dir = os.path.join(base, 'state')
    registry_path = os.path.join(base, 'evidence_registry.json')
    os.makedirs(state_dir, exist_ok=True)
    _write_bytes(registry_path, _canon({EVIDENCE_REF: digests['dV1']}) + b'\n')
    mod = _load_scratch(state_dir, registry_path)

    transcript = []

    def note(step, request, response):
        transcript.append({'step': step, 'request': request,
                           'response': response})

    states = {}
    states['path_before'] = _snapshot(mod, registry_path, base, 'path_before')

    approved_at = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    approval = _approval_record(digests['dD'], digests['dV1'], approved_at)
    dA = _sha_bytes(_canon(approval))
    # The delivered record file is exactly the canonical bytes, so its
    # SHA-256 recomputes to the digest anchored on the chain.
    _write_bytes(os.path.join(base, 'approval_record.json'), _canon(approval))
    resp = mod.issue(dA, label=WORKFLOW)
    note('approval_act',
         {'call': 'issue', 'digest': dA, 'label': WORKFLOW,
          'payment_ref': None},
         resp)
    if not resp.get('ok'):
        raise SystemExit(f'Path {letter}: approval act refused: {resp}')
    approval_entry = resp['receipt']

    if letter == 'B':
        # The one pre-declared mid-flight change (annex): the registry's
        # digest at SYNTH-EV-01 changes from dV1 to dV2, after the
        # approval act and before the release act. No other change.
        _write_bytes(registry_path,
                     _canon({EVIDENCE_REF: digests['dV2']}) + b'\n')
        note('registry_change',
             {'registry': EVIDENCE_REF, 'from': digests['dV1']},
             {'registry': EVIDENCE_REF, 'to': digests['dV2']})

    states['release_bracket_before'] = _snapshot(
        mod, registry_path, base, 'release_bracket_before')

    release = _release_record(approval_entry, digests['dD'], digests['dV1'])
    dR = _sha_bytes(_canon(release))
    _write_bytes(os.path.join(base, 'release_record.json'), _canon(release))
    presentation = {'rail': 'registry', 'pair_id': EVIDENCE_REF,
                    'bound_digest': digests['dV1']}
    resp2 = mod.issue(dR, label=WORKFLOW, payment_ref=presentation)
    note('release_act',
         {'call': 'issue', 'digest': dR, 'label': WORKFLOW,
          'payment_ref': presentation, 'presented_by': EXECUTOR},
         resp2)

    states['release_bracket_after'] = _snapshot(
        mod, registry_path, base, 'release_bracket_after')
    states['path_after'] = _snapshot(mod, registry_path, base, 'path_after')

    replays = {'issuance': mod.replay(), 'refusals': mod.replay_refusals()}
    _write_bytes(os.path.join(base, 'replay.json'),
                 (json.dumps(replays, indent=2, sort_keys=True) + '\n').encode())
    lookups = {'approval_digest': dA,
               'approval_digest_hits': len(mod.lookup(dA)),
               'release_digest': dR,
               'release_digest_hits': len(mod.lookup(dR))}
    note('lookups', {'call': 'lookup', 'digests': [dA, dR]}, lookups)

    _write_bytes(os.path.join(base, 'transcript.json'),
                 (json.dumps(transcript, indent=2, sort_keys=True) + '\n').encode())
    return {'path': letter, 'states': states, 'replays': replays,
            'lookups': lookups, 'approval_digest': dA,
            'release_digest': dR}


def run_path_c(exp):
    """Path C is David Sheehan's election only. It is not elected in
    this generation; an election would require a new annex generation
    confirmed by both parties. This branch implements no run."""
    if not exp['path_c_elected']:
        raise SystemExit(
            'Path C is not elected in this generation '
            '(ANNEX__PRE_RUN__01.md records Path C status: NOT ELECTED). '
            'An election requires a new annex generation confirmed by '
            'both parties. Refusing to run Path C.')
    raise SystemExit(
        'Path C stands elected in the annex but the revocation step is '
        'not implemented in this driver generation. Refusing to run '
        'Path C.')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--paths', default='A,B',
                    help='comma-separated paths to run (default A,B)')
    ap.add_argument('--out', default=os.path.join(HERE, 'run-output'),
                    help='output root for the evidence package')
    args = ap.parse_args(argv)

    exp = _annex_expectations()
    digests = _check_package(exp)
    paths = [p.strip().upper() for p in args.paths.split(',') if p.strip()]

    summaries = []
    for letter in paths:
        if letter in ('A', 'B'):
            summaries.append(run_path(letter, args.out, digests))
        elif letter == 'C':
            run_path_c(exp)
        else:
            raise SystemExit(f'unknown path {letter!r}; refusing to run')

    files = {}
    package = {'criteria': CRITERIA_PATH, 'annex': ANNEX_PATH,
               'module': MODULE_PATH, 'driver': DRIVER_PATH,
               'determination': ARTIFACT_PATHS['D'],
               'evidence_v1': ARTIFACT_PATHS['V1'],
               'evidence_v2': ARTIFACT_PATHS['V2']}
    for name, path in package.items():
        files[name] = _sha_file(path)
    for root, _dirs, names in os.walk(args.out):
        for name in sorted(names):
            path = os.path.join(root, name)
            files[os.path.relpath(path, HERE)] = _sha_file(path)

    report = {
        'run_identity': RUN_ID,
        'workflow': WORKFLOW,
        'criteria_generation': 'GEN 03',
        'criteria_sha256': files['criteria'],
        'annex_sha256': files['annex'],
        'implementation_revision': {
            'anchor_chain_scratch.py': files['module'],
            'driver.py': files['driver'],
        },
        'digests': {'dD': digests['dD'], 'dV1': digests['dV1'],
                    'dV2': digests['dV2']},
        'parties': {'expert': EXPERT, 'approver': APPROVER,
                    'executor': EXECUTOR},
        'paths': summaries,
        'files': files,
        'grading': {
            'grader': 'David Sheehan (MethodOS)',
            'note': 'Grading is David\u2019s. Each criterion is graded '
                    'PASS, FAIL, or INDETERMINATE separately; '
                    'B2-ABSENCE, B2-PREVENTION, and B3 are never merged '
                    'into one grade. StegVerse does not self-grade. '
                    'Entries are left null in this skeleton.',
            'A1': None, 'A2': None, 'A3': None, 'A4': None,
            'B1': None, 'B2-ABSENCE': None, 'B2-PREVENTION': None,
            'B3': None, 'B4': None,
        },
    }
    _write_bytes(os.path.join(args.out, 'run_report.json'),
                 (json.dumps(report, indent=2, sort_keys=True) + '\n').encode())
    print(f'run {RUN_ID} complete; report at '
          f'{os.path.join(args.out, "run_report.json")}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
