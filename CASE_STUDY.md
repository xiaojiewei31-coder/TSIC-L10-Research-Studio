# TSIC-L10 固定案例与远端重跑合同草案

新版课程要求 AI 原生公司原型。客户为研究负责人；产品为可追溯的因子规格、五日筛选与去重、39 日 IC/DQ/覆盖评价及最终因子公式 Markdown 档案。OC190/OC191/C05 是旧工作区已验收的固定案例。旧 39 日证据为 312/312 分片、39/39 日期、零错误和本地独立复算 PASS；它是历史基线，不能冒充本次重跑证据。

## 新流程回放

扫描 Agent 从旧因子、原论文和原始研报整理机制、近邻和成效；候选规格 Agent 将三列的历史立项过程回放为规格卡。由于旧结果已知，案例不宣称盲选或独立样本外。数据时间审计 Agent 核对 Snapshot/Order/Trade/Cancel、事件可见性和固定 s10 序列。实现 Agent 做合成锚点、镜像与固定股日 parity。执行 Agent 按批准 manifest 用新 root/claim 唯一启动五日；独立验证 Agent 复算 IC、DQ、共同样本相关和去重。负责人冻结最终候选并批准 39 日后再运行。最后报告 Agent 仅从冻结规格与已核验结果生成因子公式 Markdown。

## 重跑前门

新 batch/root/claim 不得与旧任务或当前 OC22/54/73/75 五日 v3 冲突。先冻结规格、代码、registry、payload 正式名与 SHA、日期、宇宙、缓存/数据库口径、墙钟及费用预算；完成合成 finalizer smoke、固定股日审计/parity 和资源预检。远端保存 RUN_PID、固定日志、RUN_STATE、REMOTE_EXIT、COMPLETE 与按日身份检查点；断线只附着，不自动重启。新批次批准收据不能借用旧收据。

当前状态：PRELAUNCH-HOLD。新批次身份、预算、payload 和资源预检尚未闭合；没有启动本项目的远端任务。
