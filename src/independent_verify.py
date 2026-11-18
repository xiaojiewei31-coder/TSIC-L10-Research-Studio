"""Separate direct recomputation from frozen synthetic input."""
import math
from core import read


def verify(rows, output):
    expected = []
    for day in sorted({r['day'] for r in rows}):
        prior = [r['mid'] for r in rows if r['day'] < day]
        if not prior:
            continue
        today = sorted([r for r in rows if r['day'] == day], key=lambda r: r['time'])
        for index, row in enumerate(today):
            future = today[index + 10]['mid'] if index + 10 < len(today) else None
            expected.append((day, row['time'], row['mid'] * len(prior) / sum(prior) - 1,
                             None if future is None else future / row['mid'] - 1))
    if len(expected) != len(output):
        return {'status': 'HOLD', 'reason': 'ROW_COUNT'}
    for (day, time, factor, label), actual in zip(expected, output):
        if (day, time) != (actual['day'], actual['time']):
            return {'status': 'HOLD', 'reason': 'KEY'}
        if not math.isclose(factor, actual['factor'], abs_tol=1e-12):
            return {'status': 'HOLD', 'reason': 'FACTOR'}
        if label is None and actual['s10'] is not None or label is not None and (actual['s10'] is None or not math.isclose(label, actual['s10'], abs_tol=1e-12)):
            return {'status': 'HOLD', 'reason': 'LABEL'}
    return {'status': 'PASS', 'rows': len(output), 'label_rows': sum(x['s10'] is not None for x in output)}
