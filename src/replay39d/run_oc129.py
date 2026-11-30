"""Single-factor OC129 replay from an already accepted 39-day foundation cache.

The customer supplies the cache and two accepted decoder/projection modules. This
file contains no connection settings and never queries or rebuilds market data.
"""
import argparse
import csv
import hashlib
import importlib
import io
import json
import math
import os
import statistics
import time
import traceback
import zipfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np


DATES = ('20251103', '20251104', '20251105', '20251106', '20251107',
         '20251110', '20251111', '20251112', '20251113', '20251114',
         '20251117', '20251118', '20251119', '20251120', '20251121',
         '20251124', '20251125', '20251126', '20251127', '20251128',
         '20251201', '20251202', '20251203', '20251204', '20251205',
         '20251208', '20251209', '20251210', '20251211', '20251212',
         '20251215', '20251216', '20251217', '20251218', '20251219',
         '20251222', '20251223', '20251224', '20251225')
FOUNDATION = CACHE = SOURCE_IDENTITY = None


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def strict_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'),
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    with tmp.open('w', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(tmp, path)


def setup_worker(cache, foundation_dir, expected):
    global FOUNDATION, CACHE, SOURCE_IDENTITY
    import sys
    sys.path.insert(0, str(foundation_dir))
    FOUNDATION = importlib.import_module('foundation')
    CACHE = Path(cache)
    SOURCE_IDENTITY = FOUNDATION.identity()
    if SOURCE_IDENTITY != expected:
        raise ValueError('FOUNDATION_IDENTITY_HOLD')


def stat(x, y):
    return [int(len(x)), float(np.sum(x)), float(np.sum(y)), float(np.dot(x, y)),
            float(np.dot(x, x)), float(np.dot(y, y))]


def corr(items):
    n, sx, sy, sxy, sx2, sy2 = items
    dx, dy = n * sx2 - sx * sx, n * sy2 - sy * sy
    return (n * sxy - sx * sy) / math.sqrt(dx * dy) if n >= 2 and dx > 0 and dy > 0 else None


def project_oc129(shared, episodes, label):
    """Accepted OC129 expression, isolated from OC130/OC113 projection work."""
    n = len(label)
    target = episodes['interval'].astype(np.int64, copy=False)
    side = episodes['active_side'].astype(np.int64, copy=False)
    q, x, c, r, weight = (episodes[key].astype(float, copy=False) for key in
                          ('q_pre', 'x_pre', 'c_pre', 'rpost', 'weight'))
    if (np.any(q <= 0) or np.any(x < 0) or np.any(c < 0) or np.any(r < 0) or
        np.any(weight <= 0) or np.any(target < 0) or np.any(target >= n) or
        np.any((side != 0) & (side != 1))):
        raise ValueError('EPISODE_DOMAIN_HOLD')
    index = side * n + target
    den = np.bincount(index, weights=weight, minlength=2 * n).reshape(2, n)
    depleted = np.minimum(x + c, q)
    num = np.bincount(index, weights=weight * depleted / (q + r),
                      minlength=2 * n).reshape(2, n)
    sides = np.divide(num, den, out=np.zeros_like(num, dtype=float), where=den > 0)
    value = sides[0] - sides[1]
    value[(den[0] <= 0) & (den[1] <= 0)] = np.nan
    session = shared['session_id']
    invalid = np.cumsum(~shared['book_valid'])
    starts = np.maximum.accumulate(np.where(np.r_[True, session[1:] != session[:-1]],
                                             np.arange(n), -1))
    before = np.zeros(n, dtype=np.int64)
    good = starts > 0
    before[good] = invalid[starts[good] - 1]
    value[(invalid - before) > 0] = np.nan
    return value


def worker(task):
    date, exchange, _, _, part = task
    shard = CACHE / f'{date}_{exchange}_{part}'
    meta = strict_json(shard / 'manifest.json')
    if meta['identity'] != SOURCE_IDENTITY or meta['task'] != task:
        raise ValueError('CACHE_IDENTITY_HOLD')
    archive = shard / 'stocks.zip'
    expected_size = meta['files']['stocks.zip']['size']
    if archive.stat().st_size != expected_size or expected_size > 2 * 1024 ** 3:
        raise ValueError('CACHE_SIZE_HOLD')
    packed_bytes = archive.read_bytes()
    if len(packed_bytes) != expected_size or hashlib.sha256(packed_bytes).hexdigest().upper() != meta['files']['stocks.zip']['sha256'].upper():
        raise ValueError('CACHE_SHA_HOLD')
    total = np.zeros(6, dtype=float)
    stocks = label_n = finite = inf = 0
    low = high = None
    # Keep the validated compressed bytes in memory for ZIP decoding. This
    # preserves the full-file SHA gate while avoiding a second physical read.
    with zipfile.ZipFile(io.BytesIO(packed_bytes)) as packed:
        for member in packed.namelist():
            data = FOUNDATION.decode(packed.read(member))
            shared, episodes, label = data['shared'], data['episodes'], data['label']
            value = project_oc129(shared, episodes, label)
            if len(value) != len(label) or np.isinf(value).any():
                raise ValueError('FACTOR_ROWS_OR_INF_HOLD')
            valid_label = np.isfinite(label)
            valid_factor = np.isfinite(value)
            stocks += 1
            label_n += int(valid_label.sum())
            finite += int(valid_factor.sum())
            inf += int(np.isinf(value).sum())
            if valid_factor.any():
                lo, hi = float(value[valid_factor].min()), float(value[valid_factor].max())
                low = lo if low is None else min(low, lo)
                high = hi if high is None else max(high, hi)
            mask = valid_label & valid_factor
            total += stat(value[mask], label[mask])
    return {'task': task, 'stocks': stocks, 'label_n': label_n, 'finite': finite,
            'inf': inf, 'minimum': low, 'maximum': high, 'stat': total.tolist()}


def fold(date, pieces, identity):
    if len(pieces) != 8 or len({tuple(p['task']) for p in pieces}) != 8:
        raise ValueError('SHARD_CLOSURE_HOLD')
    total = np.sum([p['stat'] for p in pieces], axis=0).tolist()
    labels = sum(p['label_n'] for p in pieces)
    lows = [p['minimum'] for p in pieces if p['minimum'] is not None]
    highs = [p['maximum'] for p in pieces if p['maximum'] is not None]
    ic = corr(total)
    low, high = min(lows) if lows else None, max(highs) if highs else None
    coverage = int(total[0]) / labels if labels else None
    return {'date': date, 'identity': identity, 'shards': sorted(f"{p['task'][0]}_{p['task'][1]}_{p['task'][4]}" for p in pieces),
            'stocks': sum(p['stocks'] for p in pieces), 'label_n': labels,
            'n_common': int(total[0]), 'finite': sum(p['finite'] for p in pieces),
            'inf': sum(p['inf'] for p in pieces), 'minimum': low, 'maximum': high,
            'stat': total, 'ic': ic, 'coverage': coverage,
            'dq_pass': bool(int(total[0]) >= 100000 and coverage is not None and coverage >= .10
                            and low is not None and high is not None and high > low
                            and sum(p['inf'] for p in pieces) == 0 and ic is not None)}


def task_key(task):
    return f'{task[0]}_{task[1]}_{task[4]}'


def finalize(root, daily, identity):
    result = root / 'result'
    # A compatible resume may need finalization-only after all date checkpoints
    # were written. Every output below is regenerated from those frozen inputs.
    result.mkdir(exist_ok=True)
    rows = [{'date': d, 'factor_id': 'OC129', 'ic': daily[d]['ic'],
             'n_common': daily[d]['n_common'], 'label_n': daily[d]['label_n']} for d in DATES]
    values = [row['ic'] for row in rows]
    mean = statistics.mean(values) if all(v is not None for v in values) else None
    std = statistics.stdev(values) if mean is not None else None
    summary = {'factor_id': 'OC129', 'mean_ic': mean, 'std_ic': std,
               'icir': mean / std if std and std > 0 else None,
               'positive_days': sum(v is not None and v > 0 for v in values),
               'dq_pass_days': sum(daily[d]['dq_pass'] for d in DATES),
               'min_coverage': min(daily[d]['coverage'] for d in DATES)}
    with (result / 'ic_daily.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=('date', 'factor_id', 'ic', 'n_common', 'label_n'))
        writer.writeheader()
        writer.writerows(rows)
    atomic_json(result / 'ic_summary.json', summary)
    atomic_json(result / 'dq_daily.json', [{'date': d, 'factor_id': 'OC129',
                                            'pass': daily[d]['dq_pass'],
                                            'coverage': daily[d]['coverage'],
                                            'n_common': daily[d]['n_common'],
                                            'finite': daily[d]['finite'],
                                            'minimum': daily[d]['minimum'],
                                            'maximum': daily[d]['maximum'],
                                            'inf': daily[d]['inf']} for d in DATES])
    atomic_json(result / 'manifest.json', {'identity': identity, 'factor_ids': ['OC129'],
                                            'dates': list(DATES), 'rows': len(rows),
                                            'planned_shards': 312, 'completed_shards': 312})
    for path in result.glob('*.json'):
        strict_json(path)
    if len(rows) != 39 or len({r['date'] for r in rows}) != 39:
        raise ValueError('FINAL_ROWS_HOLD')


def run(contract_path, resume=False):
    contract_path = Path(contract_path)
    contract = strict_json(contract_path)
    root = Path(contract['root'])
    cache = Path(contract['cache_root'])
    source = cache.parent
    claim = contract['claim']
    if (root / 'CLAIM').read_text().strip() != claim:
        raise ValueError('CLAIM_HOLD')
    for key, path in (('cache_manifest_sha256', source / 'result/manifest.json'),
                      ('foundation_sha256', Path(contract['foundation_dir']) / 'foundation.py'),
                      ('factor_sha256', Path(contract['factor_dir']) / 'oc129_oc130_39_factors.py')):
        if sha(path) != contract[key]:
            raise ValueError('DEPENDENCY_SHA_HOLD:' + key)
    source_manifest = strict_json(source / 'result/manifest.json')
    if tuple(source_manifest['dates']) != DATES:
        raise ValueError('SOURCE_DATES_HOLD')
    import sys
    sys.path.insert(0, contract['foundation_dir'])
    foundation = importlib.import_module('foundation')
    universe = strict_json(cache / 'universe.json')
    tasks = universe['tasks']
    if universe['identity'] != foundation.identity() or len(tasks) != 312 or sorted({t[0] for t in tasks}) != list(DATES):
        raise ValueError('UNIVERSE_IDENTITY_HOLD')
    expected_tasks = {tuple(t) for t in tasks}
    if len(expected_tasks) != 312:
        raise ValueError('DUPLICATE_SOURCE_TASK_HOLD')
    identity = {'claim': claim, 'contract_sha256': sha(contract_path),
                'runner_sha256': sha(__file__),
                'cache_manifest_sha256': contract['cache_manifest_sha256'],
                'foundation_sha256': contract['foundation_sha256'],
                'factor_sha256': contract['factor_sha256']}
    state_path = root / 'RUN_STATE.json'
    if resume:
        state = strict_json(state_path)
        if state['identity'] != identity or state['status'] not in ('FAILED', 'INTERRUPTED', 'TIMED_OUT'):
            raise ValueError('RESUME_IDENTITY_HOLD')
        daily = {}
        for path in sorted((root / 'daily_stats').glob('*.json')):
            day = strict_json(path)
            if day['identity'] != identity or day['date'] not in DATES or len(day['shards']) != 8:
                raise ValueError('CHECKPOINT_IDENTITY_HOLD')
            daily[day['date']] = day
        if not set(state['completed_dates']).issubset(daily):
            raise ValueError('CHECKPOINT_CLOSURE_HOLD')
        saved = {}
        for path in sorted((root / 'shard_stats').glob('*.json')):
            record = strict_json(path)
            item = record['item']
            key = task_key(item['task'])
            if (record['identity'] != identity or path.stem != key or
                key in saved or tuple(item['task']) not in expected_tasks):
                raise ValueError('SHARD_CHECKPOINT_IDENTITY_HOLD')
            saved[key] = item
        if any(sum(item['task'][0] == date for item in saved.values()) != 8 for date in daily):
            raise ValueError('DAILY_SHARD_CLOSURE_HOLD')
    else:
        if state_path.exists() or (root / 'daily_stats').exists() or (root / 'shard_stats').exists():
            raise ValueError('DUPLICATE_START_HOLD')
        (root / 'daily_stats').mkdir()
        (root / 'shard_stats').mkdir()
        daily = {}
        saved = {}
    state = {'status': 'RUNNING', 'identity': identity, 'planned_shards': 312,
             'completed_shards': len(saved), 'planned_dates': 39,
             'completed_dates': sorted(daily), 'errors': 0, 'started_unix': time.time()}
    atomic_json(state_path, state)
    remaining = [task for task in tasks if task_key(task) not in saved]
    pieces = {d: [item for item in saved.values() if item['task'][0] == d]
              for d in DATES if d not in daily}
    try:
        for date in list(pieces):
            if len(pieces[date]) == 8:
                day = fold(date, pieces[date], identity)
                source_day = strict_json(source / 'daily_stats' / f'{date}.json')
                if not source_day['date_complete'] or day['label_n'] != source_day['label_n'] or day['stocks'] > source_day['stocks']:
                    raise ValueError('SOURCE_DAILY_HOLD:' + date)
                atomic_json(root / 'daily_stats' / f'{date}.json', day)
                daily[date] = day
                state['completed_dates'] = sorted(daily)
                atomic_json(state_path, state)
        with ProcessPoolExecutor(max_workers=contract['workers'], initializer=setup_worker,
                                 initargs=(str(cache), contract['foundation_dir'],
                                           universe['identity'])) as pool:
            futures = {pool.submit(worker, task): task for task in remaining}
            for future in as_completed(futures):
                item = future.result()
                date = item['task'][0]
                key = task_key(item['task'])
                if key in saved or tuple(item['task']) not in expected_tasks:
                    raise ValueError('SHARD_RESULT_IDENTITY_HOLD')
                atomic_json(root / 'shard_stats' / f'{key}.json', {'identity': identity, 'item': item})
                saved[key] = item
                pieces[date].append(item)
                state['completed_shards'] = len(saved)
                if len(pieces[date]) == 8:
                    day = fold(date, pieces[date], identity)
                    source_day = strict_json(source / 'daily_stats' / f'{date}.json')
                    if not source_day['date_complete'] or day['label_n'] != source_day['label_n'] or day['stocks'] > source_day['stocks']:
                        raise ValueError('SOURCE_DAILY_HOLD:' + date)
                    atomic_json(root / 'daily_stats' / f'{date}.json', day)
                    daily[date] = day
                    state['completed_dates'] = sorted(daily)
                    print(json.dumps({'date_complete': date, 'completed_dates': len(daily)}), flush=True)
                atomic_json(state_path, state)
        if set(daily) != set(DATES):
            raise ValueError('DATE_CLOSURE_HOLD')
        finalize(root, daily, identity)
        state.update({'status': 'COMPLETE', 'validation': 'PASS',
                      'completed_shards': 312, 'completed_dates': list(DATES),
                      'finished_unix': time.time()})
        atomic_json(state_path, state)
        (root / 'COMPLETE').write_text('PASS\n', encoding='utf-8')
    except Exception:
        state.update({'status': 'FAILED', 'errors': 1, 'first_error': traceback.format_exc()})
        atomic_json(state_path, state)
        raise


def self_check():
    x = np.array([0., 1., 2., 3.])
    y = np.array([0., 2., 4., 6.])
    if abs(corr(stat(x, y)) - 1) > 1e-12 or corr([0, 0, 0, 0, 0, 0]) is not None:
        raise ValueError('PEARSON_SELF_CHECK_HOLD')
    parts = [{'task': ['20251103', ex, 0, 0, shard], 'stocks': 1, 'label_n': 4,
              'finite': 4, 'inf': 0, 'minimum': 0., 'maximum': 3., 'stat': stat(x, y)}
             for ex in (1, 2) for shard in range(4)]
    day = fold('20251103', parts, {'test': True})
    if day['n_common'] != 32 or abs(day['ic'] - 1) > 1e-12:
        raise ValueError('FINALIZER_SELF_CHECK_HOLD')
    print('SELF_CHECK_PASS')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=('self-check', 'run', 'resume'))
    parser.add_argument('--contract', type=Path)
    args = parser.parse_args()
    if args.mode == 'self-check':
        self_check()
    else:
        if args.contract is None:
            parser.error('run/resume require --contract')
        run(args.contract, resume=args.mode == 'resume')
