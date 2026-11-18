"""Local reduction of remote shard statistics; no remote business code imported."""
import csv
import hashlib
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = Path(sys.argv[1]).resolve()
RESULT = ROOT / 'result'
WORK = Path(sys.argv[3]).resolve()
SOURCE_MANIFEST = Path(sys.argv[2]).resolve()
DATES = ('20251009', '20251010', '20251013', '20251014', '20251015')
NAMES = ('OC159', 'OC160', 'OC161', 'OC129', 'OC113', 'OC67', 'OC132')
GROUPS = {'OC159': ('OC159', 'OC129', 'OC113', 'OC67'),
          'OC160': ('OC160', 'OC129', 'OC132', 'OC67'),
          'OC161': ('OC161', 'OC159', 'OC129', 'OC113')}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'), parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))


def pearson(parts):
    n, sx, sy, sxy, sx2, sy2 = [math.fsum(part[i] for part in parts) for i in range(6)]
    dx, dy = n * sx2 - sx * sx, n * sy2 - sy * sy
    assert n >= 2 and dx > 0 and dy > 0
    return (n * sxy - sx * sy) / math.sqrt(dx * dy), int(n)


def eq(a, b, tol=1e-8):
    assert math.isclose(a, b, rel_tol=tol, abs_tol=tol), (a, b)


def csv_rows(path):
    with path.open(newline='', encoding='utf-8') as f:
        return {(r['date'], r['factor_id']): r for r in csv.DictReader(f)}


