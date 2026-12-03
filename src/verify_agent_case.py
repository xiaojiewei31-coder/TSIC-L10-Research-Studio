"""Independent frozen-case verifier; no producer imports."""
import hashlib
import json
import math
from pathlib import Path
import statistics

ROOT = Path(__file__).resolve().parents[1]
PLAN_SHA = 'b9dafbbd92fd9d5ddae2d4cbf2c08118e773fab6ddca202911a417ba85d02557'
SOURCE_SHA = '2be830e4444016cfee762bdc37da37d406af9f6c33ae750a68c1ca7c1915c0af'
REQUEST_SHA = 'd7b1ed1f760e18bdfc517a5719cbd35436a99b0040d3385b1c1933b693112973'
CASE = 'SYNTHETIC_CLIENT_REVIEW'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def verify(request_raw, source_raw, plan_raw, metrics):
    checks = []
    recomputed = {}

    def check(name, passed):
        checks.append({'check': name, 'passed': bool(passed)})

    def near(a, b):
        return isinstance(a, (int, float)) and not isinstance(a, bool) and math.isfinite(a) and math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-12)

    try:
        request, source, plan = map(json.loads, (request_raw, source_raw, plan_raw))
        hashes = {'request_sha256': sha(request_raw), 'source_sha256': sha(source_raw), 'plan_sha256': sha(plan_raw)}
        check('frozen identities', hashes == {'request_sha256': REQUEST_SHA, 'source_sha256': SOURCE_SHA, 'plan_sha256': PLAN_SHA})
        check('metrics identities', all(metrics.get(k) == v for k, v in hashes.items()))
        check('source identity in request and plan', request['source_sha256'] == SOURCE_SHA and plan['source']['sha256'] == SOURCE_SHA and request['source_file'] == plan['source']['path'] == 'examples/synthetic_product_input.json')
        check('case', request['case_id'] == plan['case_id'] == metrics['case_id'] == CASE)
        check('synthetic scope', all(x.get('synthetic_only') is True for x in (request, source, plan, metrics)))
        check('owner pending', request['owner_acceptance'] == metrics['owner_acceptance'] == 'PENDING_OWNER_REVIEW')
        check('fixed threshold', plan['dedup']['threshold'] == metrics['dedup_threshold'] == 0.90)
        check('reference rules', request['reference_rules'] == {'SYN_LINEAR_REFERENCE': 'factor * 2 + 0.01', 'SYN_SYMMETRIC_REFERENCE': [1.0, 0.0, -2.0, 0.0, 1.0]})
        days = source['days']
        check('five ordered day identities', [d['date'] for d in days] == [f'SYN_DAY_{i:02}' for i in range(1, 6)])
        check('five aligned observations per group', len(days) == 5 and all(len(d['factor']) == len(d['s10']) == 5 for d in days))
        daily = []
        pooled_x, linear, symmetric = [], [], []
        for d in days:
            pairs = [(x, y) for x, y in zip(d['factor'], d['s10']) if math.isfinite(x) and math.isfinite(y)]
            x, y = zip(*pairs)
            ic = statistics.correlation(x, y)
            daily.append({'date': d['date'], 'pearson': ic, 'n_common': len(pairs)})
            check('daily finite count ' + d['date'], len(pairs) == 5)
            for x, z in zip(d['factor'], [1., 0., -2., 0., 1.]):
                if math.isfinite(x):
                    pooled_x.append(x)
                    linear.append(2 * x + .01)
                    symmetric.append(z)
        refs = {name: {'pearson': statistics.correlation(pooled_x, values), 'n_common': len(values)} for name, values in [('SYN_LINEAR_REFERENCE', linear), ('SYN_SYMMETRIC_REFERENCE', symmetric)]}
        check('pooled finite count', all(r['n_common'] == 25 for r in refs.values()))
        actual_daily = metrics['daily_ic']
        check('daily IC and counts', len(actual_daily) == 5 and all(a['date'] == b['date'] and a['n_common'] == b['n_common'] and near(a['pearson'], b['pearson']) for a, b in zip(actual_daily, daily)))
        mean = statistics.mean(d['pearson'] for d in daily)
        check('mean daily IC', near(metrics['daily_mean_ic'], mean))
        actual_refs = metrics['pooled_reference_correlations']
        check('pooled correlations and counts', set(actual_refs) == set(refs) and all(actual_refs[k]['n_common'] == v['n_common'] and near(actual_refs[k]['pearson'], v['pearson']) for k, v in refs.items()))
        duplicates = [k for k, v in refs.items() if abs(v['pearson']) >= .90]
        decision = 'STOP_AS_INDEPENDENT_CANDIDATE' if duplicates else 'CONTINUE_LIMITED_RESEARCH'
        check('duplicate list', metrics['duplicate_references'] == duplicates)
        check('final decision', metrics['decision'] == decision)
        recomputed = {'daily_ic': daily, 'daily_mean_ic': mean, 'pooled_reference_correlations': refs, 'dedup_threshold': .90, 'comparison': 'abs(pearson) >= 0.90', 'duplicate_references': duplicates, 'decision': decision}
    except (KeyError, ValueError, TypeError, statistics.StatisticsError) as exc:
        checks.append({'check': 'valid computable structure', 'passed': False, 'error': str(exc)})
    return {'status': 'PASS' if checks and all(c['passed'] for c in checks) else 'HOLD', 'method': 'stdlib statistics.correlation; independent of producer', 'tolerance': {'relative': 1e-12, 'absolute': 1e-12}, 'request_sha256': sha(request_raw), 'source_sha256': sha(source_raw), 'plan_sha256': sha(plan_raw), 'checks': checks, 'recomputed': recomputed, 'owner_acceptance': 'PENDING_OWNER_REVIEW'}


def main():
    folder = ROOT / 'agent_case'
    raw_metrics = (folder / 'computed_metrics.json').read_bytes()
    result = verify((folder / 'customer_request.json').read_bytes(), (ROOT / 'examples/synthetic_product_input.json').read_bytes(), (folder / 'research_plan.json').read_bytes(), json.loads(raw_metrics))
    result['metrics_sha256'] = sha(raw_metrics)
    (folder / 'quality_verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
