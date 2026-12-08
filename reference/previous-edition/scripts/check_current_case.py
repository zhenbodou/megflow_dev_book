#!/usr/bin/env python3
"""Read existing acceptance evidence; never launches packaging or inference."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def inspect(root):
    errors = []
    record_path = root / 'dist/bw10/pure-fire-delivery.json'
    if not record_path.is_file():
        return {'status': 'unavailable', 'errors': ['pure-fire-delivery.json unavailable']}
    record = json.loads(record_path.read_text())
    result = {'status': 'checked_existing_evidence', 'image': record['image'],
              'digest_from_record': record['image_digest'], 'remote_registry_rechecked': False,
              'evidence': {}, 'cases': [], 'errors': errors}
    paths = ['dist/bw10/pure-fire-delivery.json', 'dist/bw10/pure-fire-pack.log',
             'dist/bw10/pure-fire-pplinf-image.log', 'dist/bw10/pure-fire-pplinf-video.log',
             'ppls/v3.0.0/building_bw10.graph.py', 'ppls/v3.0.0/bw10/building_all.toml',
             'tests/pplinf.bw10.verified.yaml', record['package']]
    verified = root / 'tests/pplinf.bw10.verified.yaml'
    if not verified.is_file() or record['image'] not in verified.read_text():
        errors.append('verified YAML does not contain recorded image')
    for mode in ('image', 'video'):
        config_rel = f'configs/v3.0.0/bw10/{mode}/fire.json'
        paths.append(config_rel)
        config = json.loads((root / config_rel).read_text())
        if any(a['event_type'].get('ai-paas') != 'FIRE' for a in config['alarms']):
            errors.append(f'{mode}: expected pure FIRE event')
        if any('flame_wo_human' in f['process_name'] for f in config['filters']):
            errors.append(f'{mode}: unexpected human suppression')
        for index, case in enumerate(record['tests'][mode]['cases']):
            output = root / case['output']
            run_rel = str(Path(case['run_log']).with_suffix('.run.json'))
            paths.extend([case['output'], case['run_log'], run_rel])
            events = Counter()
            if not output.is_file():
                errors.append(f'{mode}/{case["case"]}: missing output')
                continue
            messages = 0
            for line in output.read_text().splitlines():
                if not line.strip():
                    continue
                messages += 1
                data = json.loads(line)
                for event in data.get('algoCabinResult', {}).get('message', {}).get('alarmEvents', []):
                    events[event['eventType']] += 1
            run_path = root / run_rel
            exit_code = json.loads(run_path.read_text()).get('return code') if run_path.is_file() else None
            if exit_code != case['return_code'] or exit_code != 0:
                errors.append(f'{mode}/{case["case"]}: run status missing or nonzero')
            if dict(events) != case['alarm_events']:
                errors.append(f'{mode}/{case["case"]}: event counts disagree with delivery record')
            result['cases'].append({'mode': mode, 'case': case['case'], 'exit_code_from_run_json': exit_code,
                                    'alarm_events_recounted': dict(events), 'cvp_messages': messages,
                                    'client_frames_from_record': case['client_processed_frames'],
                                    'raw_detections': None, 'output': case['output']})
    for rel in sorted(set(paths)):
        path = root / rel
        if path.is_file():
            result['evidence'][rel] = {'bytes': path.stat().st_size, 'sha256': sha256(path)}
        else:
            errors.append(f'missing evidence file: {rel}')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--warehouse', type=Path, default=Path(os.environ.get('MEGFLOW_BUILDING_ROOT', '/data/algorithm_warehouse/megflow-building-std')))
    parser.add_argument('--output', type=Path, help='optional JSON report in the book, never the warehouse')
    args = parser.parse_args()
    result = inspect(args.warehouse.resolve())
    serialized = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    if args.output:
        args.output.write_text(serialized)
    print(f'EXISTING EVIDENCE: {len(result.get("cases", []))} cases, {len(result.get("evidence", {}))} files, {len(result["errors"])} error(s)')
    for error in result['errors']:
        print('FAIL', error)
    return bool(result['errors'])


if __name__ == '__main__':
    raise SystemExit(main())
