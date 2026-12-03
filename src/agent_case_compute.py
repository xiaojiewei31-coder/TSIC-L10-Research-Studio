"""Deterministic producer for the actual Agent collaboration case; no LLM calls."""
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / 'agent_case'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def parse(raw):
    return json.loads(raw, parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def correlation(x, y):
    pairs = [(a, b) for a, b in zip(x, y) if math.isfinite(a) and math.isfinite(b)]
    if len(x) != len(y) or len(pairs) < 3:
        raise ValueError('PAIR_COUNT_HOLD')
    a, b = zip(*pairs)
    n = len(pairs)
    aa = n * sum(v*v for v in a) - sum(a)**2
    bb = n * sum(v*v for v in b) - sum(b)**2
    if aa <= 0 or bb <= 0:
        raise ValueError('ZERO_VARIANCE_HOLD')
    rho = (n * sum(i*j for i, j in pairs) - sum(a)*sum(b)) / math.sqrt(aa*bb)
    return {'pearson': rho, 'n_common': n}


def produce(request_raw, source_raw, plan_raw):
    request, source, plan = map(parse, (request_raw, source_raw, plan_raw))
    if not all(x.get('synthetic_only') is True for x in (request, source, plan)):
        raise ValueError('SYNTHETIC_SCOPE_HOLD')
    if digest(source_raw) != request['source_sha256'] or digest(source_raw) != plan['source']['sha256']:
        raise ValueError('SOURCE_IDENTITY_HOLD')
    if plan['dedup']['threshold'] != 0.90 or request['case_id'] != plan['case_id']:
        raise ValueError('PLAN_HOLD')
    refs = request['reference_rules']
    if refs['SYN_LINEAR_REFERENCE'] != 'factor * 2 + 0.01' or refs['SYN_SYMMETRIC_REFERENCE'] != [1., 0., -2., 0., 1.]:
        raise ValueError('REFERENCE_RULE_HOLD')
    days = source['days']
    if len(days) != 5 or len({d['date'] for d in days}) != 5:
        raise ValueError('DAY_IDENTITY_HOLD')
    pooled = []
    daily = []
    for day in days:
        x, y = day['factor'], day['s10']
        if len(x) != 5 or len(y) != 5:
            raise ValueError('ROW_COUNT_HOLD')
        daily.append({'date': day['date'], **correlation(x, y)})
        pooled.extend(x)
    reference_values = {'SYN_LINEAR_REFERENCE': [2*x + .01 for x in pooled],
                        'SYN_SYMMETRIC_REFERENCE': refs['SYN_SYMMETRIC_REFERENCE'] * len(days)}
    correlations = {name: correlation(pooled, values) for name, values in reference_values.items()}
    duplicate = [name for name, result in correlations.items() if abs(result['pearson']) >= .90]
    return {'case_id': request['case_id'], 'synthetic_only': True,
            'request_sha256': digest(request_raw), 'source_sha256': digest(source_raw),
            'plan_sha256': digest(plan_raw), 'daily_ic': daily,
            'daily_mean_ic': sum(d['pearson'] for d in daily) / len(daily),
            'pooled_reference_correlations': correlations, 'dedup_threshold': .90,
            'duplicate_references': duplicate,
            'decision': 'STOP_AS_INDEPENDENT_CANDIDATE' if duplicate else 'CONTINUE_LIMITED_RESEARCH',
            'owner_acceptance': 'PENDING_OWNER_REVIEW'}


def run():
    result = produce((CASE / 'customer_request.json').read_bytes(),
                     (ROOT / 'examples/synthetic_product_input.json').read_bytes(),
                     (CASE / 'research_plan.json').read_bytes())
    (CASE / 'computed_metrics.json').write_text(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2)+'\n')
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))


if __name__ == '__main__':
    run()
