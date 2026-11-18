# Final Project 核对（2026-11-18）

| 课程要求 | 本项目证据 | 状态 |
|---|---|---|
| 重要且持续的金融任务、使用者、输入、截止 | README、DESIGN、SOP | 已写 |
| 多阶段依赖、角色权限、带注释图 | DESIGN、prompts | 已写 |
| 持久状态、恢复、重复启动拒绝 | src/core.py、examples/demo_evidence.json | 合成演示通过 |
| 独立验证、人工门、有限修订 | src/independent_verify.py、tests、SOP | 合成演示通过；真实门未批准 |
| 时间/成本上限、版本和回滚 | config/policy.json、DESIGN | 设计合同；外部进程硬限额尚未连接 |
| 可分享输入输出、运行指南 | examples、README | 已写 |
| 真实完整 Git 提交历史 | 本仓库 .git，两个开发提交及最终检查提交 | 已写 |
| 作者姓名与学号、最终课程包名 | README 占位；待负责人提供学号 | 待填写 |
| 未接触评价期与真实运行 | 数据可用性尚未核实 | HOLD |

旧项目验收证据只在 SOURCE_PROVENANCE 中作为来源引用；本项目没有真实市场研究结果。当前控制器只用于合成演示，远端接口、真实身份认证与市场适配尚未接入，因此真实批次不能由此控制器启动。
