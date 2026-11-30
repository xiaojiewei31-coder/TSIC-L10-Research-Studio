# 课程案例五日缓存回放验收（2026-11-18）

> 本页“39 日未启动”是五日验收当时的阶段状态。后续 OC129 真实 39 日 v1 超时、v2 空事件类型错误，v3 经单独批准后完成并通过独立复算，见 `REAL_39D_STATUS.md`；历史文字保留以呈现真实工作流。

批次：`COURSE_OC67_OC113_OC129_OC159_V1`；新 claim `tsic-course-l10-five-20261118-v1`；批准 manifest SHA `7094f4318183e3f53f60c04bb8af8fcbeff726e10ee785d958d7082e42e5cc4b`。客户已有的历史基础缓存只读使用，未查询四表、未重建缓存。固定五日为 2025-10-09、10、13、14、15；已知旧窗口，仅验证回放与工作流，不称独立样本外。

## 终态与独立复算

唯一 launcher 返回 PID 55268。终态 `RUN_STATE=COMPLETE/PASS`、40/40 分片、5/5 日期、0 错、`REMOTE_EXIT=0`、`COMPLETE` 存在；墙钟 [aggregate-redacted] 秒。按白名单拉回 40 个分片充分统计、5 个日统计及 6 个结果文件。本项目 `src/verify_five.py` 与生产聚合路径分离，从分片重算 35 条日 IC、七列 Mean/样本 Std/ICIR、18 个组内相关与 DQ/方向/去重裁决，20 个旧参照日 IC/n 与历史记录对齐，`local_verification.json` 为 PASS。原始拉回文件保存在本地忽略提交的 `runs/five_day_terminal/`，不纳入课程共享 ZIP。

| 案例列 | 五日 Mean IC | 未年化 ICIR | 解释 |
|---|---:|---:|---|
| OC67 | [aggregate-redacted] | [aggregate-redacted] | 母订单库存利用率；参照列 |
| OC113 | [aggregate-redacted] | [aggregate-redacted] | 整层旧库存成交耗竭；参照列 |
| OC129 | [aggregate-redacted] | [aggregate-redacted] | 补单调整后价位耗竭；同簇代表参照 |
| OC159 | [aggregate-redacted] | [aggregate-redacted] | 旧库存成交腿；本批候选 |

OC159 与 OC129 在原冻结共同样本上的 `rho=[aggregate-redacted]`，与 OC113 为 `[aggregate-redacted]`，按五日前冻结的 `abs(rho)>=0.90` 去重线判为同簇冗余，`enter_39d=false`。生产同时输出 OC160/OC161/OC132 作为原批诊断与参照，不能隐藏其弱或负结果；本报告只列用户指定的四列。此处不同列的独立 IC 掩码可能不同，表中均值不是统一样本横向优胜裁决。

## 下一门

五日技术验收已完成；**39 日未启动**。按新项目业务协议，研究负责人须在本次五日复算后决定是否以 OC129 作为课程回放的 39 日最终候选，或明确批准 OC129/OC159 的同簇技术评价；新 39 日 manifest、缓存身份、payload 和预算须另行冻结。不得因 OC159 的五日数值略高而绕开去重门或自动升入 39 日。
