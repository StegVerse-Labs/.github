"""Prepare and evaluate A-1 candidate bytes; plan only, never apply or verify a consequence."""
import copy
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'scripts'))
import canonical_task_registration_transition as transition
import goal_scope_seal as seal

NAMES = ['kv-workspace-app-android-001', 'kv-workspace-app-testflight-001-gen02',
         'prerelease-provisional-packages-001']
registry = transition.load(ROOT / transition.REGISTRY)
if registry['generation'] != 354:
    raise SystemExit('Pinned to actual G354; refresh observed predecessor before reuse')
results = []
pins = {}
def native_pins():
    paths = [ROOT / transition.REGISTRY]
    for folder in ['data/canonical-task-records', 'control/task-vectors',
                   'control/task-vector-index.d', 'control/goal-scope-seals']:
        paths.extend(sorted((ROOT / folder).glob('*.json')))
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
before_native = native_pins()

def retain(name, request, original, edits):
    path = HERE / (name + '.request.json')
    raw = (json.dumps(request, ensure_ascii=False, indent=2) + '\n').encode()
    path.write_bytes(raw)
    if request['record'] != original['record'] or request['sealed_scope']['scope'] != original['sealed_scope']['scope']:
        raise RuntimeError('Record or sealed scope changed')
    if request['sealed_scope']['scope_digest'] != original['sealed_scope']['scope_digest']:
        raise RuntimeError('Sealed digest changed')
    if seal.digest(request['sealed_scope']['scope']) != request['sealed_scope']['scope_digest']:
        raise RuntimeError('Existing scope digest is not authentic')
    receipt = transition.run('plan', path, ROOT)
    if receipt.get('consequence_committed') is True or receipt.get('mode') != 'plan':
        raise RuntimeError('Unexpected consequence in plan')
    results.append({'candidate': path.name, 'edits': edits,
                    'request_schema_errors': transition.schema_errors(request, transition.load(ROOT / transition.REQUEST_SCHEMA_PATH)),
                    'record_and_scope_unchanged': True, 'receipt': receipt})
    pins[path.name] = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

for name in NAMES:
    original_path = ROOT / 'control/canonical-task-registration-requests' / (name + '.json')
    original = json.loads(original_path.read_bytes())
    before = transition.run('plan', original_path, ROOT)
    results.append({'original': str(original_path.relative_to(ROOT)), 'receipt': before})
    candidate = copy.deepcopy(original)
    candidate['sealed_scope']['schema'] = seal.SEAL_SCHEMA
    retain(name + '.schema-only', candidate, original, ['sealed_scope.schema'])
    current = copy.deepcopy(candidate)
    current['observed_registry_generation'] = registry['generation']
    if name != 'kv-workspace-app-testflight-001-gen02':
        retain(name + '.current-generation', current, original,
               ['sealed_scope.schema', 'observed_registry_generation'])
    else:
        for mode in ['NEW_IDENTITY', 'EXISTING_IDENTITY']:
            hypothesis = copy.deepcopy(current)
            hypothesis['registration_mode'] = mode
            retain(name + '.diagnostic-' + mode.lower(), hypothesis, original,
                   ['sealed_scope.schema', 'observed_registry_generation', 'registration_mode: DIAGNOSTIC HYPOTHESIS ONLY'])

if native_pins() != before_native:
    raise RuntimeError('Native state changed during plan')
report = {'base_commit': '14faacf5793e541d9b07c6d3650848ac88a26be8', 'generation': 354,
          'mode': 'plan', 'registry_mutated': False, 'native_registration_applied': False,
          'scope_changes': False, 'testflight_mode_selected': False,
          'native_state_fingerprint_unchanged': True, 'native_paths_checked': len(before_native),
          'results': results}
(HERE / 'plan-dispositions.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
(HERE / 'MANIFEST.json').write_text(json.dumps(pins, indent=2) + '\n')
for item in results:
    print(item.get('candidate', item.get('original')), item['receipt']['disposition'],
          item['receipt'].get('failed_predicate', 'ALLOW'))
