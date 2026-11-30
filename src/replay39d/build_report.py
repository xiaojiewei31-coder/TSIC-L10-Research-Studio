"""Render the local OC129 formula dossier only from independently verified evidence."""
import argparse
import json
from pathlib import Path


def strict(path):
    return json.loads(Path(path).read_text(encoding='utf-8'),
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))


def render(verification, manifest):
    v, m = strict(verification), strict(manifest)
    if v.get('status') != 'PASS' or v.get('old_accepted_parity') is not True or v.get('dates') != 39:
        raise ValueError('INDEPENDENT_VERIFICATION_HOLD')
    if m.get('factor_ids') != ['OC129'] or m.get('rows') != 39:
        raise ValueError('RESULT_MANIFEST_HOLD')
    technical = v['technical_dq']
    return '\n'.join([
        '# OC129 39 日缓存回放因子档案', '',
        '> 已接触历史窗口的课程工作流回放；不称独立样本外、独立 alpha、收益或生产准入。', '',
        '## 机制与冻结公式', '',
        '- 经济问题：仅一侧受击时，按存活补单折减后的原库存耗竭是否仍有预测信息？',
        '- 每个 episode 的原库存耗竭 `D=min(X+C,Q)`，补单调整值 `D/(Q+R)`；按冻结权重 `g` 在主动方向 `a` 上取加权均值 `u_a=sum(g·D/(Q+R))/sum(g)`。',
        '- 因子 `OC129=u_买-u_卖`；缺侧取结构性零，双侧无事件或盘口无效为 NaN。原始正方向保留。',
        '- 事件只用快照严格之前已可见的信息；同价用整数价格匹配；s10 固定基础有效快照序列构造。',
        '- 旧五日公式来源：`TSIC_L10_冲击补给五日诊断与候选冻结_20261014.md`；新批评估口径见 `OC129_39D_REPLAY_SPEC.md`。', '',
        '## 工作流记录', '',
        '- 五日后 OC159 与 OC129 达到冻结相关去重线；本轮仅选择 OC129。',
        '- 固定评价窗口：2025-11-03 至 2025-12-25，39 个交易日，双交易所；只读既有共享基础缓存。',
        f"- 终态：{v['completed_shards']}/312 分片、{v['dates']}/39 日期；本地独立复算 PASS，旧接受版 OC129 每日 IC/n/label_n parity PASS。",
        f"- 技术 DQ：{v['dq_pass_days']}/39 日，`{technical}`；最低标签覆盖 {v['min_coverage']:.4%}。", '',
        '| 指标 | 原始值 |', '|---|---:|',
        f"| Mean IC | {v['mean_ic']:+.9f} |",
        f"| 样本 Std (ddof=1) | {v['std_ic']:.9f} |",
        f"| 未年化 ICIR | {v['icir']:+.6f} |",
        f"| 正 IC 日 | {v['positive_days']}/39 |", '',
        '## 结论与限制', '',
        ('技术 DQ 与独立复算均通过；本轮作为同簇代表的历史窗口回放完成。'
         if technical == 'PASS' else '独立复算通过，但技术 DQ 未满 39/39；研究准入保持 HOLD。'),
        '已知旧 39 日结果只用于本批完成后的同式 parity，没有用于选择公式或改门槛。IC 不说明交易成本后收益、因果机制或未接触样本上的稳定性。', '',
    ])


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--verification', type=Path, required=True)
    p.add_argument('--manifest', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    content = render(a.verification, a.manifest)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(content, encoding='utf-8')
    print(json.dumps({'status': 'REPORT_WRITTEN', 'output': str(a.output)}, ensure_ascii=False))
