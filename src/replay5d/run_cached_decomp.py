"""One-pass cached five-day batch for OC159–OC161 and frozen references."""
import argparse
import csv
import hashlib
import json
import math
import os
import statistics
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import cached_screen as base
import mechanism_screen_oc131_oc138 as prior
from oc159_oc161_factors import CANDIDATES, GROUPS, NAMES, project

DATES = base.DATES
HERE = Path(__file__).resolve().parent
KEYS = ('label', 'session', 'values', 'book_valid', 'side_weight', 'ep_interval',
        'ep_active_side', 'ep_q_pre', 'ep_x_pre', 'ep_c_pre', 'ep_rpost', 'ep_weight')
PAIRS = {g: tuple((a, b) for i, a in enumerate(names) for b in names[i + 1:])
         for g, names in GROUPS.items()}


def empty():
    return {'stocks': 0, 'label_n': 0,
            'factors': {name: {'stat': [0, 0., 0., 0., 0., 0.], 'finite': 0,
                               'nonzero': 0, 'inf': 0, 'min': None, 'max': None} for name in NAMES},
            'groups': {name: {'n': 0, 'pairs': {f'{a}-{b}': [0, 0., 0., 0., 0., 0.]
                                                for a, b in PAIRS[name]}} for name in GROUPS}}


def accumulate(acc, d, values):
    label = d['label']
    lv = np.isfinite(label)
    acc['stocks'] += 1
    acc['label_n'] += int(lv.sum())
    for i, name in enumerate(NAMES):
        col = values[:, i]
        finite = np.isfinite(col)
        e = acc['factors'][name]
        e['finite'] += int(finite.sum())
        e['nonzero'] += int(np.count_nonzero(col[finite]))
        e['inf'] += int(np.isinf(col).sum())
        if finite.any():
            mn, mx = float(col[finite].min()), float(col[finite].max())
            e['min'] = mn if e['min'] is None else min(e['min'], mn)
            e['max'] = mx if e['max'] is None else max(e['max'], mx)
        e['stat'] = base.add(e['stat'], base.stat(col[lv & finite], label[lv & finite]))
    lookup = {name: i for i, name in enumerate(NAMES)}
    for name, members in GROUPS.items():
        cols = [lookup[x] for x in members]
        mask = lv & np.all(np.isfinite(values[:, cols]), axis=1)
        group = acc['groups'][name]
        group['n'] += int(mask.sum())
        for a, b in PAIRS[name]:
            key = f'{a}-{b}'
            group['pairs'][key] = base.add(group['pairs'][key],
                                           base.stat(values[mask, lookup[a]], values[mask, lookup[b]]))


def merge(target, source):
    target['stocks'] += source['stocks']
    target['label_n'] += source['label_n']
    for name in NAMES:
        a, b = target['factors'][name], source['factors'][name]
        a['stat'] = base.add(a['stat'], b['stat'])
        for key in ('finite', 'nonzero', 'inf'):
            a[key] += b[key]
        for key, choose in (('min', min), ('max', max)):
            if b[key] is not None:
                a[key] = b[key] if a[key] is None else choose(a[key], b[key])
    for name in GROUPS:
        a, b = target['groups'][name], source['groups'][name]
        a['n'] += b['n']
        for key in a['pairs']:
            a['pairs'][key] = base.add(a['pairs'][key], b['pairs'][key])


def shard_job(args):
    cache_root, shard_file = args
    source = Path(cache_root)
    info = json.loads((source / 'shards' / shard_file).read_text(encoding='utf-8'))
    acc = empty()
    started = time.perf_counter()
    for item in info['cache_files']:
        if 'path' not in item:
            continue
        path = source / item['path']
        if path.stat().st_size != item['size']:
            raise ValueError(f'CACHE_FILE_SIZE:{path}')
        if base.sha(path) != item['sha256'].upper():
            raise ValueError(f'CACHE_FILE_SHA:{path}')
        with np.load(path, allow_pickle=False) as f:
            d = {key: f[key] for key in KEYS}
        values = project(d)
        accumulate(acc, d, values)
    if acc['stocks'] != sum('path' in x for x in info['cache_files']):
        raise ValueError(f'CACHE_FILE_COUNT:{shard_file}')
    return shard_file, acc, time.perf_counter() - started


