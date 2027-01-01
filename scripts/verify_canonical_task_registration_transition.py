"""Read-only registration replay. Verifies proposed records, never review completion."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

if __package__:
    from . import registration_chain_verify, goal_scope_seal
else:
    import registration_chain_verify, goal_scope_seal


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', required=True, type=Path, help='Trusted predecessor checkout')
    parser.add_argument('--head', type=Path, default=Path('.'))
    parser.add_argument('requests', nargs='+', type=Path, help='Request paths relative to head')
    args = parser.parse_args(argv)
    base, head = args.base.resolve(), args.head.resolve()
    folder = (head / 'control/canonical-task-registration-requests').resolve()
    requests = [(head / p).resolve() for p in args.requests]
    if base == head or len(set(requests)) != len(requests):
        parser.error('Use distinct checkouts and unique requests')
    for p in requests:
        if p.parent != folder or p.suffix != '.json' or not p.is_file():
            parser.error(f'Invalid registration request path {p}')
    batch = registration_chain_verify.verify_chain(base, head, requests)
    scope = goal_scope_seal.check(base, head)
    ok = batch['disposition'] == scope['disposition'] == 'ALLOW'
    print(json.dumps({'registration': batch, 'scope_freeze': scope,
                      'disposition': 'ALLOW' if ok else 'FAIL_CLOSED',
                      'authority_effect': 'NONE_REGISTRATION_ONLY'}, indent=2, sort_keys=True))
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
