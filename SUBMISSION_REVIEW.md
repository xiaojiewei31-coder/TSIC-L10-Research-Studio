# 新版课程提交复核（2026-12-03）

## 选题与客户价值

权威要求的本机副本是 `docs/COURSE_REQUIREMENTS.pdf`（原文件 FinalProject (1).pdf），题目 Build Your Own AI-Native Company。量化研究是明确允许的产品类别；本公司提供研究档案服务。交付范围是从客户问题到可追溯档案的公司原型，不声称完整交易策略或生产系统。

客户请求示例：“在已有授权盘口缓存上，核验旧库存耗竭机制的候选是否与已有因子重复，给出是否值得进入下一研究阶段的证据。”客户提供问题、授权范围和缓存身份；负责人冻结规格。产品输出包含公式、数据口径、五日筛选、共同样本去重、经批准的长窗口评价、独立复算、失败记录与限制。客户验收后决定继续研究、退回修改或停止。弱或负 IC 可以作为诚实的研究交付，不以改到正 IC 作为产品合格条件。

## 新版逐项对应

| 要求 | 可审查证据 | 实现边界 |
|---|---|---|
| 公司、客户、问题、产品用途和质量 | README、PRODUCT_BRIEF | 演示公司，无虚构付费客户 |
| 有雄心的范围、长期反复运行和改进 | TEAM_WORKFLOW、REPLAY_CONTRACT_DRAFT | 设计覆盖研究请求到产品验收；未实现常驻自主公司 |
| 带注释团队与工作流图 | TEAM_WORKFLOW 中 Mermaid 图及角色表 | 用支持 Mermaid 的 Markdown 查看器阅读 |
| 各角色输入、输出、工具、skills、来源和权限 | TEAM_WORKFLOW、prompts/roles.md、skills/tsic_case_replay/SKILL.md | 角色设计及 Agent 辅助开发；离线脚本不调用模型或真实多 Agent 服务 |
| Agent 判断与控制器规则分开 | src/core.py、src/replay_preflight.py | 合成批准不是真人认证 |
| 确定性计算与独立验证 | src/product_demo.py、src/closed_loop_demo.py、src/verify_synthetic_39d.py | 独立计算路径，不声称独立组织或独立数据源 |
| 本人保留的金融判断与审批 | TEAM_WORKFLOW、README 本人贡献 | 公式、窗口、候选、资源、产品验收由负责人决定 |
| 可运行原型、代码、配置、输入和产品输出 | src、config、examples、requirements.txt | 标准库演示可离线；完整测试需 NumPy |
| 验证、更新和恢复证据 | examples/course_acceptance.json、tests、历史 Git | 本机新证据及历史脱敏记录分开理解 |
| README 身份、依赖、运行、导航及 URL（如有） | README | 无 GitHub URL 如实说明 |
| 完整 Git 历史与 ZIP | .git、src/build_submission_zip.py | 保留原提交包脱敏历史，再追加本次真实修改 |

## 本机已完成的实际复现

`python3 src/course_acceptance.py` 一次完成以下动作，输出记录为 `examples/course_acceptance.json`：

1. 运行全部 unittest：当前 12 项通过，包括空事件回归、独立复算差异拒绝、身份篡改和伪造收据拒绝。
2. 实际运行三个离线入口：控制器演示、五日产品档案、五日→模拟批准→39 日合成评价与最终档案。
3. 启动独立子进程，在写入 spec 阶段 running 状态后退出（退出码 23）；第二个进程读取落盘状态，拒绝重复 start，仅完成原阶段。事件记录只有一次 start:spec。这验证跨进程接续，不代表远端进程被杀后的自动恢复。
4. 固定同一个合成输入 SHA，先运行基线；故意将报告的 Mean IC 增加 0.1，独立验证返回 MEAN_MISMATCH；恢复基线后 PASS。这是有界的产物错误注入与恢复，不冒充生产代码回滚。

所有合成数值和批准都有明确标识，不代表真实市场效果。日志中项目路径以 `<PROJECT>` 替代。证据文件记录运行时间和 Python 版本；每次重跑会更新该证据。

## 还需要本人实际做什么

不需要为了本次课程补充重跑真实五日或 39 日行情。原包已经保留这些运行的脱敏验收说明；本次没有访问私有证据，不能重新认证其中的市场统计。

建议提交前在自己课堂要用的环境做一次 5 分钟演练：

```sh
python3 -m pip install -r requirements.txt
python3 src/course_acceptance.py
```

Windows 若使用 `python`，替换命令名即可。已有依赖时不必重复安装。查看 `examples/SYNTHETIC_39D_FACTOR_REPORT.md` 和 `examples/course_acceptance.json`，自己讲清楚客户是谁、交付什么、哪些是合成、哪些是历史真实回放、哪些审批由本人保留。准备展示 TEAM_WORKFLOW 的图；确认自己的姓名、学号及贡献描述准确。

只有你想新增“未接触样本上的研究发现”或“可交易策略”的主张时，才需要另立真实评价或收益回测；新版课程并没有要求这样做。若选择新增，须另行冻结数据、公式、预算与授权，不能用这次打包任务直接启动。

## 剩余边界

私有历史结果只含摘要，阅卷者无法从 ZIP 独立重算真实市场 IC；可完整复现的是公开合成原型和本地回归测试。没有常驻模型团队、关聊主动通知、生产级身份签名或真实交易执行。金融质量采用固定机制与时间口径、覆盖/DQ、去重、独立复算和完整披露衡量，不把研究档案包装成净收益证明。


## 本机 Python 版本提醒

ds 默认 Anaconda 环境可能调用 Python 3.9，不满足此原型的 Python 3.10+ 要求。可先用 `python3 --version` 确认。此机器已安装 Python 3.12，并成功使用以下命令运行全部验收：

```sh
/Library/Frameworks/Python.framework/Versions/3.12/bin/python3 src/course_acceptance.py
```

上述绝对路径仅用于本机。换电脑时选择 Python 3.10+ 环境，并在同一环境安装 requirements.txt；Windows 可使用 `py -3.12`（已安装该版本时）。
