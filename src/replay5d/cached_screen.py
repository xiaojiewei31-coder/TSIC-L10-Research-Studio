"""Frozen OC129/OC130 five-day screen from the existing impact cache only."""
import argparse
import csv
import hashlib
import json
import math
import os
import statistics
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

DATES = ('20251009', '20251010', '20251013', '20251014', '20251015')
NAMES = ('OC129', 'OC130', 'OC113', 'OC115', 'OC67')
GROUPS = {'A': (0, 2, 4), 'B': (1, 2, 4)}
PAIRS = {g: tuple((a, b) for i, a in enumerate(cols) for b in cols[i + 1:]) for g, cols in GROUPS.items()}


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest().upper()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
    os.replace(tmp, path)


def bins(target, side, weight, n):
    return np.bincount(side.astype(np.int64) * n + target, weights=weight, minlength=2 * n).reshape(2, n)


def sides_to_factor(num, den):
    value = np.divide(num, den, out=np.zeros_like(num, dtype=np.float64), where=den > 0)
    out = value[0] - value[1]
    out[(den[0] <= 0) & (den[1] <= 0)] = np.nan
    return out


def project(d):
    old = d['values']
    n = len(d['label'])
    target, side = d['ep_interval'], d['ep_active_side']
    q, x, c, r, g = (d[k] for k in ('ep_q_pre', 'ep_x_pre', 'ep_c_pre', 'ep_rpost', 'ep_weight'))
    if not (np.all(q > 0) and np.all(g > 0) and np.all((target >= 0) & (target < n))):
        raise ValueError('CACHE_EPISODE_DOMAIN')
    depletion = np.minimum(x + c, q)
    den129 = d['side_weight']
    num129 = bins(target, side, g * depletion / (q + r), n)
    oc129 = sides_to_factor(num129, den129)
    qnew, enew, cnew = (d[k] for k in ('cohort_original', 'cohort_executed', 'cohort_cancelled'))
    if not np.allclose(qnew, r + enew + cnew, atol=1e-6, rtol=1e-10):
        raise ValueError('CACHE_COHORT_BALANCE')
    eligible = qnew > 0
    h = np.where(eligible, g * depletion / q, 0.0)
    contrast = np.divide(enew - cnew, qnew, out=np.zeros_like(qnew, dtype=np.float64), where=eligible)
    oc130 = sides_to_factor(bins(target, side, h * contrast, n), bins(target, side, h, n))
    values = np.column_stack((oc129, oc130, old[:, 0], old[:, 1], old[:, 2]))
    values[~d['book_valid']] = np.nan
    if np.isinf(values).any():
        raise ValueError('FACTOR_INF')
    both = (den129[0] > 0) & (den129[1] > 0) & d['book_valid']
    if not np.allclose(oc129[both], old[both, 1], atol=1e-12, rtol=1e-12):
        raise ValueError('OC129_OC115_BILATERAL_PARITY')
    return values


def stat(x, y):
    if len(x) == 0:
        return [0, 0., 0., 0., 0., 0.]
    return [len(x), float(np.sum(x)), float(np.sum(y)), float(np.dot(x, y)), float(np.dot(x, x)), float(np.dot(y, y))]


def add(a, b):
    return [x + y for x, y in zip(a, b)]


def corr(v):
    n, sx, sy, sxy, sx2, sy2 = v
    dx, dy = n * sx2 - sx * sx, n * sy2 - sy * sy
    return (n * sxy - sx * sy) / math.sqrt(dx * dy) if n >= 2 and dx > 0 and dy > 0 else None


def empty():
    return {'stocks': 0, 'label_n': 0,
            'factors': [{'stat': stat([], []), 'finite': 0, 'inf': 0, 'min': None, 'max': None} for _ in NAMES],
            'groups': {g: {'n': 0, 'pairs': {f'{a}-{b}': stat([], []) for a, b in PAIRS[g]}} for g in GROUPS}}


