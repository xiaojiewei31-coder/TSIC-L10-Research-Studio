"""One cached five-day screen for eight frozen impact/refill decompositions."""
import argparse
import csv
import hashlib
import json
import math
import statistics
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import cached_screen as base

DATES = base.DATES
NEW = tuple(f'OC{i}' for i in range(131, 139))
NAMES = NEW + ('OC129', 'OC130', 'OC113', 'OC115', 'OC67')
EXPECTED = (1, 1, -1, -1, -1, 1, 1, 1)
GROUPS = {name: (i, *(NAMES.index(ref) for ref in (('OC129', 'OC113') if i < 2 else
          ('OC129', 'OC130') if i in (2, 4) else ('OC130', 'OC129'))))
          for i, name in enumerate(NEW)}
PAIRS = {name: tuple((a, b) for k, a in enumerate(cols) for b in cols[k + 1:])
         for name, cols in GROUPS.items()}
FIELDS = ('label', 'values', 'book_valid', 'side_weight', 'ep_interval', 'ep_active_side',
          'ep_q_pre', 'ep_x_pre', 'ep_c_pre', 'ep_rpost', 'ep_weight',
          'cohort_original', 'cohort_executed', 'cohort_cancelled')


def weighted(d, signal, eligible, weight):
    target, side = d['ep_interval'], d['ep_active_side']
    n = len(d['label'])
    w = np.where(eligible, weight, 0.0)
    return base.sides_to_factor(base.bins(target, side, w * signal, n), base.bins(target, side, w, n))


def project(d):
    reference = base.project(d)
    n = len(d['label'])
    q, x, c, r, g = (d[k] for k in ('ep_q_pre', 'ep_x_pre', 'ep_c_pre', 'ep_rpost', 'ep_weight'))
    new, executed, cancelled = (d[k] for k in ('cohort_original', 'cohort_executed', 'cohort_cancelled'))
    if not np.allclose(new, r + executed + cancelled, atol=1e-6, rtol=1e-10):
        raise ValueError('COHORT_BALANCE')
    depleted = np.minimum(x + c, q)
    hit_weight = g * depleted / q
    side_hit = d['side_weight'] > 0
    hit_sign = side_hit[0].astype(float) - side_hit[1].astype(float)
    hit_sign[~np.any(side_hit, axis=0)] = np.nan
    old_exit = x + c
    old_cancel_share = np.divide(c, old_exit, out=np.zeros_like(c, dtype=float), where=old_exit > 0)
    arrival = new / (q + new)
    survival = np.divide(r, new, out=np.zeros_like(r, dtype=float), where=new > 0)
    sufficiency = np.divide(r, depleted + r, out=np.zeros_like(r, dtype=float), where=depleted + r > 0)
    execution = np.divide(executed, new, out=np.zeros_like(executed, dtype=float), where=new > 0)
    cancellation = np.divide(cancelled, new, out=np.zeros_like(cancelled, dtype=float), where=new > 0)
    exit_total = executed + cancelled
    exit_fill_share = np.divide(executed, exit_total, out=np.zeros_like(executed, dtype=float), where=exit_total > 0)
    values = np.column_stack((
        hit_sign,
        weighted(d, old_cancel_share, old_exit > 0, hit_weight),
        weighted(d, arrival, np.ones(len(q), dtype=bool), hit_weight),
        weighted(d, survival, new > 0, hit_weight),
        weighted(d, sufficiency, depleted + r > 0, hit_weight),
        weighted(d, execution, new > 0, hit_weight),
        weighted(d, cancellation, new > 0, hit_weight),
        weighted(d, exit_fill_share, exit_total > 0, hit_weight),
        reference))
    values[~d['book_valid']] = np.nan
    mask = np.isfinite(values[:, 5]) & np.isfinite(values[:, 6]) & np.isfinite(values[:, 9])
    if not np.allclose(values[mask, 5] - values[mask, 6], values[mask, 9], atol=1e-12, rtol=1e-12):
        raise ValueError('OC130_DECOMPOSITION_PARITY')
    if np.isinf(values).any():
        raise ValueError('FACTOR_INF')
    return values


def empty():
    return {'stocks': 0, 'label_n': 0,
            'factors': [{'stat': base.stat([], []), 'finite': 0, 'inf': 0, 'min': None, 'max': None}
                        for _ in NAMES],
            'groups': {name: {'n': 0, 'pairs': {f'{a}-{b}': base.stat([], []) for a, b in PAIRS[name]}}
                       for name in GROUPS}}