def main():
    state = read(ROOT / 'RUN_STATE.json')
    assert state['state'] == 'COMPLETE' and state['validation'] == 'PASS'
    assert state['completed_tasks'] == 40 and tuple(state['completed_dates']) == DATES and state['errors'] == 0
    assert (ROOT / 'REMOTE_EXIT').read_text().strip() == '0'
    assert (ROOT / 'COMPLETE').read_text().strip() == 'COMPLETE'
    payload = read(ROOT / 'payload_manifest.json')
    approval = read(ROOT / 'APPROVAL.json')
    assert (ROOT / 'CLAIM').read_text().strip() == payload['claim']
    assert approval['manifest_sha256'] == hashlib.sha256((HERE / 'runs/preflight/five_manifest.json').read_bytes()).hexdigest()
    assert approval['manifest_sha256'] == hashlib.sha256((ROOT / 'payload_manifest.json').read_bytes()).hexdigest()
    manifest = read(RESULT / 'manifest.json')
    assert tuple(manifest['dates']) == DATES and tuple(manifest['factor_ids']) == NAMES
    assert manifest['spec_sha256'] == hashlib.sha256((HERE / 'src/replay5d/REPLAY_SPEC.md').read_bytes()).hexdigest().upper()
    assert manifest['cache_manifest_sha256'] == hashlib.sha256(SOURCE_MANIFEST.read_bytes()).hexdigest().upper()
    for key, file in (('candidate_code_sha256', 'oc159_oc161_factors.py'), ('runner_code_sha256', 'run_cached_decomp.py')):
        assert manifest[key] == hashlib.sha256((HERE / 'src/replay5d' / file).read_bytes()).hexdigest().upper()
    for item in payload['payloads']:
        path = Path(item['path'])
        assert path.name == item['basename'] and path.is_file()
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256']
    shards = sorted((ROOT / 'shards').glob('*.json'))
    assert len(shards) == 40
    daily = defaultdict(list)
    identities = set()
    for path in shards:
        obj = read(path)
        source = obj['source_shard']
        assert source == path.name
        date, ex, part = source.removesuffix('.json').split('_')
        key = (date, ex, part)
        assert key not in identities and date in DATES and ex in ('1', '2')
        identities.add(key)
        daily[date].append(obj['stats'])
    assert all(len(daily[d]) == 8 for d in DATES)
    for date in DATES:
        official = read(ROOT / 'daily_stats' / f'{date}.json')
        assert sum(x['stocks'] for x in daily[date]) == official['stocks']
        assert sum(x['label_n'] for x in daily[date]) == official['label_n']
    rows = csv_rows(RESULT / 'ic_daily.csv')
    assert len(rows) == 35
    summaries = {s['factor_id']: s for s in read(RESULT / 'ic_summary.json')['factors']}
    dq = {d['date']: d for d in read(RESULT / 'dq_daily.json')['days']}
    group_dq = read(RESULT / 'dq_daily.json')['groups']
    pair_rows = {(p['group'], p['left'], p['right']): p for p in read(RESULT / 'pair_corr.json')}
    assert len(pair_rows) == 18
    decisions = read(RESULT / 'screen_decision.json')
    result = {}
    for name in NAMES:
        vals, coverages, nonzero_fracs = [], [], []
        for date in DATES:
            parts = daily[date]
            value, n = pearson([p['factors'][name]['stat'] for p in parts])
            row = rows[date, name]
            label_n = sum(p['label_n'] for p in parts)
            assert n == int(row['n_common']) and label_n == int(row['label_n'])
            eq(value, float(row['ic']))
            entry = dq[date]['factors'][name]
            assert n == entry['n_common'] and entry['inf'] == 0 and entry['ic_defined']
            assert sum(p['factors'][name]['nonzero'] for p in parts) == entry['nonzero']
            assert sum(p['factors'][name]['finite'] for p in parts) == entry['finite']
            if name in ('OC159', 'OC160', 'OC161', 'OC129'):
                assert entry['minimum'] >= -1 - 1e-10 and entry['maximum'] <= 1 + 1e-10
            vals.append(value); coverages.append(n / label_n)
            nonzero_fracs.append(entry['nonzero'] / entry['finite'])
        s = summaries[name]
        eq(statistics.mean(vals), s['mean_ic'])
        eq(statistics.stdev(vals), s['std_ic'])
        eq(s['mean_ic'] / s['std_ic'], s['icir'])
        assert sum(x > 0 for x in vals) == s['positive_days']
        result[name] = {'mean_ic': statistics.mean(vals), 'std_ic': statistics.stdev(vals),
                        'icir': s['icir'], 'positive_days': s['positive_days'],
                        'min_coverage': min(coverages), 'min_nonzero_of_finite': min(nonzero_fracs),
                        'daily_ic': vals}
    for name, members in GROUPS.items():
        for i, left in enumerate(members):
            for right in members[i + 1:]:
                key = f'{left}-{right}'
                value, n = pearson([p['groups'][name]['pairs'][key] for date in DATES for p in daily[date]])
                row = pair_rows[name, left, right]
                assert n == row['n']; eq(value, row['rho'])
        min_cov = min(x['coverage'] for x in group_dq[name])
        assert min_cov >= .05 and all(x['n'] >= 100000 for x in group_dq[name])
        d = decisions[name]
        direction = result[name]['mean_ic'] > 0 and result[name]['positive_days'] >= 4
        redundant = any(abs(pair_rows[name, name, right]['rho']) >= .90 for right in members[1:])
        assert d['direction_pass'] == direction and d['redundant'] == redundant
        assert d['dq_pass'] and d['dedup_group_pass']
        assert d['enter_39d'] == (direction and not redundant)
        result[name]['min_group_coverage'] = min_cov
        result[name]['candidate_ref_rho'] = {right: pair_rows[name, name, right]['rho'] for right in members[1:]}
        result[name]['enter_39d'] = d['enter_39d']
    # Historical reference IC and sample count parity on the fixed same five days.
    prior_sources = [(WORK / '研究笔记/TSIC_L10_冲击补给候选五日证据_20261014/terminal/result/ic_daily.csv', ('OC129', 'OC113', 'OC67')),
                     (WORK / '研究笔记/TSIC_L10_OC131_OC138_缓存五日证据_20261014/terminal/result/ic_daily.csv', ('OC132',))]
    parity = 0
    for path, names in prior_sources:
        old = csv_rows(path)
        for date in DATES:
            for name in names:
                a, b = rows[date, name], old[date, name]
                assert int(a['n_common']) == int(b['n_common']) and int(a['label_n']) == int(b['label_n'])
                eq(float(a['ic']), float(b['ic']))
                parity += 1
    output = {'status': 'PASS', 'shards': 40, 'dates': list(DATES), 'ic_rows': 35,
              'pair_rows': 18, 'historical_reference_parity': parity,
              'wall_seconds': state['wall_seconds'], 'factors': result}
    (ROOT / 'local_verification.json').write_text(json.dumps(output, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps({'status': 'PASS', 'shards': 40, 'ic_rows': 35, 'pair_rows': 18,
                      'historical_reference_parity': parity, 'wall_seconds': state['wall_seconds']}))


if __name__ == '__main__':
    main()
