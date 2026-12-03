# 五日研究验收

## 样本与结果

评价样本为 2025-10-09、10、13、14、15，使用客户已有授权缓存。批准清单 SHA 为 `7094f4318183e3f53f60c04bb8af8fcbeff726e10ee785d958d7082e42e5cc4b`。

运行完成 40/40 分片、5/5 日期、0 错误，`REMOTE_EXIT=0`，完成标记存在。独立程序从分片充分统计重算日 IC、均值、样本标准差、ICIR、相关性及质量指标，结论为 PASS。参考单元的日 IC 与样本数一致性检查通过。

| 因子 | 五日 Mean IC | 未年化 ICIR | 用途 |
|---|---:|---:|---|
| OC67 | [aggregate-redacted] | [aggregate-redacted] | 母订单库存利用率参照 |
| OC113 | [aggregate-redacted] | [aggregate-redacted] | 整层库存成交耗竭参照 |
| OC129 | [aggregate-redacted] | [aggregate-redacted] | 补单调整后耗竭代表 |
| OC159 | [aggregate-redacted] | [aggregate-redacted] | 库存成交腿候选 |

## 客户决策

OC159 与 OC129 的共同样本相关性超过事先确定的绝对相关系数 0.90 去重线。负责人选择 OC129 进入 39 日评价，OC159 不作为独立机制进入。计算程序另有 OC160、OC161、OC132 诊断列，其结果不应因弱或负向而省略。

不同因子的独立 IC 掩码可能不同，表中均值不构成统一样本排名。该历史窗口已被接触，验收证明流程与计算一致性，不构成独立样本外发现。

## 证据范围

充分统计和控制文件由客户私有环境保管，公开包只提供脱敏结论、程序和合成输入输出。长窗口验收见 OC129_39D_ACCEPTANCE.md。
