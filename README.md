# TSIC-L10 Research Studio

**AI Coding in Finance · Fall 2026 Final Project**

- 学号：**23300660020**
- 姓名：**wei xintong**（由本人提供）
- GitHub 仓库 URL：**暂无；本地 Git 历史完整收录在提交 ZIP 中**
- 本人贡献：研究主题和案例因子选择、研究负责人审批与产品边界；本仓库的工作流设计、代码、验证与文档由本人协同 Codex Agent 完成。

## 公司、客户与产品

TSIC-L10 Research Studio 是一个演示用的 AI 原生量化研究服务。客户是有十档盘口与事件基础缓存的研究负责人。客户给出研究问题和数据权限；Agent 团队扫描旧研究、提出机制、登记冻结规格，程序计算五日 IC/DQ 与共同样本去重，负责人冻结最终候选后评价 39 日，独立程序复算，最后交付可追溯的因子公式 Markdown 档案。客户据此决定是否继续研究；IC 不等于收益、独立 alpha 或生产可用。

本次固定案例是 **OC67 → OC113 → OC129 → OC159** 的旧库存受击机制演进。旧日期和结果已经接触，本次运行是工作流回放，不声称新样本外发现。2026-11-18 使用**已有缓存**的新五日 root 已真实完成并由本地独立程序复算通过；OC159 与 OC129 在共同样本上高度相关。负责人据冻结去重门选 OC129 单独进入真实 39 日回放；v1 **超时失败**、v2 **空事件类型错误失败**，失败证据保留；另批批准的 v3 完成 312/312 分片、39/39 日，本地独立复算与旧接受版同式 parity 通过。详见 [FIVE_DAY_ACCEPTANCE.md](FIVE_DAY_ACCEPTANCE.md)、[OC129_39D_ACCEPTANCE.md](OC129_39D_ACCEPTANCE.md) 与 [REAL_39D_STATUS.md](REAL_39D_STATUS.md)。

## 2026-12-03 新版复核与一键验收

已按 `docs/COURSE_REQUIREMENTS.pdf`（本机新版 FinalProject (1).pdf）核对。完整对应关系、可运行范围及本人最小演练见 [SUBMISSION_REVIEW.md](SUBMISSION_REVIEW.md)。团队角色和工作流是公司设计；离线原型使用确定性脚本，不声称本地演示会启动模型团队。

```sh
python3 -m pip install -r requirements.txt
python3 src/course_acceptance.py
```

已有 NumPy 时可直接运行第二条。Python 3.10+；本次实际在 Python 3.12、NumPy 2.1.2 验收。Windows 可使用 `python`。证据为 `examples/course_acceptance.json`，包括 12 项测试、三个演示、两个独立进程间恢复，以及固定输入上错误产物的拒绝与基线恢复。此入口不访问网络或真实市场数据；重复运行会更新示例产物和本次验收时间，不自动提交或改动 Git 历史。

## 快速演示

依赖：Python 3.10+；完整测试还需 NumPy。`demo.py`、`product_demo.py` 与 `closed_loop_demo.py` 只用标准库。离线命令不会访问数据库、远端或私有市场数据：

```powershell
python -m unittest discover -s tests -v
python src/demo.py
python src/product_demo.py
python src/closed_loop_demo.py
```

`product_demo.py` 生成五日 **SYNTHETIC** 因子档案；`closed_loop_demo.py` 继续展示五日去重、模拟负责人批准、39 个合成日评价、独立复算和最终报告，产物为 `examples/SYNTHETIC_39D_FACTOR_REPORT.md`。`src/demo.py` 是早期控制器的中断恢复和越级拒绝演示。真实五日的原始充分统计和远端状态在本机 `runs/`（Git 忽略），提交包只含脱敏摘要与程序，不含市场记录或凭据。模拟批准不等于真实研究负责人的 39 日授权。

## 文件导航

