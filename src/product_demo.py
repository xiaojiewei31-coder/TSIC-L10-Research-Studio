"""Create a shareable synthetic Factor Dossier. No market data or remote access."""
import hashlib
import json
import math
import statistics
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / 'examples' / 'synthetic_product_input.json'
OUTPUT = ROOT / 'examples' / 'SYNTHETIC_FACTOR_DOSSIER.md'


def pearson(x, y):
    n = len(x)
    sx, sy = sum(x), sum(y)
    numerator = n * sum(a * b for a, b in zip(x, y)) - sx * sy
    dx = n * sum(a * a for a in x) - sx * sx
    dy = n * sum(b * b for b in y) - sy * sy
    if n < 2 or dx <= 0 or dy <= 0:
        raise ValueError('UNDEFINED_IC')
    return numerator / math.sqrt(dx * dy)


def run():
    raw = INPUT.read_bytes()
    d = json.loads(raw, parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))
    assert d['synthetic_only'] is True and len(d['days']) == 5
    values = []
    for day in d['days']:
        x, y = day['factor'], day['s10']
        assert len(x) == len(y) and len(x) >= 3
        ic = pearson(x, y)
        # Separate library path checks the producing formula, including its sign.
        if not math.isclose(ic, statistics.correlation(x, y), abs_tol=1e-12):
            raise ValueError('INDEPENDENT_RECOMPUTE_HOLD')
        values.append(ic)
    mean = statistics.mean(values)
    std = statistics.stdev(values)
    sha = hashlib.sha256(raw).hexdigest()
    lines = [
        '# SYNTHETIC Factor Dossier — DEMO_ONLY', '',
        '> 仅用于课程原型；输入由人工构造，不是市场数据、真实 IC 或客户批准。', '',
        f"- 因子 ID：`{d['factor_id']}`", f"- 问题：{d['question']}",
        f"- 冻结演示公式：`{d['formula']}`", f"- 合成输入 SHA256：`{sha}`",
        '- 数据可见性：演示值已事先写入输入；生产需另审 Snapshot/事件 as-of。',
        '- s10：演示列；生产标签必须由固定基础有效快照序列构造。', '',
        '| 合成日 | Pearson IC（原始符号） | 样本数 |', '|---|---:|---:|',
    ]
    for day, ic in zip(d['days'], values):
        lines.append(f"| {day['date']} | {ic:+.6f} | {len(day['s10'])} |")
    lines += ['', f'- Mean IC：{mean:+.6f}', f'- Std IC（ddof=1）：{std:.6f}',
              f'- ICIR（未年化）：{mean / std:+.6f}',
              f'- 正 IC 日：{sum(v > 0 for v in values)}/5',
              '- 独立复算：PASS（逐日与 `statistics.correlation` 比较）。',
              '- 限制：没有真实 DQ、宇宙、共同样本去重、39 日评价或收益。', '']
    OUTPUT.write_text('\n'.join(lines), encoding='utf-8')
    print(json.dumps({'status': 'SYNTHETIC_PASS', 'output': str(OUTPUT),
                      'days': len(values), 'input_sha256': sha}, ensure_ascii=False))


if __name__ == '__main__':
    run()
