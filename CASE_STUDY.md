# TSIC-L10 固定案例：OC67 → OC113 → OC129 → OC159

> 本页保留案例立项与预启动时的原始决策轨迹；末尾的 PRELAUNCH-HOLD 和直读四表方案是历史状态，随后改为客户已有缓存。最新真实验收见 `FIVE_DAY_ACCEPTANCE.md`、`OC129_39D_ACCEPTANCE.md`，两次失败和最终 v3 成功见 `REAL_39D_STATUS.md`。

新版课程要求 AI 原生公司原型。客户为研究负责人；产品为可追溯的因子规格、五日筛选与去重、39 日 IC/DQ/覆盖评价及最终因子公式 Markdown 档案。**案例改为用户指定的 OC67、OC113、OC129、OC159**；旧工作区已验收结果只作历史基线，不能冒充本次重跑证据。

| 因子 | 旧 39 日 Mean IC | 机制与历史裁决 |
|---|---:|---|
| OC67 | [aggregate-redacted] | 跨 mid 成交的母订单剩余库存利用率；39/39 技术验收通过 |
| OC113 | [aggregate-redacted] | 首击价位整层原库存成交耗竭；与 OC67 五日 rho=[aggregate-redacted]，未硬重复；后被 OC129 同簇替代 |
| OC129 | [aggregate-redacted] | 加入存活补单后的价位耗竭；与 OC113 同簇，按事前 Mean IC 与 ICIR 双门成为代表 |
| OC159 | [aggregate-redacted] | 将 OC129 拆出旧库存成交腿；与 OC129 共同样本 rho=[aggregate-redacted]，ICIR 略低，未替代代表 |

四个数字来自各自历史批次，**不是统一样本的横向排名**。OC129/OC159 同簇，不能计作新增独立 alpha；旧 39 日已接触，回放只验证工作流和计算重现性。

## 新流程回放

扫描 Agent 从旧因子、原论文和原始研报整理机制、近邻和成效；候选规格 Agent 将三列的历史立项过程回放为规格卡。由于旧结果已知，案例不宣称盲选或独立样本外。数据时间审计 Agent 核对 Snapshot/Order/Trade/Cancel、事件可见性和固定 s10 序列。实现 Agent 做合成锚点、镜像与固定股日 parity。执行 Agent 按批准 manifest 用新 root/claim 唯一启动五日；独立验证 Agent 复算 IC、DQ、共同样本相关和去重。负责人冻结最终候选并批准 39 日后再运行。最后报告 Agent 仅从冻结规格与已核验结果生成因子公式 Markdown。

## 重跑前门

新 batch/root/claim 不得与旧任务或当前 OC22/54/73/75 五日 v3 冲突。先冻结规格、代码、registry、payload 正式名与 SHA、日期、宇宙、四表直读口径、墙钟及费用预算；完成合成 finalizer smoke、固定股日直读审计/parity 和资源预检。远端保存 RUN_PID、固定日志、RUN_STATE、REMOTE_EXIT、COMPLETE 与按日身份检查点；断线只附着，不自动重启。新批次批准收据不能借用旧收据。

当前状态：PRELAUNCH-HOLD。新批次身份、预算、payload 和资源预检尚未闭合；没有启动本项目的远端任务。下一步审计四列是否能在同一接受版**远端直读四表** adapter/registry 下计算；不能将不同旧批次规格与门槛拼成一个未经批准的新历史裁决。

**最新执行口径**：客户提供已有基础缓存；只读缓存并核对 manifest/SHA、日期、宇宙和 schema。上段直读四表计划被替代。本次不查询四表、不构建持久缓存；39 日只运行五日后冻结且缓存字段齐备的最终候选。