def accumulate(out, d, v):
    label = d['label']
    valid_label = np.isfinite(label)
    out['stocks'] += 1
    out['label_n'] += int(valid_label.sum())
    for i, col in enumerate(v.T):
        e = out['factors'][i]
        finite = np.isfinite(col)
        e['finite'] += int(finite.sum())
        e['inf'] += int(np.isinf(col).sum())
        if finite.any():
            mn, mx = float(col[finite].min()), float(col[finite].max())
            e['min'] = mn if e['min'] is None else min(e['min'], mn)
            e['max'] = mx if e['max'] is None else max(e['max'], mx)
        mask = valid_label & finite
        e['stat'] = base.add(e['stat'], base.stat(col[mask], label[mask]))
    for name, cols in GROUPS.items():
        mask = valid_label & np.all(np.isfinite(v[:, cols]), axis=1)
        group = out['groups'][name]
        group['n'] += int(mask.sum())
        for a, b in PAIRS[name]:
            key = f'{a}-{b}'
            group['pairs'][key] = base.add(group['pairs'][key], base.stat(v[mask, a], v[mask, b]))


def merge(out, part):
    out['stocks'] += part['stocks']
    out['label_n'] += part['label_n']
    for a, b in zip(out['factors'], part['factors']):
        a['stat'] = base.add(a['stat'], b['stat'])
        a['finite'] += b['finite']
        a['inf'] += b['inf']
        for key, fn in (('min', min), ('max', max)):
            if b[key] is not None:
                a[key] = b[key] if a[key] is None else fn(a[key], b[key])
    for name in GROUPS:
        a, b = out['groups'][name], part['groups'][name]
        a['n'] += b['n']
        for key in a['pairs']:
            a['pairs'][key] = base.add(a['pairs'][key], b['pairs'][key])


def shard_job(args):
    cache_root, shard_name = args
    src = Path(cache_root)
    info = json.loads((src / 'shards' / shard_name).read_text())
    out = empty()
    for item in info['cache_files']:
        if 'path' not in item:
            continue
        path = src / item['path']
        if path.stat().st_size != item['size']:
            raise ValueError('CACHE_FILE_SIZE:' + str(path))
        with np.load(path, allow_pickle=False) as file:
            d = {key: file[key] for key in FIELDS}
        accumulate(out, d, project(d))
    if out['stocks'] != sum('path' in x for x in info['cache_files']):
        raise ValueError('CACHE_FILE_COUNT')
    return shard_name, out


