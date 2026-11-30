# 来源与移植清单

## 2026-11-18 选择性移植：五日缓存接受版

以下四件来自 `C:\example-user\Desktop\wxt2.0\代码demo\shared_5d_cache_decomp_20261021\`，已验收证据为 `研究笔记/TSIC_L10_OC159_OC161_五日结果_20261021/五日验收与机制分析.md` 与其本地独立复算。仅复制代码，不复制市场数据、缓存、日志或凭据。

| 原文件 | 原 SHA256 | 新项目处理 | 依赖与限制 |
|---|---|---|---|
| `run_cached_decomp.py` | `A7E15E48B65CD19CA328CD94F4F69D4B608CFCB571193F8C944F924793B4E8E4` | 复制后增加逐 NPZ SHA 校验、缓存根改显式参数 | NumPy、另外三模块、源缓存 manifest；原版仅查大小 |
| `oc159_oc161_factors.py` | `124CDFF4D620968809762FC1C303B7C1764F7143A597179DD63C8C637935B0A6` | 原样复制 | 旧候选/参照注册表含七列，不是四列独立候选 |
| `cached_screen.py` | `3B9B6E204AE5433ADEC3217DBC790461F38CA5CB2357D6B27AEF4EA878C4BC89` | 复制后缓存根改显式参数 | 原 OC129/OC113/OC67 参考计算；只读旧缓存 |
| `mechanism_screen_oc131_oc138.py` | `55DC295E96295C7AAF73F06440DA90DC7E7832ADF5AA507CCACB52EFA24DCDC8` | 复制后缓存根改显式参数 | OC132 参照；同一源缓存 |

远端读取路径从运行 manifest/CLI 注入。五日新 payload 后续已通过远端自检、固定股日 parity、完整五日回放与本地独立复算；验收摘要见 `FIVE_DAY_ACCEPTANCE.md`。来源代码原有验收与本项目新 SHA 的验收分别记录。

## 2026-11-30 OC129 单因子 39 日回放

新 `src/replay39d/run_oc129.py` 参考旧 OC159/OC129 双列缓存评价程序（旧 SHA256 `BFB9F6EE844C971C2F3D9D6492334B2AACD14E04AB99B6B79E6229BFB2648F72`）的缓存读取、按日统计和耐久证据设计；它只计算 OC129，并增加正式依赖 SHA、按日身份检查点与兼容恢复。旧来源是批次专用代码，不作为通用基础库原样复制。旧 `oc129_oc130_39_factors.py` SHA256 `82E685F99C205D77190044CD5381353719E8FAFBE385A21C5FB234AEDA257C15` 是公式 parity 参照；共享 foundation 模块 SHA256 `3ADBE47CDBB3E4E56C3B0FBC0068150169FFA967FD4732D3F35253799BA7F0A0` 是客户环境提供的缓存解码依赖，均不复制进提交包。依赖从获授权运行环境注入，不包含连接参数或市场数据。

本项目新单列公式在固定 2025-11-03 的一股一天缓存上与旧接受版逐点一致（4740 行，最大绝对误差 0）。合成测试覆盖公式手算/镜像/尺度、39 日最终写盘和独立复算故障注入。新 39 日业务批次的终态与真实指标须另以新 root、充分统计和本地独立验证为准，不能用旧验收替代。

2026-11-18 只读扫描。下列文件均未复制进本项目；新实现按接口思想独立编写。SHA 为原文件 SHA256。旧验收证据只是来源说明，不是新项目 parity。

| 原始绝对路径 | 用途 | SHA256 | 已知验收证据 | 类别、处理与限制 |
|---|---|---|---|---|
| C:\example-user\Desktop\wxt2.0\代码demo\39日ic代码\code\tsic_l10_p1_audit_20260910_r5_r1.py | 基础快照与 s10 语义 | caf64a9810d1174a1b2ea03b8605a2e59ceaa3a39645e1ce8303f9201f8fe3da | 首轮已验收审计，见旧 SOP 第13节 | 仅参考设计；批次代码；含旧因子与数据依赖 |
| C:\example-user\Desktop\wxt2.0\s10_agent_workflow\src\workflow.py | 持久状态和 SHA | 5ef13cf33f54a21d408b9e56c4bcbcb85e888ee0664ea305920e9e25a524247b | 旧 tests/test_workflow.py | 改造思想，不复制；控制器通用思路；human 字符串门不充分 |
| C:\example-user\Desktop\wxt2.0\s10_agent_workflow\src\verify_39d.py | 充分统计独立复算 | 2a08041b045a6f79a4534fdf4f33c2b9be6acc90826e97cc209285827daa7a70 | 旧 tests/test_verify_39d.py 与 39 日验收报告 | 仅参考设计；旧批次专用；39 日日期硬编码 |
| C:\example-user\Desktop\wxt2.0\s10_agent_workflow\src\monitor_39d.py | 耐久监控、重接 | 17a22e1db465058600f9dc41be446c4023f10954a54858da80a5b9feb6ddddf7 | 旧 tests/test_monitor_39d.py | 仅参考设计；旧批次专用；远端路径不得移植 |
| C:\example-user\Desktop\wxt2.0\s10_agent_workflow\pilots\oc190_oc191_c05\launch_oc190_5d_20261110.sh | 耐久 launcher | bfeaeae2183f35bb88d515460f9ed38b2b770a96c3d17942f6e9145293fc15ae | 旧本地 preflight 记录 | 仅参考设计；旧批次专用；不复制远端路径 |

数据盘点：旧工作区存在 2025-10 五日与 2025-11/12 39 日结果，二者已接触。可用 Snapshot/Order/Trade/Cancel 历史日期、交易所完整性与新未接触期间尚无获准数据目录清单，不能宣称可用。旧数据库适配依赖私有连接、字段字典和远端环境；本项目只保留抽象接口设计，不复制配置、日志、市场记录。

移植验收：五日项目 payload 与缓存固定股日及历史参照通过 parity，完整五日回放已独立复算；39 日新单列投影只完成固定股日 parity，完整 39 日终态须单独验收。上述代码仍带有特定候选和批次语义，不能整体称为通用基础库。
