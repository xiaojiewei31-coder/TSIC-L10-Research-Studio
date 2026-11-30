"""Independent local recomputation of OC129 39-day replay evidence."""
import argparse
import csv
import hashlib
import json
import math
import statistics
from pathlib import Path

DATES = ('20251103', '20251104', '20251105', '20251106', '20251107',
         '20251110', '20251111', '20251112', '20251113', '20251114',
         '20251117', '20251118', '20251119', '20251120', '20251121',
         '20251124', '20251125', '20251126', '20251127', '20251128',
         '20251201', '20251202', '20251203', '20251204', '20251205',
         '20251208', '20251209', '20251210', '20251211', '20251212',
         '20251215', '20251216', '20251217', '20251218', '20251219',
         '20251222', '20251223', '20251224', '20251225')


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'),
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_close(actual, expected, label, tol=1e-10):
    if actual is None or expected is None or not math.isclose(float(actual), float(expected), rel_tol=0, abs_tol=tol):
        raise ValueError(label)


def independently_recompute(s):
    n, sx, sy, sxy, sx2, sy2 = s
    numerator = n * sxy - sx * sy
    left, right = n * sx2 - sx * sx, n * sy2 - sy * sy
    return numerator / math.sqrt(left * right) if n >= 2 and left > 0 and right > 0 else None


