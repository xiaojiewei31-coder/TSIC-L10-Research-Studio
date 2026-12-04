# TSIC-L10 Research Studio

AI Coding in Finance · Final Project

- 学号：23300660020
- 姓名：wei xintong
- GitHub 仓库 URL：https://github.com/xiaojiewei31-coder/TSIC-L10-Research-Studio
- 本人贡献：确定研究主题与案例因子、承担研究审批和产品验收；与 Codex 协同完成服务流程、程序实现、验证及文档。

## 公司与服务

TSIC-L10 Research Studio 为量化投资团队提供因子研究服务。公司面向已拥有授权盘口数据的研究负责人，将研究假设、数据核验、统计评价和质量复核组织成标准服务。客户获得一份因子研究档案，用于决定是否继续投入研究资源。

服务交付包括经济机制、精确公式、数据口径、五日筛选与去重、获批候选的 39 日评价、独立复算结论及使用限制。研究负责人保留公式、评价范围、计算预算、候选选择和最终验收的决定权。

案例围绕 OC67、OC113、OC129、OC159 的库存耗竭机制展开。五日筛选识别出 OC159 与 OC129 的高度相关性，负责人选择 OC129 进入 39 日评价。该评价完成 312/312 分片、39/39 日，并有独立复算记录。评价使用已接触的历史窗口，结论用于流程复现，不代表独立样本外发现或交易收益。

## 安装与运行

需要 Python 3.10+，完整测试还需 NumPy。已验证环境为 Python 3.12、NumPy 2.1.2。

```sh
python3 -m pip install -r requirements.txt
python3 src/course_acceptance.py
```

该命令运行 全部回归测试、三个离线演示、跨进程恢复，以及固定输入下的错误检测与基线恢复。结果保存至 `examples/course_acceptance.json`。演示使用合成数据，无需数据库、市场数据或网络连接；重复运行会重新生成示例文件。

macOS 如默认 Python 低于 3.10，可使用已安装的 Python 3.12：

```sh
/Library/Frameworks/Python.framework/Versions/3.12/bin/python3 src/course_acceptance.py
```

Windows 可在相应环境中使用 `python` 或 `py -3.12`。

## 实际团队交付

`agent_case/` 保存三个独立子 Agent 的真实协作记录。研究岗位先确定判定规则，主协调调用计算程序，质量岗位独立复算，报告岗位形成客户建议。该任务使用五日合成样本和两项指定参照，识别出线性重复并建议停止作为新增独立候选投入。客户报告为 `agent_case/client_report.md`，最终验收由负责人审阅。

```sh
python3 src/agent_case_compute.py
python3 src/verify_agent_case.py
```

上述命令复算已有输入和结果，不会重新调用模型。需要重新执行团队任务时，在支持子 Agent 的环境中按 `agent_case/role_instructions.md` 调度。

## 产品演示

```sh
python3 src/demo.py
python3 src/product_demo.py
python3 src/closed_loop_demo.py
```

三个入口分别展示执行控制、五日研究档案，以及筛选、模拟审批、39 日合成评价和报告交付。产品报告为 `examples/SYNTHETIC_FACTOR_DOSSIER.md` 和 `examples/SYNTHETIC_39D_FACTOR_REPORT.md`。SYNTHETIC 表示合成演示；其中批准收据仅用于演示。

## PDF 客户报告

客户报告可导出为一页 PDF，正文和数字来自已核验交付物。安装 XeLaTeX 及可选依赖后运行：

```sh
python3 -m pip install -r requirements-pdf.txt
python3 src/build_client_pdf.py
```

报告为 `output/pdf/client_report.pdf`；支持通过 `--plugin-script` 调用 LaTeX 插件编译。依赖、课件依据和检查流程见 `reports/README.md`。

## 文件导航

| 文件 | 内容 |
|---|---|
| PRODUCT_BRIEF.md | 客户需求、服务价值、交付物和质量标准 |
| DESIGN.md | 经营流程、质量管理、执行控制与持续改进 |
| TEAM_WORKFLOW.md | 团队分工、带注释流程图、工具及权限 |
| CASE_STUDY.md | 研究案例与客户决策 |
| agent_case/ | 实际 Agent 协作的客户任务、岗位交接、计算复核及报告记录 |
| reports/、output/pdf/client_report.pdf | LaTeX 模板、可重复生成入口、PDF 客户报告与检查记录 |
| SOP.md、RESEARCH_CONTRACT.md | 研究规范与执行条件 |
| FIVE_DAY_ACCEPTANCE.md、OC129_39D_ACCEPTANCE.md | 筛选与评价的验收摘要 |
| REAL_39D_STATUS.md | 运行异常及恢复记录 |
| REAL_OC129_39D_REDACTED_REPORT.md | 客户研究报告的脱敏示例 |
| SUBMISSION_REVIEW.md、COURSE_CHECKLIST.md、FINAL_PROJECT_GUIDE.md | 要求对应、运行证据与交付检查 |
| PRESENTATION_GUIDE.md | 服务介绍与课堂演示提纲 |
| SOURCE_PROVENANCE.md | 计算模块来源与依赖 |
| src/、tests/、config/ | 程序、测试及配置 |
| prompts/、skills/、examples/ | 角色指令、可复用技能、示例输入与输出 |
| docs/COURSE_REQUIREMENTS.pdf | 作业要求原文 |

## 数据与运行范围

团队设计覆盖客户需求到产品验收。agent_case/ 保存 Codex 环境中实际子 Agent 协作记录；本地离线脚本使用确定性程序复算，不会自行启动模型团队。真实缓存计算需客户提供授权数据、适配模块和经签收的运行清单。公司不在提交包内提供连接信息、凭据、原始行情或私有充分统计。详细市场统计以 `[aggregate-redacted]` 标识，公开合成示例可独立复算。

完整 Git 历史随隐藏 `.git/` 提交；历史已作敏感资料清理，提交标识与私有开发环境可能不同。压缩包包含已提交项目文件，打包工具检查历史完整性、敏感模式和 ZIP 校验。历史研究验收属于脱敏证据，公开包可完整复现的是合成流程及回归测试。
