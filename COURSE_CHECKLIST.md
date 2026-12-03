# Final Project 提交核对（2026-11-27）

权威题目为 本机 `FinalProject (1).pdf` 的 **Build Your Own AI-Native Company**。逐条解释见 `FINAL_PROJECT_GUIDE.md`。

| 项目 | 位置 | 当前证据 |
|---|---|---|
| 公司、客户、金融产品、使用与质量 | README、PRODUCT_BRIEF.md | 已写；客户是研究负责人，产品是 Factor Dossier |
| Agent 团队与带注释工作流 | TEAM_WORKFLOW.md、prompts/roles.md | 已写；研究判断、控制规则和确定性计算分离 |
| 原型代码、技能、配置、可分享输入输出 | src/、skills/、config/、examples/ | 离线五日→模拟批准→合成 39 日→最终档案可运行；五日缓存模块与控制门存在 |
| 验证、更新与恢复证据 | tests/、examples/、FIVE_DAY_ACCEPTANCE.md、STATUS.md、Git 日志 | 8 项测试；真实五日 40/40、独立复算；合成 39 日独立重算和中断/重复启动断言 |
| README 身份、贡献、依赖、命令、导航、URL（如有） | README.md | 学号与姓名已填；无仓库 URL 如实标注 |
| 有意义的真实提交和完整 `.git/` | Git 日志及提交 ZIP | 打包前再次核对 |
| ZIP 名称及无私密资料 | `23300660020-aic.zip` | 打包前扫描全部跟踪文件、Git 历史与 ZIP CRC |

限制：负责人已按五日去重选 OC129，真实 39 日 v1 超时、v2 类型错误如实保留；v3 经新身份和预算的单独批准后完成，并通过本地独立复算。旧 39 日结果仅在本次完成后用于同式 parity。聊天关闭后的主动推送、真正签名身份认证和未接触的样本外评价尚未实现，不能称生产能力。


2026-12-03 新版复核及实际运行证据见 `SUBMISSION_REVIEW.md` 和 `examples/course_acceptance.json`；表内历史测试数量以当前 unittest 实际输出为准。
