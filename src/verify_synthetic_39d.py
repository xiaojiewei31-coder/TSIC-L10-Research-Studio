"""Independent checker for the offline 5+39-day teaching scenario."""
import math
import statistics


def verify(five_days, evaluation_days, produced):
    if len(five_days) != 5 or len(evaluation_days) != 39:
        return {'status': 'HOLD', 'reason': 'DAY_COUNT'}
    if len(produced.get('five_day_ic', [])) != 5 or len(produced.get('evaluation_ic', [])) != 39:
        return {'status': 'HOLD', 'reason': 'RESULT_COUNT'}
    for group, reported in ((five_days, produced['five_day_ic']),
                            (evaluation_days, produced['evaluation_ic'])):
        for day, item in zip(group, reported):
            if day['date'] != item['date'] or len(day['factor']) != len(day['s10']) or len(day['factor']) < 3:
                return {'status': 'HOLD', 'reason': 'IDENTITY_OR_ROWS'}
            expected = statistics.correlation(day['factor'], day['s10'])
            if not math.isclose(expected, item['ic'], rel_tol=0, abs_tol=1e-12):
                return {'status': 'HOLD', 'reason': 'IC_MISMATCH'}
    evaluation = [statistics.correlation(d['factor'], d['s10']) for d in evaluation_days]
    if not math.isclose(statistics.mean(evaluation), produced.get('evaluation_mean_ic', float('nan')),
                        rel_tol=0, abs_tol=1e-12):
        return {'status': 'HOLD', 'reason': 'MEAN_MISMATCH'}
    return {'status': 'PASS', 'five_days': 5, 'evaluation_days': 39,
            'method': 'statistics.correlation independent of production Pearson formula'}
