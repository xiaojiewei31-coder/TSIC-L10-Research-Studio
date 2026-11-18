# 来源与移植清单

2026-11-18 只读扫描。下列文件均未复制进本项目；新实现按接口思想独立编写。SHA 为原文件 SHA256。旧验收证据只是来源说明，不是新项目 parity。

| 原始绝对路径 | 用途 | SHA256 | 已知验收证据 | 类别、处理与限制 |
|---|---|---|---|---|
| C:\example-user\Desktop\wxt2.0\代码demo\39日ic代码\code\tsic_l10_p1_audit_20260910_r5_r1.py | 基础快照与 s10 语义 | caf64a9810d1174a1b2ea03b8605a2e59ceaa3a39645e1ce8303f9201f8fe3da | 首轮已验收审计，见旧 SOP 第13节 | 仅参考设计；批次代码；含旧因子与数据依赖 |
| C:\example-user\Desktop\wxt2.0\s10_agent_workflow\src\workflow.py | 持久状态和 SHA | 5ef13cf33f54a21d408b9e56c4bcbcb85e888ee0664ea305920e9e25a524247b | 旧 tests/test_workflow.py | 改造思想，不复制；控制器通用思路；human 字符串门不充分 |
| C:\example-user\Desktop\wxt2.0\s10_agent_workflow\src\verify_39d.py | 充分统计独立复算 | 2a08041b045a6f79a4534fdf4f33c2b9be6acc90826e97cc209285827daa7a70 | 旧 tests/test_verify_39d.py 与 39 日验收报告 | 仅参考设计；旧批次专用；39 日日期硬编码 |
| C:\example-user\Desktop\wxt2.0\s10_agent_workflow\src\monitor_39d.py | 耐久监控、重接 | 17a22e1db465058600f9dc41be446c4023f10954a54858da80a5b9feb6ddddf7 | 旧 tests/test_monitor_39d.py | 仅参考设计；旧批次专用；远端路径不得移植 |
| C:\example-user\Desktop\wxt2.0\s10_agent_workflow\pilots\oc190_oc191_c05\launch_oc190_5d_20261110.sh | 耐久 launcher | bfeaeae2183f35bb88d515460f9ed38b2b770a96c3d17942f6e9145293fc15ae | 旧本地 preflight 记录 | 仅参考设计；旧批次专用；不复制远端路径 |

数据盘点：旧工作区存在 2025-10 五日与 2025-11/12 39 日结果，二者已接触。可用 Snapshot/Order/Trade/Cancel 历史日期、交易所完整性与新未接触期间尚无获准数据目录清单，不能宣称可用。旧数据库适配依赖私有连接、字段字典和远端环境；本项目只保留抽象接口设计，不复制配置、日志、市场记录。

移植验收：当前无原样复制文件，故不存在可称为生产基础库的 parity PASS。合成计算与控制测试仅证明本地原型；真实数据 parity 须在获准数据/固定基线下另做。
