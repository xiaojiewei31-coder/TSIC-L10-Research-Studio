# 项目与课程要求对应

课程要求原文为 docs/COURSE_REQUIREMENTS.pdf，题目 Build Your Own AI-Native Company。本项目提供量化研究服务，产品是供研究负责人决策使用的因子研究档案。

| 课程要求 | 项目内容 | 审查位置 |
|---|---|---|
| 公司、客户、金融需求与产品价值 | 面向量化研究团队，解决结果难核验与重复研究问题 | README、PRODUCT_BRIEF |
| 产品用途与质量判断 | 支持继续、退回或停止研究；按一致性、可追溯性和信息增量验收 | PRODUCT_BRIEF、CASE_STUDY |
| 带注释团队与工作流图 | 客户请求到验收的岗位、依赖和交接 | TEAM_WORKFLOW |
| 工具、技能、知识来源与权限 | 角色表、岗位指令和研究技能 | TEAM_WORKFLOW、prompts、skills |
| Agent 实际交付 | 三个实际子 Agent 的方案、独立复核和客户报告交接 | agent_case/ |
| 区分研究判断与执行规则 | 负责人决定金融问题，程序计算，控制器管理阶段 | DESIGN、src/core.py、src/replay_preflight.py |
| 公司负责人保留的决策 | 范围、公式、预算、候选、交付验收 | README、TEAM_WORKFLOW |
| 可工作的原型与示例 | 合成筛选、模拟审批、39 日评价与报告 | src、examples、requirements.txt |
| 验证、改进与恢复 | 全部回归测试、跨进程恢复、错误注入及基线恢复、运行异常记录 | examples/course_acceptance.json、tests、REAL_39D_STATUS |
| 配置、安装与文件导航 | 环境说明、运行入口和文件表 | README、config |
| 完整 Git 历史和 ZIP | 已提交项目文件与隐藏 .git，打包时检查 | src/build_submission_zip.py |

提交文件名为 `23300660020-aic.zip`。合成原型可以独立运行；真实市场结果以脱敏摘要交付。原型不包含常驻模型团队、真实身份签名或交易执行。
