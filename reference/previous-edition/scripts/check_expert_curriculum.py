#!/usr/bin/env python3
"""Check training artifacts and source-path mappings, never certify expertise."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    inventory = json.loads((ROOT / 'meta/source-study-inventory.json').read_text())
    curriculum = json.loads((ROOT / 'meta/core-maintenance-curriculum.json').read_text())
    known = {(item['repo'], item['path']) for item in inventory['files']}
    required = {'megflow', 'pplcore-rs', 'pplcore-rs-std', 'mmcv', 'glider-service'}
    errors, ids = [], set()
    if {u['repo'] for u in curriculum['units']} != required:
        errors.append('five core projects must each have maintenance tasks')
    for unit in curriculum['units']:
        if unit['id'] in ids: errors.append('duplicate unit ' + unit['id'])
        ids.add(unit['id'])
        for field in ('task', 'invariant', 'required_evidence'):
            if not unit.get(field): errors.append(f'{unit["id"]}: missing {field}')
        if unit.get('learner_state') != 'unread':
            errors.append('author curriculum must not claim learner completion')
        for path in unit['files']:
            if (unit['repo'], path) not in known: errors.append(f'{unit["id"]}: unindexed path {path}')
    chapters = list((ROOT / 'src/chapters/part11').glob('*.md'))
    if len(chapters) != 10: errors.append('missing core-training chapters')
    for e in errors: print('FAIL', e)
    print(f'EXPERT TRAINING ARTIFACTS: {len(curriculum["units"])} modules, {len(known)} indexed files, {len(errors)} error(s); learner proficiency unassessed')
    return bool(errors)


if __name__ == '__main__': raise SystemExit(main())