def finalize(root, daily, spec, cache_manifest):
    rows, dq, summary, pair_rows, group_dq = [], [], [], [], {}
    for date in DATES:
        day = daily[date]
        entry = {'date': date, 'label_n': day['label_n'], 'factors': {}}
        for i, name in enumerate(NAMES):
            e = day['factors'][i]
            ic = base.corr(e['stat'])
            rows.append({'date': date, 'factor_id': name, 'ic': ic,
                         'n_common': int(e['stat'][0]), 'label_n': day['label_n']})
            entry['factors'][name] = {'finite': e['finite'], 'n_common': int(e['stat'][0]),
                'coverage': e['stat'][0] / day['label_n'], 'inf': e['inf'],
                'minimum': e['min'], 'maximum': e['max'], 'ic_defined': ic is not None}
        dq.append(entry)
    for name in NAMES:
        values = [x['ic'] for x in rows if x['factor_id'] == name]
        finite = [x for x in values if x is not None]
        mean = statistics.mean(finite) if finite else None
        sd = statistics.stdev(finite) if len(finite) > 1 else None
        summary.append({'factor_id': name, 'mean_ic': mean, 'std_ic': sd,
                        'icir': mean / sd if sd and sd > 0 else None,
                        'positive_days': sum(x > 0 for x in finite), 'n_valid_days': len(finite),
                        'daily_min': min(finite) if finite else None,
                        'daily_max': max(finite) if finite else None})
    for name in GROUPS:
        group_dq[name] = [{'date': date, 'n': daily[date]['groups'][name]['n'],
                           'coverage': daily[date]['groups'][name]['n'] / daily[date]['label_n']}
                          for date in DATES]
        for a, b in PAIRS[name]:
            key = f'{a}-{b}'
            stats = base.stat([], [])
            for date in DATES:
                stats = base.add(stats, daily[date]['groups'][name]['pairs'][key])
            pair_rows.append({'group': name, 'left': NAMES[a], 'right': NAMES[b],
                              'n': int(stats[0]), 'rho': base.corr(stats)})
    decisions = {}
    for i, name in enumerate(NEW):
        s = summary[i]
        f = [x['factors'][name] for x in dq]
        dq_ok = all(x['n_common'] >= 100000 and x['coverage'] >= .1 and x['inf'] == 0
                    and x['minimum'] is not None and x['maximum'] > x['minimum'] and x['ic_defined'] for x in f)
        direction_ok = (s['mean_ic'] is not None and EXPECTED[i] * s['mean_ic'] > 0
                        and sum(EXPECTED[i] * x['ic'] > 0 for x in rows if x['factor_id'] == name and x['ic'] is not None) >= 4)
        group_ok = all(x['n'] >= 100000 and x['coverage'] >= .05 for x in group_dq[name])
        related = [x for x in pair_rows if x['group'] == name]
        group_ok &= all(x['rho'] is not None for x in related)
        redundant = any(abs(x['rho']) >= .9 for x in related if name in (x['left'], x['right']) and x['rho'] is not None)
        decisions[name] = {'dq_pass': dq_ok, 'direction_pass': direction_ok,
                           'dedup_group_pass': group_ok, 'redundant_to_reference': redundant,
                           'deep_dive_candidate': bool(dq_ok and direction_ok and group_ok and not redundant)}
    outdir = Path(root) / 'result'
    with (outdir / 'ic_daily.csv').open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=('date', 'factor_id', 'ic', 'n_common', 'label_n'))
        writer.writeheader(); writer.writerows(rows)
    base.write_json(outdir / 'ic_summary.json', {'factors': summary})
    base.write_json(outdir / 'dq_daily.json', {'days': dq, 'groups': group_dq})
    base.write_json(outdir / 'pair_corr.json', pair_rows)
    base.write_json(outdir / 'screen_decision.json', decisions)
    base.write_json(outdir / 'manifest.json', {'code_sha256': base.sha(__file__),
        'spec_sha256': base.sha(spec), 'cache_manifest_sha256': base.sha(cache_manifest),
        'dates': DATES, 'factor_ids': NAMES, 'groups': GROUPS, 'expected_direction': EXPECTED})
    if len(rows) != 65 or len(pair_rows) != 24 or len({(x['date'], x['factor_id']) for x in rows}) != 65:
        raise ValueError('RESULT_CARDINALITY')
    for path in outdir.glob('*.json'):
        json.loads(path.read_text())
    return decisions


def self_check():
    d = {'label': np.array([np.nan, .01, .02]), 'book_valid': np.ones(3, dtype=bool),
         'values': np.full((3, 7), np.nan), 'side_weight': np.array([[0., 1., 0.], [0., 0., 0.]]),
         'ep_interval': np.array([1]), 'ep_active_side': np.array([0]),
         'ep_q_pre': np.array([100.]), 'ep_x_pre': np.array([40.]), 'ep_c_pre': np.array([10.]),
         'ep_rpost': np.array([5.]), 'ep_weight': np.array([1.]),
         'cohort_original': np.array([20.]), 'cohort_executed': np.array([12.]),
         'cohort_cancelled': np.array([3.])}
    d['values'][1, 1] = 50 / 105
    v = project(d)
    expected = (1., .2, 1/6, .25, 5/55, .6, .15, .8)
    assert np.allclose(v[1, :8], expected, atol=1e-12)
    assert np.isnan(v[0, :8]).all() and np.isnan(v[2, :8]).all()
    for key in ('ep_q_pre', 'ep_x_pre', 'ep_c_pre', 'ep_rpost',
                'cohort_original', 'cohort_executed', 'cohort_cancelled'):
        d[key] *= 3
    assert np.allclose(project(d)[1, :8], expected, atol=1e-12)
    d['ep_active_side'][:] = 1
    d['side_weight'] = d['side_weight'][::-1].copy()
    assert np.allclose(project(d)[1, :8], -np.array(expected), atol=1e-12)
    assert abs(expected[3] + expected[5] + expected[6] - 1) < 1e-12
    with tempfile.TemporaryDirectory() as path:
        root = Path(path)
        (root / 'result').mkdir()
        x = np.linspace(-1, 1, 1000)
        daily = {}
        for date in DATES:
            day = empty()
            day['label_n'] = 1000
            for i, factor in enumerate(day['factors']):
                factor.update({'stat': base.stat(x, x + .1 * np.sin(np.arange(1000) + i)),
                               'finite': 1000, 'inf': 0, 'min': -1., 'max': 1.})
            for group in day['groups'].values():
                group['n'] = 1000
                for key in group['pairs']:
                    group['pairs'][key] = base.stat(x, x + .1 * np.sin(np.arange(1000)))
            daily[date] = day
        finalize(root, daily, __file__, __file__)
        assert len(list(csv.DictReader((root / 'result/ic_daily.csv').open()))) == 65
    print(json.dumps({'self_check': 'PASS', 'candidate_count': 8,
                      'anchors': 24, 'finalization_rows': 65, 'pairs': 24}))


