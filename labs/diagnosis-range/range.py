#!/usr/bin/env python3
"""TEACHING SIMULATION: layered faults, never a real MegFlow/MPP execution.

Read instructor_oracle() only after recording your hypotheses. It is a teaching
answer key, not a secure examination service.
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import random


def baseline():
    return {
        'scope': 'teaching_only',
        'package': {'image': 'teaching:v2', 'loaded_image': 'teaching:v2'},
        'graph': {'ty': 'TeachingInference', 'model_type': 'TeachingDetector'},
        'registry': {'nodes': ['TeachingInference'], 'models': ['TeachingDetector']},
        'output': {'score_norm': 'sigmoid', 'classes': ['target', 'background']},
        'rule': {'thresholds': {'EVENT__TARGET': 0.3}, 'roi': [0.4, 0.4, 0.9, 0.9],
                 'cooldown': 5, 'scope_by_stream': True},
        'lifecycle': {'close_before_drain': False},
        'dump': {'startup_enabled': True, 'shell_enabled_later': True, 'swap_batch_ids': False},
        'samples': [
            {'stream': 'A', 'frame': 1, 'time': 0, 'track': '1', 'raw_score': -0.5, 'attributes': [0.8, 0.2], 'point': [0.5, 0.5]},
            {'stream': 'B', 'frame': 1, 'time': 1, 'track': '1', 'raw_score': -0.5, 'attributes': [0.8, 0.2], 'point': [0.5, 0.5]},
        ],
    }


def execute(data):
    logs, events, dumps = [], [], []
    result = {'logs': logs, 'events': events, 'dumps': dumps, 'exit': 0}
    if data.get('scope') != 'teaching_only': raise ValueError('not a teaching fixture')
    try:
        logs.append({'stage': 'launcher', 'image': data['package']['loaded_image']})
        graph = data['graph']
        if graph['ty'] not in data['registry']['nodes']: raise ValueError('unexpected node type')
        if graph['model_type'] not in data['registry']['models']: raise ValueError('unexpected model registry key')
        if data['package']['loaded_image'] != data['package']['image']:
            logs.append({'stage': 'implementation', 'version': 'legacy'}); return result
        threshold = data['rule']['thresholds'].get('EVENT__TARGET', 0.95)
        histories = {}
        for i, sample in enumerate(data['samples']):
            score = sample['raw_score']
            if data['output']['score_norm'] == 'sigmoid': score = 1 / (1 + math.exp(-score))
            class_index = data['output']['classes'].index('target')
            attribute = sample['attributes'][class_index]
            x, y = sample['point']; x1, y1, x2, y2 = data['rule']['roi']
            inside = x1 <= x <= x2 and y1 <= y <= y2
            key = (sample['stream'] if data['rule']['scope_by_stream'] else '*', sample['track'])
            cooling = key in histories and sample['time'] - histories[key] < data['rule']['cooldown']
            passed = score >= threshold and attribute >= 0.7 and inside and not cooling
            logs.append({'stage': 'candidate', 'stream': sample['stream'], 'frame': sample['frame'],
                         'score': score, 'threshold': threshold, 'attribute': attribute,
                         'inside': inside, 'cooling': cooling, 'passed': passed})
            if data['dump']['startup_enabled']:
                owner = data['samples'][len(data['samples']) - 1 - i] if data['dump']['swap_batch_ids'] else sample
                dumps.append({'source': sample['stream'], 'owner': owner['stream'], 'frame': owner['frame']})
            if passed:
                histories[key] = sample['time']
                if not data['lifecycle']['close_before_drain']:
                    events.append({'stream': sample['stream'], 'frame': sample['frame'], 'event': 'EVENT'})
        logs.append({'stage': 'stream', 'callback_closed': data['lifecycle']['close_before_drain']})
    except (KeyError, ValueError, IndexError, TypeError, OverflowError) as exc:
        logs.append({'stage': 'fatal', 'type': type(exc).__name__, 'message': str(exc)})
        result['exit'] = 1
    return result


def put(data, dotted, value):
    parts = dotted.split('.')
    for part in parts[:-1]: data = data[part]
    data[parts[-1]] = value


def instructor_oracle():
    # path mutations + diagnosis + source transfer exercise; not generated into student session.
    return [
        ('node-type', {'graph.ty': 'MissingNode'}, '图节点注册键与 ty 不匹配'),
        ('model-field', {'graph.model_type': None}, '模型契约缺少可解析的有效 model_type'),
        ('registry', {'registry.models': ['OtherDetector']}, '运行产物未包含需要的模型注册'),
        ('artifact', {'package.loaded_image': 'teaching:v1'}, '源码目标与实际加载产物不一致'),
        ('score-domain', {'output.score_norm': 'none'}, '将 logits 当作概率与下游阈值比较'),
        ('class-order', {'output.classes': ['background', 'target']}, '类别顺序与输出通道映射不一致'),
        ('threshold-key', {'rule.thresholds': {'EVENT__TAREGT': 0.3}}, '阈值键拼写错误，回退较高默认值'),
        ('roi-domain', {'rule.roi': [40, 40, 90, 90]}, 'ROI 像素坐标误当成归一化坐标'),
        ('state-scope', {'rule.scope_by_stream': False}, '两流相同 track ID 共享了冷却状态'),
        ('callback-lifetime', {'lifecycle.close_before_drain': True}, '回调交付前关闭，结果未被传递'),
        ('batch-pairing', {'dump.swap_batch_ids': True}, 'batch 元数据与样本顺序错配'),
        ('startup-env', {'dump.startup_enabled': False}, '启动后 shell 开关不能改变已初始化的采集配置'),
        ('compound', {'output.score_norm': 'none', 'rule.thresholds': {'EVENT__TAREGT': 0.3}}, '分数域与阈值键两个独立错误'),
        ('healthy-zero', {}, '正确负例零报警不是故障'),
        ('healthy', {}, '正常基线，不应强行修复'),
    ]


def make_case(index):
    label, mutation, answer = instructor_oracle()[index]
    data = baseline()
    if label == 'healthy-zero':
        for sample in data['samples']: sample['raw_score'] = -8
    reference = copy.deepcopy(data)
    for path, value in mutation.items(): put(data, path, value)
    return label, data, reference, answer


def create_session(root, seed):
    root.mkdir(parents=True, exist_ok=False)
    order = list(range(len(instructor_oracle()))); random.Random(seed).shuffle(order)
    manifest = {}
    for number, index in enumerate(order, 1):
        folder = root / f'case-{number:02d}'; folder.mkdir()
        _, data, _, _ = make_case(index)
        serialized = json.dumps(data, indent=2)
        (folder / 'fixture.json').write_text(serialized + '\n')
        (folder / 'baseline-observation.json').write_text(json.dumps(execute(data), indent=2) + '\n')
        manifest[folder.name] = {'case_index': index, 'original_sha256': hashlib.sha256((serialized+'\n').encode()).hexdigest()}
    # Index maps to a public teaching key; not a cryptographically blind test.
    (root / 'session.json').write_text(json.dumps(manifest, indent=2) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    new = sub.add_parser('new'); new.add_argument('directory', type=Path); new.add_argument('--seed', type=int, default=37)
    run = sub.add_parser('run'); run.add_argument('fixture', type=Path)
    grade = sub.add_parser('grade'); grade.add_argument('directory', type=Path)
    reveal = sub.add_parser('reveal'); reveal.add_argument('directory', type=Path)
    args = parser.parse_args()
    if args.command == 'new':
        create_session(args.directory, args.seed); print('Created 15 teaching cases; record hypotheses before opening the answer key.'); return 0
    if args.command == 'run':
        result = execute(json.loads(args.fixture.read_text())); print(json.dumps(result, indent=2)); return result['exit']
    manifest = json.loads((args.directory / 'session.json').read_text())
    failed = 0
    for folder, metadata in manifest.items():
        label, original, reference, answer = make_case(metadata['case_index'])
        if args.command == 'reveal': print(folder, label, answer); continue
        current = json.loads((args.directory / folder / 'fixture.json').read_text())
        expected = execute(reference); actual = execute(current)
        # Check outcomes AND immutable sample input, so removing all frames cannot pass.
        ok = (current['samples'] == original['samples'] and actual['exit'] == expected['exit'] and
              actual['events'] == expected['events'] and actual['dumps'] == expected['dumps'])
        failed += not ok
        print(folder, 'behavior matches' if ok else 'still differs', '(requires human RCA/patch review)')
    return int(failed > 0)


if __name__ == '__main__': raise SystemExit(main())
