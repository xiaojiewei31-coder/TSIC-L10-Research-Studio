# 跨日高频时序因子：长期多 Agent 工作流

> **课程方向修订（2026-11-18）**：新版 FinalProject.pdf 要求 AI 原生公司原型。本仓库将改为 TSIC-L10 因子研究服务，以旧 OC67→OC113→OC129→OC159 机制演进作为固定流程回放案例，并尝试用新 root/claim 真实重跑。当前跨日合成原型仅为早期开发历史；最新案例合同见 `CASE_STUDY.md`。新版 ZIP 名为 `studentID-aic.zip`；旧 `待填写学号-final-project.zip` 已过时。

作者姓名/学号：**待研究负责人填写**。仓库 URL：**尚未创建或提供**。本人贡献：本仓库的来源盘点、跨日研究 SOP、工作流设计、本地控制器和合成演示；真实市场结果均不属于本项目新证据。

任务是让研究负责人分批提出跨交易日高频因子，事前冻结可见性和日期，通过确定性计算、独立复算与人工门长期管理研究。当前仅提供离线可复现课程演示；真实研究在数据日期与预算批准门 HOLD。

文件导航：`DESIGN.md` 为带注释图与角色/恢复设计；`SOP.md` 为新研究规则；`SOURCE_PROVENANCE.md` 为旧源码清单；`AGENTS.md`、`TASK.md`、`STATUS.md`、`HANDOFF.md` 为协作状态；`src/` 为本地控制器、计算、验证；`prompts/` 为角色指令；`examples/` 为合成输入输出及演示证据；`tests/` 为离线测试。

依赖 Python 3.10+ 标准库。Windows PowerShell 演示：

```powershell
python -m unittest discover -s tests -v
python src/demo.py
```

演示会在临时目录建立新状态，不接入市场数据或远端。模拟批准收据标记 `synthetic_only=true`，真实控制器不得接受。Git 历史随提交保留；课程 ZIP 应包含本项目完整 `.git/`。旧窗口已接触，不能称独立样本外。
