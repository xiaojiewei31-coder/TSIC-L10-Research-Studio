"""Offline teaching loop: five-day screen, simulated approval, 39-day evaluation, report."""
import hashlib
import json
import statistics
from pathlib import Path

from product_demo import pearson
from verify_synthetic_39d import verify


ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / 'examples' / 'synthetic_product_input.json'
EVIDENCE = ROOT / 'examples' / 'synthetic_39d_evidence.json'
REPORT = ROOT / 'examples' / 'SYNTHETIC_39D_FACTOR_REPORT.md'


def evaluation_days(spec):
    cfg = spec['evaluation_generator']
    if cfg != {'synthetic_only': True, 'day_count': 39,
               'rule': 'fixed-five-point-deterministic-v1'}:
        raise ValueError('GENERATOR_IDENTITY_HOLD')
    factor = [-1.0, -0.5, 0.0, 0.5, 1.0]
    days = []
    for index in range(1, 40):
        slope = -0.004 if index % 7 == 0 else 0.006
        noise = [0.001 * ((index + j * 3) % 5 - 2) for j in range(5)]
        days.append({'date': f'SYN_EVAL_{index:02d}', 'factor': factor,
                     's10': [slope * x + e for x, e in zip(factor, noise)]})
    return days


def build(spec, raw):
    if spec.get('synthetic_only') is not True or len(spec.get('days', [])) != 5:
        raise ValueError('FIVE_DAY_IDENTITY_HOLD')
    five = spec['days']
    five_ic = [{'date': d['date'], 'ic': pearson(d['factor'], d['s10'])} for d in five]
    # A fixed synthetic reference on the same five rows makes the common-sample
    # dedup step visible without suggesting a real OC factor comparison.
    reference = [1.0, 0.0, -2.0, 0.0, 1.0]
    correlations = [pearson(d['factor'], reference) for d in five]
    dedup_rho = statistics.mean(correlations)
    if abs(dedup_rho) >= 0.90:
        raise ValueError('FIVE_DAY_DEDUP_HOLD')
    approval = spec.get('demo_approval_39d', {})
    if approval != {'synthetic_only': True, 'approved_factor_id': spec['factor_id'],
                    'scope': 'offline-39-day-demonstration'}:
        raise ValueError('SYNTHETIC_APPROVAL_HOLD')
    days39 = evaluation_days(spec)
    evaluation_ic = [{'date': d['date'], 'ic': pearson(d['factor'], d['s10'])} for d in days39]
    result = {'kind': 'SYNTHETIC_ONLY', 'spec_sha256': hashlib.sha256(raw).hexdigest(),
              'factor_id': spec['factor_id'], 'five_day_ic': five_ic,
              'five_day_mean_ic': statistics.mean(x['ic'] for x in five_ic),
              'five_day_reference_rho': dedup_rho, 'dedup_decision': 'PASS',
              'approval_39d': 'SIMULATED_ONLY', 'evaluation_ic': evaluation_ic,
              'evaluation_mean_ic': statistics.mean(x['ic'] for x in evaluation_ic)}
    verdict = verify(five, days39, result)
    if verdict['status'] != 'PASS':
        raise ValueError('INDEPENDENT_VERIFY_HOLD:' + verdict['reason'])
    result['independent_verification'] = verdict
    result['events'] = ['freeze_spec', 'five_day_compute', 'five_day_dedup',
                        'simulated_owner_approval', '39_day_compute',
                        'independent_verification', 'report_registration']
    return result


def run():
    raw = SPEC.read_bytes()
    spec = json.loads(raw, parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))
    result = build(spec, raw)
    mean39 = result['evaluation_mean_ic']
    lines = [
        '# SYNTHETIC 39-day Factor Dossier — DEMO_ONLY', '',
        '> 全部输入与批准收据均为合成课堂情景；不是实际 39 日市场研究、客户批准或投资结论。', '',
        f"- 因子：`{result['factor_id']}`",
        f"- 冻结输入 SHA256：`{result['spec_sha256']}`",
        f"- 演示公式：`{spec['formula']}`",
        '- 五日筛选：5/5 合成日，Pearson IC 保留原始符号。',
        f"- 五日 Mean IC：{result['five_day_mean_ic']:+.6f}",
        f"- 固定参照共同样本相关：{result['five_day_reference_rho']:+.6f}；合成去重 PASS。",
        '- 39 日准入：仅使用输入文件中的 SIMULATED_ONLY 批准情景。',
        f'- 39 日评价：39/39 合成日；Mean IC：{mean39:+.6f}。',
        f"- 正 IC 日：{sum(x['ic'] > 0 for x in result['evaluation_ic'])}/39。",
        '- 独立复算：PASS；逐日 IC 和 39 日均值由另一模块重算。',
        '- 产品状态：合成档案已登记；真实 OC129 39 日 v3 验收另见脱敏报告。', '',
        '## 39 日逐日合成结果', '', '| 合成日 | 原始符号 IC | 样本数 |', '|---|---:|---:|'
    ]
    for item in result['evaluation_ic']:
        lines.append(f"| {item['date']} | {item['ic']:+.6f} | 5 |")
    lines += ['', '## 限制', '',
              '合成值不代表市场数据；没有真实 DQ、全市场宇宙、交易成本、收益或新样本外验证。', '']
    REPORT.write_text('\n'.join(lines), encoding='utf-8')
    EVIDENCE.write_text(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2) + '\n',
                        encoding='utf-8')
    print(json.dumps({'status': 'SYNTHETIC_CLOSED_LOOP_PASS', 'days': 39,
                      'verification': 'PASS', 'report': str(REPORT)}, ensure_ascii=False))


if __name__ == '__main__':
    run()
