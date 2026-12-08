#!/usr/bin/env python3
"""Read-only structural/payload audit. Not a runtime parser or proof of model semantics."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path


def md5(path: Path) -> str:
    digest = hashlib.md5()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def audit(model_dir: Path) -> tuple[list[str], dict]:
    errors = []
    summary = {'model_dir': model_dir.name, 'scope': 'static structure and declared payload hashes only'}
    root = model_dir.resolve()
    param_path = root / 'param.json'
    try:
        param = json.loads(param_path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        return [f'param.json: {exc}'], summary
    if not isinstance(param, dict):
        return ['param.json must be an object'], summary
    summary['param_md5'] = md5(param_path)
    for key in ('model_type', 'model_framework', 'device'):
        summary[key] = param.get(key)
        if not isinstance(param.get(key), str) or not param[key].strip():
            errors.append(f'{key} must be a nonempty string')

    def entries(obj, key, required=False):
        value = obj.get(key, [])
        if not isinstance(value, list) or (required and not value):
            errors.append(f'{key} must be a {"nonempty " if required else ""}list')
            return []
        result = []
        for i, item in enumerate(value):
            if isinstance(item, dict): result.append(item)
            else: errors.append(f'{key}[{i}] must be an object')
        return result

    def check_file(item, key, kind):
        name = item.get(key)
        if not isinstance(name, str) or not name:
            errors.append(f'{kind} requires {key}')
            return
        path = (root / name).resolve()
        try: path.relative_to(root)
        except ValueError:
            errors.append(f'{kind} path escapes model directory: {name}')
            return
        if not path.is_file():
            errors.append(f'{kind} file missing: {name}')
            return
        try: actual = md5(path)
        except OSError as exc:
            errors.append(f'{kind} unreadable: {name}: {exc}')
            return
        expected = item.get('md5')
        verified = None  # absent checksum is unverified, never True
        if expected is not None:
            if not isinstance(expected, str) or len(expected) != 32 or any(c not in '0123456789abcdefABCDEF' for c in expected):
                errors.append(f'invalid MD5: {name}')
                verified = False
            else:
                verified = actual.lower() == expected.lower()
                if not verified: errors.append(f'{kind} MD5 mismatch: {name} expected={expected} actual={actual}')
        summary.setdefault(kind, []).append({'name': name, 'md5': actual, 'md5_ok': verified, 'batch_size': item.get('batch_size')})

    files = entries(param, 'files', True)
    for item in files: check_file(item, 'name', 'files')
    for group in entries(param, 'anchor_file_infos'):
        for item in entries(group, 'files'): check_file(item, 'filepath', 'anchors')
    for index, inp in enumerate(entries(param, 'inputs', True)):
        shape = inp.get('tensor_shape'); batch = inp.get('batch_size')
        if not isinstance(shape, list) or not shape or any(type(v) is not int or v <= 0 for v in shape):
            errors.append(f'inputs[{index}] tensor_shape must contain positive integers')
        if type(batch) is not int or batch <= 0:
            errors.append(f'inputs[{index}] batch_size must be positive integer')
        elif isinstance(shape, list) and shape and shape[0] != batch:
            errors.append(f'inputs[{index}] shape[0]={shape[0]} != batch_size={batch}')
        summary.setdefault('inputs', []).append(inp)
    names = set()
    for index, out in enumerate(entries(param, 'outputs', True)):
        name = out.get('tensor_name')
        if not isinstance(name, str) or not name or name in names:
            errors.append(f'outputs[{index}] missing/duplicate tensor_name')
        else: names.add(name)
        mapping = entries(out, 'output_mapping_table')
        offsets = [m.get('offset') for m in mapping]
        if any(type(v) is not int or v < 0 for v in offsets) or len(set(str(v) for v in offsets)) != len(offsets):
            errors.append(f'outputs[{index}] offsets must be distinct nonnegative integers')
        # Offsets need not be contiguous: sparse mappings are not a generic schema error.
        summary.setdefault('outputs', []).append({'tensor_name': name, 'format': out.get('output_format'), 'domain': out.get('domain_name'), 'classes': out.get('class_names_enum'), 'score_norm': out.get('score_norm'), 'mapping_count': len(mapping)})
    summary['limits'] = ['does not inspect binary tensor metadata', 'does not verify Filler registry, anchors semantics, NMS, preprocessing or device compatibility']
    return errors, summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model_dir', type=Path)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    errors, summary = audit(args.model_dir)
    if args.json: print(json.dumps({'errors': errors, 'summary': summary}, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        print('AUDIT FAILED' if errors else 'STATIC AUDIT OK (runtime/model semantics unverified)')
        for error in errors: print(' -', error)
    return 1 if errors else 0


if __name__ == '__main__': raise SystemExit(main())