def accumulate(out, d, v):
    y = d['label']
    lv = np.isfinite(y)
    out['stocks'] += 1
    out['label_n'] += int(lv.sum())
    for i, col in enumerate(v.T):
        e = out['factors'][i]
        finite = np.isfinite(col)
        e['finite'] += int(finite.sum())
        e['inf'] += int(np.isinf(col).sum())
        if finite.any():
            mn, mx = float(col[finite].min()), float(col[finite].max())
            e['min'] = mn if e['min'] is None else min(e['min'], mn)
            e['max'] = mx if e['max'] is None else max(e['max'], mx)
        e['stat'] = add(e['stat'], stat(col[lv & finite], y[lv & finite]))
    for group, cols in GROUPS.items():
        mask = lv & np.all(np.isfinite(v[:, cols]), axis=1)
        g = out['groups'][group]
        g['n'] += int(mask.sum())
        for a, b in PAIRS[group]:
            key = f'{a}-{b}'
            g['pairs'][key] = add(g['pairs'][key], stat(v[mask, a], v[mask, b]))


def merge(out, part):
    out['stocks'] += part['stocks']
    out['label_n'] += part['label_n']
    for a, b in zip(out['factors'], part['factors']):
        a['stat'] = add(a['stat'], b['stat'])
        for key in ('finite', 'inf'):
            a[key] += b[key]
        for key, choose in (('min', min), ('max', max)):
            if b[key] is not None:
                a[key] = b[key] if a[key] is None else choose(a[key], b[key])
    for group in GROUPS:
        a, b = out['groups'][group], part['groups'][group]
        a['n'] += b['n']
        for key in a['pairs']:
            a['pairs'][key] = add(a['pairs'][key], b['pairs'][key])


def shard_job(args):
    cache_root, shard_name = args
    src = Path(cache_root)
    info = json.loads((src / 'shards' / shard_name).read_text())
    out = empty()
    t = time.monotonic()
    for item in info['cache_files']:
        if 'path' not in item:
            continue
        path = src / item['path']
        if path.stat().st_size != item['size']:
            raise ValueError('CACHE_FILE_SIZE:' + str(path))
        with np.load(path, allow_pickle=False) as file:
            d = {k: file[k] for k in ('label', 'values', 'book_valid', 'side_weight', 'ep_interval',
                                     'ep_active_side', 'ep_q_pre', 'ep_x_pre', 'ep_c_pre', 'ep_rpost',
                                     'ep_weight', 'cohort_original', 'cohort_executed', 'cohort_cancelled')}
        accumulate(out, d, project(d))
    if out['stocks'] != sum('path' in item for item in info['cache_files']):
        raise ValueError('CACHE_FILE_COUNT')
    return shard_name, out, time.monotonic() - t