def audit(cache_root):
    path = Path(cache_root) / 'cache/20251009_1_0/600519.npz'
    with np.load(path, allow_pickle=False) as file:
        d = {key: file[key] for key in FIELDS}
    v = project(d)
    print(json.dumps({'audit': 'PASS', 'path': str(path), 'rows': len(v),
                      'candidate_finite': [int(np.isfinite(v[:, i]).sum()) for i in range(8)]}))


def run(root, cache_root, spec):
    root, src = Path(root), Path(cache_root)
    if not root.is_dir() or not (root / 'CLAIM').is_file() or (root / 'RUN_STATE.json').exists():
        raise ValueError('ROOT_IDENTITY_OR_NOT_FRESH')
    cache_manifest = src / 'result/manifest.json'
    source = json.loads(cache_manifest.read_text())
    if source['dates'] != list(DATES) or source['factor_ids'][:3] != ['OC113', 'OC115', 'OC67']:
        raise ValueError('CACHE_IDENTITY')
    (root / 'result').mkdir()
    base.write_json(root / 'RUN_STATE.json', {'state': 'RUNNING', 'planned_tasks': 40,
                                             'completed_tasks': 0, 'completed_dates': [], 'errors': 0})
    daily = {}
    start = time.monotonic()
    for date in DATES:
        shards = sorted((src / 'shards').glob(date + '_*.json'))
        if len(shards) != 8:
            raise ValueError('SHARD_COUNT:' + date)
        combined = empty()
        with ProcessPoolExecutor(max_workers=8) as pool:
            for name, part in pool.map(shard_job, [(str(src), p.name) for p in shards]):
                merge(combined, part)
                print(json.dumps({'shard': name, 'stocks': part['stocks']}), flush=True)
        source_day = json.loads((src / 'daily_stats' / (date + '.json')).read_text())
        if combined['label_n'] != source_day['label_n'] or source_day['tasks'] != 8 or not source_day['date_complete']:
            raise ValueError('SOURCE_DAY_CLOSURE:' + date)
        daily[date] = combined
        base.write_json(root / 'daily_stats' / (date + '.json'), combined)
        base.write_json(root / 'RUN_STATE.json', {'state': 'RUNNING', 'planned_tasks': 40,
                            'completed_tasks': len(daily) * 8, 'completed_dates': list(daily), 'errors': 0})
        print(json.dumps({'completed_date': date, 'wall_seconds': time.monotonic() - start}), flush=True)
    decisions = finalize(root, daily, spec, cache_manifest)
    base.write_json(root / 'RUN_STATE.json', {'state': 'COMPLETE', 'validation': 'PASS',
        'planned_tasks': 40, 'completed_tasks': 40, 'completed_dates': list(daily),
        'errors': 0, 'wall_seconds': time.monotonic() - start, 'decision': decisions})
    (root / 'COMPLETE').write_text('COMPLETE\n')
    print(json.dumps({'state': 'COMPLETE', 'wall_seconds': time.monotonic() - start}), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=('self-check', 'audit', 'run'))
    parser.add_argument('--root')
    parser.add_argument('--cache-root', required=True)
    parser.add_argument('--spec')
    args = parser.parse_args()
    if args.mode == 'self-check':
        self_check()
    elif args.mode == 'audit':
        audit(args.cache_root)
    else:
        if not args.root or not args.spec:
            parser.error('run requires --root and --spec')
        run(args.root, args.cache_root, args.spec)