def finalize(root, daily, spec, source_manifest):
    result = root / 'result'
    result.mkdir(exist_ok=True)
    rows, summaries, dq, pair_rows, group_dq, decisions = [], [], [], [], {}, {}
    for date in DATES:
        day = daily[date]
        entry = {'date': date, 'label_n': day['label_n'], 'factors': {}}
        for name in NAMES:
            e = day['factors'][name]
            ic = base.corr(e['stat'])
            n = e['stat'][0]
            rows.append({'date': date, 'factor_id': name, 'ic': ic,
                         'n_common': n, 'label_n': day['label_n']})
            entry['factors'][name] = {'n_common': n, 'coverage': n / day['label_n'],
                                      'finite': e['finite'], 'nonzero': e['nonzero'], 'inf': e['inf'],
                                      'minimum': e['min'], 'maximum': e['max'], 'ic_defined': ic is not None}
        dq.append(entry)
    for name in NAMES:
        vals = [r['ic'] for r in rows if r['factor_id'] == name]
        if any(v is None for v in vals):
            summaries.append({'factor_id': name, 'mean_ic': None, 'std_ic': None,
                              'icir': None, 'positive_days': sum(v is not None and v > 0 for v in vals)})
        else:
            mean, sd = statistics.mean(vals), statistics.stdev(vals)
            summaries.append({'factor_id': name, 'mean_ic': mean, 'std_ic': sd,
                              'icir': mean / sd if sd > 0 else None,
                              'positive_days': sum(v > 0 for v in vals)})
    for name in GROUPS:
        counts = [daily[date]['groups'][name]['n'] for date in DATES]
        group_dq[name] = [{'date': date, 'n': n, 'coverage': n / daily[date]['label_n']}
                          for date, n in zip(DATES, counts)]
        for a, b in PAIRS[name]:
            key = f'{a}-{b}'
            pooled = [0, 0., 0., 0., 0., 0.]
            for date in DATES:
                pooled = base.add(pooled, daily[date]['groups'][name]['pairs'][key])
            pair_rows.append({'group': name, 'left': a, 'right': b,
                              'n': pooled[0], 'rho': base.corr(pooled)})
    for name in CANDIDATES:
        row = next(x for x in summaries if x['factor_id'] == name)
        fd = [x['factors'][name] for x in dq]
        dq_pass = all(x['n_common'] >= 100000 and x['coverage'] >= .10 and x['inf'] == 0
                      and x['minimum'] is not None and x['maximum'] > x['minimum'] and x['ic_defined'] for x in fd)
        direction_pass = row['mean_ic'] is not None and row['mean_ic'] > 0 and row['positive_days'] >= 4
        group_pass = all(x['n'] >= 100000 and x['coverage'] >= .05 for x in group_dq[name])
        group_pairs = [x for x in pair_rows if x['group'] == name]
        group_pass = group_pass and all(x['rho'] is not None for x in group_pairs)
        redundant = any((x['left'] == name or x['right'] == name) and abs(x['rho']) >= .90
                        for x in group_pairs if x['rho'] is not None)
        decisions[name] = {'dq_pass': dq_pass, 'direction_pass': direction_pass,
                           'dedup_group_pass': group_pass, 'redundant': redundant,
                           'enter_39d': bool(dq_pass and direction_pass and group_pass and not redundant)}
    assert len(rows) == len(DATES) * len(NAMES) == 35
    assert len(pair_rows) == sum(len(x) for x in PAIRS.values()) == 18
    assert len({(r['date'], r['factor_id']) for r in rows}) == 35
    with (result / 'ic_daily.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=('date', 'factor_id', 'ic', 'n_common', 'label_n'))
        writer.writeheader(); writer.writerows(rows)
    base.write_json(result / 'ic_summary.json', {'factors': summaries})
    base.write_json(result / 'dq_daily.json', {'days': dq, 'groups': group_dq})
    base.write_json(result / 'pair_corr.json', pair_rows)
    base.write_json(result / 'screen_decision.json', decisions)
    base.write_json(result / 'manifest.json', {'dates': list(DATES), 'factor_ids': list(NAMES),
        'groups': GROUPS, 'spec_sha256': base.sha(spec), 'candidate_code_sha256': base.sha(HERE / 'oc159_oc161_factors.py'),
        'runner_code_sha256': base.sha(__file__), 'cache_manifest_sha256': base.sha(source_manifest)})
    for path in result.glob('*.json'):
        json.loads(path.read_text(encoding='utf-8'), parse_constant=lambda v: (_ for _ in ()).throw(ValueError(v)))
    return decisions


def fixture():
    n = 14
    d = {'label': np.sin(np.arange(n)), 'session': np.ones(n, dtype=np.int64),
         'values': np.zeros((n, 7)), 'book_valid': np.ones(n, bool),
         'side_weight': np.zeros((2, n)), 'ep_interval': np.array([1]),
         'ep_active_side': np.array([0]), 'ep_q_pre': np.array([100.]),
         'ep_x_pre': np.array([40.]), 'ep_c_pre': np.array([20.]),
         'ep_rpost': np.array([20.]), 'ep_weight': np.array([1.])}
    d['side_weight'][0, 1] = 1
    return d


def self_check(spec):
    d = fixture()
    v = project(d)
    assert math.isclose(v[1, 0], 1 / 3) and math.isclose(v[1, 1], 1 / 6)
    assert math.isclose(v[1, 3], .5) and np.isnan(v[0, :4]).all()
    assert np.isnan(v[:10, 2]).all() and math.isclose(v[10, 2], 1 / 3)
    mirrored = fixture(); mirrored['ep_active_side'][0] = 1
    mirrored['side_weight'][0, 1] = 0; mirrored['side_weight'][1, 1] = 1
    mv = project(mirrored)
    assert np.allclose(v[1, :4], -mv[1, :4], equal_nan=True)
    scaled = fixture()
    for key in ('ep_q_pre', 'ep_x_pre', 'ep_c_pre', 'ep_rpost'):
        scaled[key] *= 3
    assert np.allclose(v[:, :4], project(scaled)[:, :4], equal_nan=True)
    later = fixture(); later['ep_interval'][0] = 11
    later['side_weight'][0, 1] = 0; later['side_weight'][0, 11] = 1
    assert np.isnan(project(later)[10, 2])
    reset = fixture(); reset['session'][8:] = 2
    assert np.isnan(project(reset)[:, 2]).all()
    bad = fixture(); bad['book_valid'][5] = False
    assert np.isnan(project(bad)[10, 2])
    # Exercise the actual finalization/write/read path with sufficient statistics.
    with tempfile.TemporaryDirectory(prefix='oc159_oc161_smoke_') as temp:
        root = Path(temp); daily = {}
        for date in DATES:
            acc = empty(); accumulate(acc, d, v); daily[date] = acc
        source = root / 'source.json'; source.write_text('{}')
        finalize(root, daily, spec, source)
        assert len(list(csv.DictReader((root / 'result/ic_daily.csv').open()))) == 35
        assert len(json.loads((root / 'result/pair_corr.json').read_text())) == 18
    print(json.dumps({'self_check': 'PASS', 'anchors': 8, 'finalization': 'PASS'}), flush=True)


def audit(cache_root):
    path = Path(cache_root) / 'cache/20251009_1_0/600519.npz'
    with np.load(path, allow_pickle=False) as f:
        d = {key: f[key] for key in f.files}
    v = project(d)
    old = base.project(d)[:, 0]
    other = prior.project(d)[:, 1]
    np.testing.assert_allclose(v[:, 3], old, atol=1e-12, rtol=1e-12, equal_nan=True)
    np.testing.assert_allclose(v[:, 6], other, atol=1e-12, rtol=1e-12, equal_nan=True)
    print(json.dumps({'audit': 'PASS', 'rows': len(v),
        'finite': np.isfinite(v[:, :3]).sum(axis=0).astype(int).tolist(),
        'oc129_parity': 'PASS', 'oc132_parity': 'PASS'}), flush=True)


def run(root, cache_root, spec):
    root, cache_root, spec = Path(root), Path(cache_root), Path(spec)
    if not root.is_dir() or not (root / 'CLAIM').is_file() or (root / 'RUN_STATE.json').exists():
        raise RuntimeError('FRESH_ROOT_IDENTITY')
    source_manifest = cache_root / 'result/manifest.json'
    source = json.loads(source_manifest.read_text(encoding='utf-8'))
    if source['dates'] != list(DATES) or source['factor_ids'][:3] != ['OC113', 'OC115', 'OC67']:
        raise RuntimeError('CACHE_MANIFEST_IDENTITY')
    started = time.perf_counter()
    daily = {}
    base.write_json(root / 'RUN_STATE.json', {'state': 'RUNNING', 'planned_tasks': 40,
        'completed_tasks': 0, 'completed_dates': [], 'errors': 0})
    for date in DATES:
        files = sorted((cache_root / 'shards').glob(f'{date}_*.json'))
        if len(files) != 8:
            raise RuntimeError(f'SHARD_COUNT:{date}:{len(files)}')
        acc = empty()
        with ProcessPoolExecutor(max_workers=8) as pool:
            pieces = list(pool.map(shard_job, [(str(cache_root), p.name) for p in files]))
        for filename, part, seconds in pieces:
            merge(acc, part)
            base.write_json(root / 'shards' / filename, {'source_shard': filename, 'stats': part,
                                                        'worker_seconds': seconds})
            print(json.dumps({'shard': filename, 'stocks': part['stocks'], 'seconds': seconds}), flush=True)
        expected = json.loads((cache_root / 'daily_stats' / f'{date}.json').read_text(encoding='utf-8'))
        # Source stocks includes NO_ACTIVE_SESSION rows without NPZ or labels.
        if acc['label_n'] != expected['label_n'] or acc['stocks'] > expected['stocks'] or not expected['date_complete']:
            raise RuntimeError(f'SOURCE_DAILY_PARITY:{date}')
        daily[date] = acc
        base.write_json(root / 'daily_stats' / f'{date}.json', acc)
        base.write_json(root / 'RUN_STATE.json', {'state': 'RUNNING', 'planned_tasks': 40,
            'completed_tasks': 8 * len(daily), 'completed_dates': list(daily), 'errors': 0})
    decisions = finalize(root, daily, spec, source_manifest)
    base.write_json(root / 'RUN_STATE.json', {'state': 'COMPLETE', 'validation': 'PASS',
        'planned_tasks': 40, 'completed_tasks': 40, 'completed_dates': list(DATES),
        'errors': 0, 'wall_seconds': time.perf_counter() - started, 'decisions': decisions})
    (root / 'COMPLETE').write_text('COMPLETE\n', encoding='utf-8')
    print(json.dumps({'state': 'COMPLETE', 'wall_seconds': time.perf_counter() - started}), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=('self-check', 'audit', 'run'))
    parser.add_argument('--root')
    parser.add_argument('--cache-root', required=True)
    parser.add_argument('--spec')
    args = parser.parse_args()
    spec = args.spec or str(HERE / 'OC159_OC161_5D_SPEC.md')
    if args.mode == 'self-check':
        self_check(spec)
    elif args.mode == 'audit':
        audit(args.cache_root)
    else:
        if not args.root:
            parser.error('run requires --root')
        run(args.root, args.cache_root, spec)