def finalize(root, daily, spec, cache_manifest):
    root = Path(root)
    rows, summary, dq = [], [], []
    for date in DATES:
        day = daily[date]
        entry = {'date': date, 'label_n': day['label_n'], 'factors': {}}
        for i, name in enumerate(NAMES):
            e = day['factors'][i]
            ic = corr(e['stat'])
            rows.append({'date': date, 'factor_id': name, 'ic': ic, 'n_common': int(e['stat'][0]), 'label_n': day['label_n']})
            entry['factors'][name] = {'finite': e['finite'], 'n_common': int(e['stat'][0]),
                                      'coverage': e['stat'][0] / day['label_n'], 'inf': e['inf'],
                                      'minimum': e['min'], 'maximum': e['max'], 'ic_defined': ic is not None}
        dq.append(entry)
    for name in NAMES:
        vals = [x['ic'] for x in rows if x['factor_id'] == name]
        if any(x is None for x in vals):
            summary.append({'factor_id': name, 'mean_ic': None, 'std_ic': None, 'icir': None,
                            'positive_days': sum(x is not None and x > 0 for x in vals)})
        else:
            mean, sd = statistics.mean(vals), statistics.stdev(vals)
            summary.append({'factor_id': name, 'mean_ic': mean, 'std_ic': sd, 'icir': mean / sd if sd > 0 else None,
                            'positive_days': sum(x > 0 for x in vals)})
    pair_rows, group_dq = [], {}
    for group in GROUPS:
        counts = [daily[date]['groups'][group]['n'] for date in DATES]
        group_dq[group] = [{'date': date, 'n': n, 'coverage': n / daily[date]['label_n']}
                           for date, n in zip(DATES, counts)]
        for a, b in PAIRS[group]:
            key = f'{a}-{b}'
            pooled = stat([], [])
            for date in DATES:
                pooled = add(pooled, daily[date]['groups'][group]['pairs'][key])
            pair_rows.append({'group': group, 'left': NAMES[a], 'right': NAMES[b],
                              'n': int(pooled[0]), 'rho': corr(pooled)})
    decisions = {}
    for name, group in (('OC129', 'A'), ('OC130', 'B')):
        fs = next(x for x in summary if x['factor_id'] == name)
        fd = [x['factors'][name] for x in dq]
        dq_ok = all(x['n_common'] >= 100000 and x['coverage'] >= .10 and x['inf'] == 0
                    and x['minimum'] is not None and x['maximum'] > x['minimum'] and x['ic_defined'] for x in fd)
        direction_ok = fs['mean_ic'] is not None and fs['mean_ic'] > 0 and fs['positive_days'] >= 4
        group_ok = all(x['n'] >= 100000 and x['coverage'] >= .05 for x in group_dq[group])
        relevant = [x for x in pair_rows if x['group'] == group]
        group_ok = group_ok and all(x['rho'] is not None for x in relevant)
        redundant = any(x['left'] == name or x['right'] == name for x in relevant if x['rho'] is not None and abs(x['rho']) >= .90)
        decisions[name] = {'dq_pass': dq_ok, 'direction_pass': direction_ok,
                           'dedup_group_pass': group_ok, 'redundant': redundant,
                           'enter_39d': bool(dq_ok and direction_ok and group_ok and not redundant)}
    with (root / 'result' / 'ic_daily.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=('date', 'factor_id', 'ic', 'n_common', 'label_n'))
        w.writeheader(); w.writerows(rows)
    write_json(root / 'result' / 'ic_summary.json', {'factors': summary})
    write_json(root / 'result' / 'dq_daily.json', {'days': dq, 'groups': group_dq})
    write_json(root / 'result' / 'pair_corr.json', pair_rows)
    write_json(root / 'result' / 'screen_decision.json', decisions)
    write_json(root / 'result' / 'manifest.json', {'code_sha256': sha(__file__), 'spec_sha256': sha(spec),
                                                 'cache_manifest_sha256': sha(cache_manifest), 'dates': DATES,
                                                 'factor_ids': NAMES, 'groups': GROUPS})
    if len(rows) != 25 or len(pair_rows) != 6 or len({(x['date'], x['factor_id']) for x in rows}) != 25:
        raise ValueError('FINALIZATION_CARDINALITY')
    for path in (root / 'result').glob('*.json'):
        json.loads(path.read_text())
    return decisions


def self_check():
    n = 4
    def sample(side=0, scale=1):
        return {'label': np.array([np.nan, .01, .02, np.nan]), 'book_valid': np.ones(n, bool),
                'values': np.full((n, 7), np.nan), 'side_weight': np.array([[0., 1., 0., 0.], [0., 0., 0., 0.]]) if side == 0 else np.array([[0., 0., 0., 0.], [0., 1., 0., 0.]]),
                'ep_interval': np.array([1]), 'ep_active_side': np.array([side], dtype=np.int8),
                'ep_q_pre': np.array([100. * scale]), 'ep_x_pre': np.array([40. * scale]),
                'ep_c_pre': np.array([0.]), 'ep_rpost': np.array([20. * scale]),
                'ep_weight': np.array([1.]), 'cohort_original': np.array([20. * scale]),
                'cohort_executed': np.array([0.]), 'cohort_cancelled': np.array([0.])}
    for side in (0, 1):
        for scale in (1, 3):
            d = sample(side, scale); d['values'][1, 0] = .2
            v = project(d)
            sign = 1 if side == 0 else -1
            assert abs(v[1, 0] - sign / 3) < 1e-12
            assert v[1, 1] == 0 and math.isnan(v[0, 0])
    d = sample(); d['cohort_original'][0] = 20.; d['cohort_executed'][0] = 12.;d['cohort_cancelled'][0] = 3.;d['ep_rpost'][0] = 5.
    assert abs(project(d)[1, 1] - .45) < 1e-12
    d = sample()
    d['side_weight'][:] = 0
    for key in ('ep_interval', 'ep_active_side', 'ep_q_pre', 'ep_x_pre', 'ep_c_pre', 'ep_rpost',
                'ep_weight', 'cohort_original', 'cohort_executed', 'cohort_cancelled'):
        d[key] = d[key][:0]
    d['cohort_original'] = np.array([], dtype=np.int64)
    d['cohort_executed'] = np.array([], dtype=np.int64)
    d['cohort_cancelled'] = np.array([], dtype=np.int64)
    assert np.isnan(project(d)[:, :2]).all()
    z = stat(np.array([1., 2., 3.]), np.array([2., 4., 6.]))
    assert abs(corr(z) - 1) < 1e-12
    assert add(stat(np.array([1.]), np.array([2.])), stat(np.array([2., 3.]), np.array([4., 6.]))) == z
    print(json.dumps({'self_check': 'PASS', 'anchors': 5, 'candidate_count': 2, 'pair_count': 6}))


def audit(cache_root):
    path = Path(cache_root) / 'cache/20251009_1_0/600519.npz'
    with np.load(path, allow_pickle=False) as file:
        d = {k: file[k] for k in file.files}
    v = project(d)
    print(json.dumps({'audit': 'PASS', 'path': str(path), 'rows': len(v),
                      'oc129_finite': int(np.isfinite(v[:, 0]).sum()),
                      'oc130_finite': int(np.isfinite(v[:, 1]).sum()),
                      'bilateral_parity': True}))


def run(root, cache_root, spec):
    root, cache_root = Path(root), Path(cache_root)
    if not root.is_dir() or not (root / 'CLAIM').is_file():
        raise ValueError('LAUNCH_ROOT_IDENTITY')
    if (root / 'RUN_STATE.json').exists() or (root / 'result').exists() or (root / 'COMPLETE').exists():
        raise FileExistsError('LAUNCH_ROOT_NOT_FRESH')
    cache_manifest = cache_root / 'result/manifest.json'
    source = json.loads(cache_manifest.read_text())
    if source['dates'] != list(DATES) or source['factor_ids'][:3] != ['OC113', 'OC115', 'OC67']:
        raise ValueError('CACHE_MANIFEST_IDENTITY')
    (root / 'result').mkdir()
    write_json(root / 'RUN_STATE.json', {'state': 'RUNNING', 'planned_tasks': 40,
                                       'completed_tasks': 0, 'completed_dates': [], 'errors': 0})
    daily = {}
    start = time.monotonic()
    for date in DATES:
        shards = sorted((cache_root / 'shards').glob(date + '_*.json'))
        if len(shards) != 8:
            raise ValueError('SHARD_COUNT:' + date)
        result = empty()
        with ProcessPoolExecutor(max_workers=8) as pool:
            pieces = list(pool.map(shard_job, [(str(cache_root), p.name) for p in shards]))
        for name, part, elapsed in pieces:
            merge(result, part)
            print(json.dumps({'shard': name, 'stocks': part['stocks'], 'worker_seconds': elapsed}), flush=True)
        source_d = json.loads((cache_root / 'daily_stats' / (date + '.json')).read_text())
        if result['label_n'] != source_d['label_n'] or source_d['tasks'] != 8 or not source_d['date_complete'] or result['stocks'] > source_d['stocks']:
            raise ValueError('SOURCE_DAILY_CLOSURE:' + date)
        daily[date] = result
        write_json(root / 'daily_stats' / (date + '.json'), result)
        write_json(root / 'RUN_STATE.json', {'state': 'RUNNING', 'planned_tasks': 40,
                                           'completed_tasks': len(daily) * 8,
                                           'completed_dates': list(daily), 'errors': 0})
        print(json.dumps({'completed_date': date, 'wall_seconds': time.monotonic() - start}), flush=True)
    decisions = finalize(root, daily, spec, cache_manifest)
    write_json(root / 'RUN_STATE.json', {'state': 'COMPLETE', 'validation': 'PASS', 'planned_tasks': 40,
                                       'completed_tasks': 40, 'completed_dates': list(daily),
                                       'errors': 0, 'wall_seconds': time.monotonic() - start,
                                       'decision': decisions})
    (root / 'COMPLETE').write_text('COMPLETE\n')
    print(json.dumps({'state': 'COMPLETE', 'wall_seconds': time.monotonic() - start, 'decision': decisions}), flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=('self-check', 'audit', 'run'))
    p.add_argument('--root')
    p.add_argument('--cache-root', required=True)
    p.add_argument('--spec')
    args = p.parse_args()
    if args.mode == 'self-check':
        self_check()
    elif args.mode == 'audit':
        audit(args.cache_root)
    else:
        if not args.root or not args.spec:
            p.error('run requires --root and --spec')
        run(args.root, args.cache_root, args.spec)