| 文件 | 用途 |
|---|---|
| [FINAL_PROJECT_GUIDE.md](FINAL_PROJECT_GUIDE.md) | 逐条解释新版作业要求与本产品的对应逻辑 |
| [PRODUCT_BRIEF.md](PRODUCT_BRIEF.md) | 公司、客户、产品、质量与使用场景 |
| [TEAM_WORKFLOW.md](TEAM_WORKFLOW.md) | 带注释团队工作流图、角色权限和交接 |
| [PRESENTATION_GUIDE.md](PRESENTATION_GUIDE.md) | 五分钟课堂展示提纲、演示命令与常见提问 |
| [CASE_STUDY.md](CASE_STUDY.md) | 四因子机制演进与历史边界 |
| [REPLAY_CONTRACT_DRAFT.md](REPLAY_CONTRACT_DRAFT.md) | 冻结来源、缓存身份和业务停止门 |
| [FIVE_DAY_ACCEPTANCE.md](FIVE_DAY_ACCEPTANCE.md) | 新五日回放终态与独立复算结论 |
| [REAL_39D_STATUS.md](REAL_39D_STATUS.md) | 两次真实 39 日失败与 v3 成功的脱敏摘要 |
| [OC129_39D_ACCEPTANCE.md](OC129_39D_ACCEPTANCE.md) | v3 真实终态和独立复算的脱敏验收 |
| [REAL_OC129_39D_REDACTED_REPORT.md](REAL_OC129_39D_REDACTED_REPORT.md) | 真实公式报告的可分享脱敏版本 |
| `src/`、`tests/`、`prompts/`、`skills/`、`config/`、`examples/` | 原型代码、测试、Agent 指令与可复用技能、配置、可分享输入输出 |
| `SOURCE_PROVENANCE.md`、`TASK.md`、`STATUS.md`、`HANDOFF.md` | 选择性移植、阶段合同、真实证据与跨轮状态 |

## 使用与限制

生产回放入口需要研究负责人签收的 manifest SHA、唯一新 root/claim 和缓存来源 SHA；`src/replay_preflight.py` 是本地身份门，`src/replay5d/` 是选择性移植并加固的五日计算模块，`src/verify_five.py` 独立复算充分统计。真实远端启动不是离线演示命令的一部分。控制器无法单靠 JSON 中的 `human` 字样认证人的身份；实际批准由本聊天中的研究负责人决定并绑定收据。聊天关闭后的主动消息投递尚未实现。

提交包 `23300660020-aic.zip` 是**现有本地项目文件夹**的完整压缩，包含隐藏 `.git/` 和真实非浅克隆历史；打包前运行测试、敏感内容扫描与 ZIP CRC 检查。仓库 URL 仅在实际创建后填写。

## 提交包脱敏边界

课程提交使用独立的脱敏仓库副本，保留真实开发提交的先后顺序，并增加安全审查提交；为移除历史中的内部路径和实际五日汇总数值，副本重写了 Git 对象，因此提交哈希与本机原开发仓库不同。原开发仓库历史未重写。提交包不含公司机器的主机名、账号、连接命令、数据库连接串、凭据、原始行情记录或缓存。远端目录已统一改为示例路径；五日真实汇总数值在共享文档中以 `[aggregate-redacted]` 标记。离线合成示例的数值可公开复算。`src/replay5d/` 保留通用计算接口和因子逻辑，真实运行仍需客户自行提供获授权的数据适配与环境配置。


## 本机 Python 版本提醒

ds 默认 Anaconda 环境可能调用 Python 3.9，不满足此原型的 Python 3.10+ 要求。可先用 `python3 --version` 确认。此机器已安装 Python 3.12，并成功使用以下命令运行全部验收：

```sh
/Library/Frameworks/Python.framework/Versions/3.12/bin/python3 src/course_acceptance.py
```

上述绝对路径仅用于本机。换电脑时选择 Python 3.10+ 环境，并在同一环境安装 requirements.txt；Windows 可使用 `py -3.12`（已安装该版本时）。
