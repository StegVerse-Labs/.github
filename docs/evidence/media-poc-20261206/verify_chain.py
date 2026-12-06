#!/usr/bin/env python3
"""Independent media-chain replay; reads JSON, executes no downloaded code."""
import argparse
import hashlib
import json
from pathlib import Path


def verify(document):
    entries = document['entries'] if isinstance(document, dict) else document
    previous = 'GENESIS'
    errors = []
    for sequence, entry in enumerate(entries, 1):
        calculated = hashlib.sha256(json.dumps(
            {key: entry[key] for key in ('seq', 'prev', 'payload')},
            sort_keys=True, separators=(',', ':'), ensure_ascii=True,
        ).encode('utf-8')).hexdigest()
        for field, actual, expected in (
            ('seq', entry['seq'], sequence),
            ('prev', entry['prev'], previous),
            ('hash', entry['hash'], calculated),
        ):
            if actual != expected:
                errors.append({'sequence': sequence, 'field': field,
                               'actual': actual, 'expected': expected})
        previous = entry['hash']
    if not entries:
        errors.append({'field': 'entries', 'reason': 'empty chain'})
    declared = document.get('replay', {}) if isinstance(document, dict) else {}
    for field, actual in (('entries', len(entries)), ('terminal_anchor', previous)):
        if field in declared and declared[field] != actual:
            errors.append({'field': 'replay.' + field, 'actual': declared[field],
                           'expected': actual})
    return {'verdict': 'MISMATCH' if errors else 'MATCH',
            'entries': len(entries), 'head': previous, 'errors': errors}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('chain', type=Path)
    args = parser.parse_args()
    verdict = verify(json.loads(args.chain.read_bytes()))
    print(json.dumps(verdict, indent=2))
    raise SystemExit(verdict['verdict'] != 'MATCH')
