# 客户任务与团队交付记录

## 服务任务

客户希望判断给定盘口压力候选是否与参照重复，并收到资源投入建议。输入全部为公开合成情景；两个参照分别用于检查重复识别和非线性形态比较，不代表真实已有策略。

## 执行方式

三个独立 Agent 在 Codex 协作运行环境中承担研究分析、独立复核和报告交付，由主协调 Agent 顺序交接。每个岗位实际读取前序交付物并生成自己的产物。计算由 Python 执行，Agent 根据方案和结果作解释与判断。

这是实际执行的团队任务记录。本地复算脚本只检查文件与统计，不会重新调用模型，也不把存档响应伪装成新 Agent 运行。再次执行团队任务需要在支持子 Agent 的环境中按岗位指令重新调度；当前课程包不提供无人值守模型服务。

## 文件与责任

- customer_request.json：客户请求、输入身份和授权范围。
- research_plan.md / research_plan.json：研究方案与事先确定的检查规则。
- research_activity.json：研究岗位的实际动作与交接。
- team_execution.json：真实岗位调度和阶段状态。
- delivery_manifest.json：交接文件及对应代码的 SHA 清单。
- client_report.md / report_delivery.json：客户报告和引用来源。

质量复核结果见 quality_verification.json 与 quality_review.md；客户交付报告见 client_report.md；各岗位活动和交接身份分别落盘。运行时间及 SHA 用于核对证据身份。

用户授权的是合成协作演示。报告中的继续或停止建议不代表负责人已经验收；最终客户验收状态为待本人审阅。原始盘口公式、事件时间可见性及真实市场预测能力不在本合成任务的证明范围内。


## 本地复算

运行 `python3 src/agent_case_compute.py` 生成指标，再运行 `python3 src/verify_agent_case.py` 独立复核。总验收入口 `python3 src/course_acceptance.py` 同时覆盖这两个步骤及回归测试。quality_activity.json 保存质量岗位实际执行记录，examples/course_acceptance.json 保存统一验收记录。

`python3 src/verify_agent_delivery.py` 核对存档交接文件、来源摘要和记录的完成状态。该检查验证文件完整性，不作为模型调用真实性的独立认证，也不代替客户验收。
