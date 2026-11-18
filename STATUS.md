# 状态

2026-11-18 最新用户纠正：本次直接从远端四表读取，运行中构造共享状态，不重建持久缓存，也不读旧温缓存。上一条“选择四表重建”的表述已被本条替代；旧记录保留以呈现真实修订过程。直读四表的旧 OC113 39日约80.83分钟、OC129约94.47分钟；新批仍待预算答复及直读四表统一 payload/parity。

2026-11-18 负责人选择四表重建，尚未确认新预算。旧 OC129 四表39日94.47分钟，OC159共享基础首次构建141.99分钟；新四列成本不直接由旧温缓存5分钟外推。已提出五日2小时、39日4小时上限，等待答复。依赖预算的远端启动未进行。

2026-11-18 本地来源预检：`python src/preflight_sources.py --source-root C:/example-user/Desktop/wxt2.0 --output examples/source_identity_check.json` 退出 0，六件原冻结规格 SHA 6/6 PASS；这仅证明旧文件身份，不证明新四列 payload 或远端准入。预算/缓存范围问题已发研究负责人，等待答复；依赖它的远端步骤未启动。

2026-11-18 新阶段：用户指定四列并要求尝试多 Agent 自动化。两个只读审计 Agent 分别核对旧规格/结果和新旧控制器。发现旧四列去重组不同，OC159 39 日只含 OC159/OC129，且新仓库控制器只支持合成数据。已形成 `REPLAY_CONTRACT_DRAFT.md`；未获得统一四列 payload、资源/预算预检或新批次批准收据，远端启动保持 PRELAUNCH-HOLD。旧工作区现有五日 v3 与未提交改动未触碰。

2026-11-18：建立独立仓库；旧工作区只读。课程 PDF 为一页，要求持久多阶段工作流、带注释图、恢复与独立验证、真实 Git 历史及含 .git 的 ZIP。真实数据可用性与未接触评价期尚未核实，真实研究 HOLD。后续命令与结果见 `examples/demo_evidence.json` 及提交历史。

2026-11-18 本地验证：python -m unittest discover -s tests -v，2/2 PASS，退出码 0；python src/demo.py 退出码 0，13 条合成结果、3 条标签、独立复算 PASS、越级/重复启动 HOLD。Git 提交 fe375ed、d2e09c3；本地 Git 身份为 Codex Agent <codex@local.invalid>，不代表学生作者。真实数据、真实批准和远端执行均未发生。
