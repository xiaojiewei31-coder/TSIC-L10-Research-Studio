# 交付状态

| 项目 | 状态 | 证据 |
|---|---|---|
| 公司、产品与团队设计 | 已提供 | PRODUCT_BRIEF、DESIGN、TEAM_WORKFLOW |
| 实际团队协作 | 研究方案、计算、独立复核及客户报告 | agent_case/ |
| 合成筛选与研究档案 | 可运行 | src/product_demo.py、src/closed_loop_demo.py |
| 本地验收 | 全部回归测试、演示、跨进程恢复及错误注入通过 | examples/course_acceptance.json |
| 五日真实案例 | 40/40 分片完成，独立复算通过 | FIVE_DAY_ACCEPTANCE |
| OC129 39 日案例 | 312/312 分片、39/39 日完成，独立复算记录通过 | OC129_39D_ACCEPTANCE |
| 运行异常 | 超时及空事件错误有记录 | REAL_39D_STATUS |
| 资料保护 | 私有行情、凭据与详细统计不随包提交 | README、打包检查 |

真实案例使用已接触的历史窗口。公开原型的运行不重新认证私有市场统计，不构成新的样本外研究。实际岗位协作记录与本地确定性复算分别交付。
