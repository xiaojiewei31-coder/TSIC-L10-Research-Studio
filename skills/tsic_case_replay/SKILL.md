---
name: tsic-case-replay
description: Replay a frozen TSIC-L10 factor batch from customer-provided cache through preflight, five-day screening, independent verification, human freeze, and optional 39-day evaluation.
---

# TSIC-L10 缓存案例回放

仅用于本课程原型。输入为负责人指定的因子、冻结来源 SHA、客户缓存 manifest、明确审批收据和当前 TASK/STATUS。先读取 `AGENTS.md`、`REPLAY_CONTRACT_DRAFT.md`、`TEAM_WORKFLOW.md`，再读当批规格；旧工作区只读。

1. 扫描 Agent 输出旧因子机制与近邻、原论文/原始研报及已知结果接触清单。结果已知的旧五日/39日不得称盲测或独立样本外。
2. 规格 Agent 用原冻结公式写新回放 manifest 草案。日期、列、方向、掩码、共同样本组、阈值、缓存 schema、预算和 payload SHA 全部列明；负责人签收 manifest 的精确 SHA 后方可启动。
3. 数据时间审计 Agent 核对缓存来源、日期、双交易所宇宙、逐文件 SHA、Snapshot/事件 as-of 和固定 s10 标签身份。缺项 HOLD，不回退到未经授权的四表查询。
4. 实现 Agent 做合成手算、镜像、不变性、生产 finalizer smoke 和固定股日旧版 parity。技术失败只修首错，最多一次最小修复与一次重验。
5. 执行 Agent 只按批准 manifest 唯一启动新 root/claim；记录 RUN_PID、固定日志、RUN_STATE、REMOTE_EXIT、COMPLETE 和按日检查点。断线附着既有 PID，禁止重复启动、覆盖失败 root 或自动重启。
6. 独立验证 Agent 从分片/按日充分统计重算 IC、DQ、覆盖、去重共同样本与汇总，核对 SHA、行数、宇宙、严格 JSON 和终态；生产摘要不等于独立证据。
7. 五日后由负责人冻结 39 日最终候选及预算。39 日只评价自身 IC/DQ/覆盖；报告 Agent 只从已验收规格与结果生成公式 Markdown，保留原始符号与弱/负/失败结论。

控制器只决定下一允许阶段，不替代研究负责人判断。`src/demo.py` 与 `src/product_demo.py` 是离线合成原型；真实五日证据见 `FIVE_DAY_ACCEPTANCE.md`，真实 OC129 39 日 v3 验收见 `OC129_39D_ACCEPTANCE.md`。历史窗口已接触，不称独立样本外。
