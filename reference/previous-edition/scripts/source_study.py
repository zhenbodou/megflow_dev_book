#!/usr/bin/env python3
"""Inventory first-party study scope and maintain evidence-backed reading progress.

An inventory is not a claim that files were read. Private sources are never copied.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path

CORE = {'megflow', 'pplcore-rs', 'pplcore-rs-std', 'mmcv', 'glider-service'}
SUPPORT = {'pplcore-template', 'mpp-dev', 'megsdk-mpp', 'avrs', 'pplpack', 'pplinf', 'aissdk'}
SKIP = {'.git', 'target', 'dist', 'book', '__pycache__', '.venv', 'venv', 'node_modules',
        'third_party', 'third-party', '.pack_home', '.cache', 'libs', 'convert_res', 'adsm_output'}
EXTENSIONS = {'.rs', '.py', '.cpp', '.cc', '.c', '.hpp', '.h', '.sh', '.cmake', '.proto', '.ts', '.tsx', '.js', '.jsx', '.vue', '.css', '.scss', '.html', '.in', '.toml'}
STATES = {'unread', 'explained', 'traced', 'modified', 'verified'}


def collect(stand, warehouse):
    roots = [(p.name, p) for p in sorted(stand.iterdir()) if p.is_dir()]
    if warehouse.is_dir(): roots.append(('megflow-building-std', warehouse))
    files, skipped = [], Counter()
    for repo, root in roots:
        for directory, dirs, names in os.walk(root):
            for name in list(dirs):
                if name in SKIP or (name.startswith('.') and name not in {'.cargo'}):
                    skipped[f'{repo}/{name}'] += 1; dirs.remove(name)
            for name in sorted(names):
                path = Path(directory) / name
                rel = path.relative_to(root)
                contract = name == 'param.json' or (rel.parts[0] in {'configs', 'specs'} and path.suffix in {'.json', '.yaml', '.toml'})
                if path.suffix not in EXTENSIONS and name not in {'Cargo.toml', 'Cargo.lock', 'CMakeLists.txt', 'Makefile'} and not contract:
                    continue
                if not path.is_file() or path.is_symlink(): continue
                files.append({'repo': repo, 'path': str(rel), 'module': '/'.join(rel.parts[:2]),
                              'tier': 'core' if repo in CORE else 'support' if repo in SUPPORT else 'application',
                              'kind': 'contract' if contract else 'source_or_build',
                              'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    return {'scope': 'repository code/build/contracts candidate scope; known vendor payloads and generated caches excluded explicitly; provenance still requires review',
            'not_a_reading_claim': True, 'excluded_directory_rules': sorted(SKIP),
            'skipped_directory_counts': dict(skipped), 'files': files}


def assess(inventory, ledger, notes_root):
    errors, counts = [], Counter()
    known = {(x['repo'], x['path']): x for x in inventory['files']}
    for key, entry in ledger.items():
        repo, sep, path = key.partition('::')
        current = known.get((repo, path))
        if not sep or current is None: errors.append(f'unknown inventory entry: {key}'); continue
        state = entry.get('state', 'unread')
        if state not in STATES: errors.append(f'invalid state: {key}'); continue
        if entry.get('sha256') != current['sha256']: errors.append(f'source changed; revisit: {key}')
        if state != 'unread':
            for field in ('explanation', 'call_chain', 'invariants'):
                if not entry.get(field): errors.append(f'{key}: missing {field}')
            note = entry.get('note', '')
            if not note or not (notes_root / note).is_file(): errors.append(f'{key}: missing learner note')
        if state in {'modified', 'verified'} and not entry.get('patch'):
            errors.append(f'{key}: no patch evidence')
        if state == 'verified' and not entry.get('validation'):
            errors.append(f'{key}: no validation evidence')
        counts[state] += 1
    counts['unrecorded'] = len(known) - len(ledger)
    return errors, dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stand', type=Path, default=Path(os.environ.get('MEGFLOW_STAND_ROOT', '/data/code/megflow_stand')))
    parser.add_argument('--warehouse', type=Path, default=Path(os.environ.get('MEGFLOW_BUILDING_ROOT', '/data/algorithm_warehouse/megflow-building-std')))
    sub = parser.add_subparsers(dest='command', required=True)
    index = sub.add_parser('index'); index.add_argument('--output', type=Path, required=True)
    check = sub.add_parser('check'); check.add_argument('--inventory', type=Path, required=True)
    check.add_argument('--ledger', type=Path, required=True); check.add_argument('--notes-root', type=Path, required=True)
    args = parser.parse_args()
    if args.command == 'index':
        if not args.stand.is_dir(): parser.error('reference root unavailable')
        data = collect(args.stand, args.warehouse)
        args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps({'repositories': len({f['repo'] for f in data['files']}), 'files': len(data['files']),
                          'tiers': dict(Counter(f['tier'] for f in data['files']))}, ensure_ascii=False))
        return 0
    errors, counts = assess(json.loads(args.inventory.read_text()), json.loads(args.ledger.read_text()), args.notes_root)
    print(json.dumps({'progress': counts, 'errors': errors, 'meaning': 'evidence presence only; requires human technical review'}, ensure_ascii=False, indent=2))
    return bool(errors)


if __name__ == '__main__': raise SystemExit(main())
