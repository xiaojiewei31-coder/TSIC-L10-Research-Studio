# 最新 Final Project 要求与本项目对应说明

来源：本机 `FinalProject (1).pdf`，标题 **Build Your Own AI-Native Company**，一页，AI Coding in Finance Fall 2026；2026-12-03 逐条核对。新版明确允许 quantitative research 产品，要求可工作的公司原型，不要求完整生产系统。因子档案服务的选题成立，但必须展示客户需求到产品验收的工作闭环；IC 不是交易收益。ZIP 名称为 `studentID-aic.zip`。

| 新版原文要求的意思 | 本项目如何实现 | 证据与边界 |
|---|---|---|
| 定义公司、客户与有用的金融产品 | TSIC-L10 Research Studio 为研究负责人生产因子档案和阶段证据 | `PRODUCT_BRIEF.md`、README；客户是研究负责人，不虚构外部付费客户 |
| 说明客户收到什么、怎么用、质量如何判 | 规格、五日去重、39日评价、公式 MD；负责人据此决定下一门 | `PRODUCT_BRIEF.md`、`FIVE_DAY_ACCEPTANCE.md`、`OC129_39D_ACCEPTANCE.md`、脱敏公式报告 |
| Agent 团队、带注释图、角色输入输出/工具/权限/交接 | 扫描、规格、时间审计、实现、执行、独立验证、报告、控制器与负责人分工 | `TEAM_WORKFLOW.md`、`prompts/roles.md`；角色是工作流设计，实际多 Agent 审计记录见 `STATUS.md` |
| 区分 Agent 判断、控制器规则与确定性计算 | Agent 提议机制；控制器锁阶段/SHA/单次启动；Python 算标签、IC/DQ/相关并独立复算 | `src/replay_preflight.py`、`src/replay5d/`、`src/verify_five.py`；JSON 自称 human 不能认证 |
| 长期可重复并改进 | 每批冻结 manifest、唯一 root/claim、持久状态、按日统计、中断附着与版本回滚 | `REPLAY_CONTRACT_DRAFT.md`、`TASK.md`/`STATUS.md`；后台关聊主动通知尚缺 |
| 提交原型代码、skills/prompts、配置、输入输出与验证/更新/恢复证据 | 本地合成五日→模拟批准→39 日→报告闭环与实际五日缓存回放分开；测试覆盖身份错、越级、重复启动及独立复算不符 | `src/`、`tests/`、`prompts/`、`config/`、`examples/`、`FIVE_DAY_ACCEPTANCE.md` |
| 根 README 身份、贡献、仓库 URL（如有）、安装运行与导航 | 已写本人提供的学号与姓名、无 GitHub URL 的真实状态、命令和文件表 | 不编造远端仓库 |
| 有意义的真实提交与完整 `.git/` | 从跨日原型到 TSIC 改题、代码加固、五日启动/验收均有真实提交 | `git log`；不补造旧项目历史 |
| 单个 `studentID-aic.zip`，含全部隐藏 Git 历史，无秘密/私有数据 | `23300660020-aic.zip`，从现有文件夹压缩；扫描后 CRC 验证 | 不使用 Download ZIP 或 `git archive`；`runs/` 私有充分统计排除 |

## 阅读顺序与课程演示

先读 README、`PRODUCT_BRIEF.md` 和 `TEAM_WORKFLOW.md`，了解公司与团队；再读 `CASE_STUDY.md` 和 `FIVE_DAY_ACCEPTANCE.md`，区分旧机制背景与本次新五日回放；运行 `python -m unittest discover -s tests -v`、`python src/product_demo.py` 查看可分享的合成产品档案。`SOURCE_PROVENANCE.md` 说明代码从何而来、哪些改动已验收。最后看 Git 日志中的决策、修复和检查。

## 诚实的完成度

**已实现**：离线合成五日→39 日→报告闭环、控制/验证演示、缓存五日新 root 的唯一运行和独立复算、五日同簇去重、真实 39 日 v1 超时和 v2 空事件类型错误的故障证据、逐分片检查点、v3 单独批准后真实完成 312/312 分片与 39/39 日、本地独立复算、旧接受版同式 parity 和私有因子公式报告。**尚未实现**：关聊后主动投递、生产身份签名、真正未接触评价期。旧 39 日数值只在本次完成后作 parity，不用于选公式或改门槛；已接触窗口不能称新样本外。这些边界不影响课程原型展示，但不应写成已完成的生产能力。


## 本机补充验收

见 `SUBMISSION_REVIEW.md`：新版逐项证据、原型与设计的区别、实际本地运行记录、用户最小演练步骤。运行 `python3 src/course_acceptance.py` 复现本机验收。