def verify(root, baseline=None):
    root = Path(root)
    contract_path = root / 'payload_manifest.json'
    contract = load(contract_path)
    approval = load(root / 'APPROVAL.json')
    state = load(root / 'RUN_STATE.json')
    result = root / 'result'
    manifest = load(result / 'manifest.json')
    if (root / 'CLAIM').read_text().strip() != contract['claim'] or state['status'] != 'COMPLETE' or state.get('validation') != 'PASS':
        raise ValueError('TERMINAL_IDENTITY_HOLD')
    if (root / 'REMOTE_EXIT').read_text().strip() != '0' or (root / 'COMPLETE').read_text().strip() != 'PASS':
        raise ValueError('TERMINAL_MARKER_HOLD')
    identity = state['identity']
    if identity != manifest['identity'] or identity['contract_sha256'] != digest(contract_path):
        raise ValueError('PAYLOAD_IDENTITY_HOLD')
    if approval.get('kind') != 'human_approval_receipt' or approval.get('manifest_sha256') != digest(contract_path):
        raise ValueError('APPROVAL_IDENTITY_HOLD')
    if approval.get('factor_ids') != ['OC129'] or approval.get('max_wall_minutes', 0) < contract['max_wall_minutes']:
        raise ValueError('APPROVAL_SCOPE_HOLD')
    for key in ('runner_sha256', 'cache_manifest_sha256', 'foundation_sha256', 'factor_sha256'):
        if identity.get(key) != contract[key]:
            raise ValueError('PAYLOAD_COMPONENT_HOLD:' + key)
    if (state['completed_shards'], state['errors'], manifest['completed_shards'], manifest['rows']) != (312, 0, 312, 39):
        raise ValueError('TASK_CLOSURE_HOLD')
    if state['completed_dates'] != list(DATES) or manifest['dates'] != list(DATES) or manifest['factor_ids'] != ['OC129']:
        raise ValueError('DATE_FACTOR_HOLD')
    with (result / 'ic_daily.csv').open(newline='', encoding='utf-8') as stream:
        rows = list(csv.DictReader(stream))
    dq = load(result / 'dq_daily.json')
    summary = load(result / 'ic_summary.json')
    if len(rows) != 39 or len(dq) != 39 or len({r['date'] for r in rows}) != 39:
        raise ValueError('ROW_GRID_HOLD')
    shards = {}
    for path in sorted((root / 'shard_stats').glob('*.json')):
        record = load(path)
        item = record['item']
        task = item['task']
        key = f'{task[0]}_{task[1]}_{task[4]}'
        if record['identity'] != identity or path.stem != key or key in shards:
            raise ValueError('SHARD_IDENTITY_HOLD')
        shards[key] = item
    if len(shards) != 312:
        raise ValueError('SHARD_GRID_HOLD')
    values = []
    baseline_map = None
    if baseline is not None:
        with Path(baseline).open(newline='', encoding='utf-8') as stream:
            old = [r for r in csv.DictReader(stream) if '_oc129_' in r['factor_id']]
        baseline_map = {r['date']: r for r in old}
        if len(old) != 39 or set(baseline_map) != set(DATES):
            raise ValueError('BASELINE_GRID_HOLD')
    for index, date in enumerate(DATES):
        row, d = rows[index], dq[index]
        day = load(root / 'daily_stats' / f'{date}.json')
        if row['date'] != date or row['factor_id'] != 'OC129' or d['date'] != date or day['date'] != date:
            raise ValueError('ROW_IDENTITY_HOLD')
        if day['identity'] != identity or len(day['shards']) != 8 or len(set(day['shards'])) != 8:
            raise ValueError('CHECKPOINT_IDENTITY_HOLD')
        pieces = [shards[key] for key in day['shards']]
        if any(piece['task'][0] != date for piece in pieces):
            raise ValueError('SHARD_DATE_HOLD')
        for column in range(6):
            expected = math.fsum(piece['stat'][column] for piece in pieces)
            if not math.isclose(expected, day['stat'][column], rel_tol=1e-10, abs_tol=1e-6):
                raise ValueError('SHARD_STAT_MERGE_HOLD')
        if sum(piece['label_n'] for piece in pieces) != day['label_n']:
            raise ValueError('SHARD_LABEL_MERGE_HOLD')
        ic = independently_recompute(day['stat'])
        check_close(ic, float(row['ic']), 'DAILY_IC_HOLD')
        check_close(ic, day['ic'], 'CHECKPOINT_IC_HOLD')
        if int(row['n_common']) != int(day['stat'][0]) or int(row['label_n']) != day['label_n']:
            raise ValueError('DAILY_COUNTS_HOLD')
        coverage = int(row['n_common']) / int(row['label_n'])
        expected_dq = bool(int(row['n_common']) >= 100000 and coverage >= .10 and day['inf'] == 0
                           and day['minimum'] is not None and day['maximum'] > day['minimum'] and ic is not None)
        if d['pass'] != expected_dq or day['dq_pass'] != expected_dq:
            raise ValueError('DAILY_DQ_HOLD')
        check_close(coverage, d['coverage'], 'COVERAGE_HOLD')
        if baseline_map is not None:
            old = baseline_map[date]
            check_close(ic, float(old['ic']), 'OLD_ACCEPTED_PARITY_HOLD')
            if int(old['n_common']) != int(row['n_common']) or int(old['label_n']) != int(row['label_n']):
                raise ValueError('OLD_ACCEPTED_COUNTS_HOLD')
        values.append(ic)
    mean, std = statistics.mean(values), statistics.stdev(values)
    for key, expected in (('mean_ic', mean), ('std_ic', std), ('icir', mean / std)):
        check_close(summary[key], expected, 'SUMMARY_' + key.upper() + '_HOLD')
    if summary['positive_days'] != sum(v > 0 for v in values) or summary['dq_pass_days'] != sum(d['pass'] for d in dq):
        raise ValueError('SUMMARY_COUNTS_HOLD')
    minimum_coverage = min(float(d['coverage']) for d in dq)
    check_close(summary['min_coverage'], minimum_coverage, 'MIN_COVERAGE_HOLD')
    return {'status': 'PASS', 'factor_id': 'OC129', 'dates': 39, 'daily_ic_rows': 39,
            'completed_shards': 312, 'mean_ic': mean, 'std_ic': std,
            'icir': mean / std, 'positive_days': summary['positive_days'],
            'dq_pass_days': summary['dq_pass_days'], 'min_coverage': minimum_coverage,
            'technical_dq': 'PASS' if summary['dq_pass_days'] == 39 else 'HOLD',
            'old_accepted_parity': baseline_map is not None}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('root', type=Path)
    p.add_argument('--baseline', type=Path)
    p.add_argument('--output', type=Path)
    a = p.parse_args()
    verdict = verify(a.root, a.baseline)
    if a.output:
        a.output.parent.mkdir(parents=True, exist_ok=True)
        a.output.write_text(json.dumps(verdict, ensure_ascii=False, allow_nan=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(verdict, ensure_ascii=False, allow_nan=False))
