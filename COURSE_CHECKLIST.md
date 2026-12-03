# 交付检查清单

| 检查项 | 位置 |
|---|---|
| 公司、客户、产品用途和质量标准 | README、PRODUCT_BRIEF |
| 团队与带注释流程图 | TEAM_WORKFLOW、DESIGN |
| 岗位输入输出、工具、来源、权限及负责人审批 | TEAM_WORKFLOW、prompts、skills |
| 代码、配置、依赖和示例 | src、config、requirements.txt、examples |
| 测试、恢复及改进验证记录 | examples/course_acceptance.json、tests、REAL_39D_STATUS |
| 实际 Agent 分工与交接 | agent_case/ |
| 身份、本人贡献、安装运行与导航 | README |
| 完整 Git 历史及可独立审查的项目文件 | .git、src/build_submission_zip.py |
| 无凭据或私有市场数据 | 打包检查及脱敏说明 |

运行 `python3 src/course_acceptance.py` 检查本地原型。打包前提交项目文件；压缩包名称为 `23300660020-aic.zip`。不得使用 git archive 或托管平台的 Download ZIP 代替含完整 Git 历史的提交。
