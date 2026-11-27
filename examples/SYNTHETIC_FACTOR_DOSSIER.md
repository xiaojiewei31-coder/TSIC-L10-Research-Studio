# SYNTHETIC Factor Dossier — DEMO_ONLY

> 仅用于课程原型；输入由人工构造，不是市场数据、真实 IC 或客户批准。

- 因子 ID：`SYNTHETIC_BOOK_PRESSURE_V1`
- 问题：当前可见买卖压力与后续合成 s10 是否同向？
- 冻结演示公式：`(visible_buy_qty - visible_sell_qty) / (visible_buy_qty + visible_sell_qty)`
- 合成输入 SHA256：`8a7e93b63735d56b1477cd9da24b1514a75f4d013fed38933b74a2ac13f4a407`
- 数据可见性：演示值已事先写入输入；生产需另审 Snapshot/事件 as-of。
- s10：演示列；生产标签必须由固定基础有效快照序列构造。

| 合成日 | Pearson IC（原始符号） | 样本数 |
|---|---:|---:|
| SYN_DAY_01 | +0.997523 | 5 |
| SYN_DAY_02 | +0.989576 | 5 |
| SYN_DAY_03 | +0.980972 | 5 |
| SYN_DAY_04 | +0.984123 | 5 |
| SYN_DAY_05 | +0.987267 | 5 |

- Mean IC：+0.987893
- Std IC（ddof=1）：0.006286
- ICIR（未年化）：+157.147717
- 正 IC 日：5/5
- 独立复算：PASS（逐日与 `statistics.correlation` 比较）。
- 限制：没有真实 DQ、宇宙、共同样本去重、39 日评价或收益。
