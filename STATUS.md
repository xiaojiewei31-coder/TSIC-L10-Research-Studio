# 2026-12-03 课程包本机补充

新版原文已核对，补充依赖清单、一键验收和 SUBMISSION_REVIEW；本机 12 项测试、三个合成演示、跨进程恢复及固定输入错误注入均通过。输出见 examples/course_acceptance.json。本次不访问远端，不重新认证历史私有统计。下方为原包历史记录。

# 状态

2026-11-30 课程脱敏副本已同步真实 OC129 v3 终态：负责人单独批准精确新身份后，312/312 分片、39/39 日期、0错、EXIT=0/COMPLETE=PASS，约 304 秒；363 个抓回控制/统计/结果文件远近 SHA 一致，本地独立复算和旧接受版每日 IC/n/label_n parity PASS。真实详细数值报告与原始证据留私有目录，不在提交包。共享 `OC129_39D_ACCEPTANCE.md`、`REAL_OC129_39D_REDACTED_REPORT.md` 仅说明可审查的结论和公式；v1/v2 失败如实保留。历史窗口已接触，不称独立样本外。

2026-11-27 课程闭环增强：提交副本新增完全离线的合成五日→模拟负责人批准→39 个合成日→独立复算→最终 Markdown 报告演示。`python -m unittest discover -s tests -q` 8 项 PASS；`python src/closed_loop_demo.py` 输出 `SYNTHETIC_CLOSED_LOOP_PASS`。该演示不代表真实客户批准或真实 39 日运行；真实课程案例仍停在 39 日审批门。

2026-11-27 提交身份补全：用户提供姓名 `wei xintong`，已更新 README 和课程核对说明；此前“待填写”记录保留为真实历史。仅修改身份与说明，不改变五日结果或39日审批状态。更新后重新运行离线测试、Git/敏感内容检查与完整 ZIP 打包。

2026-11-27 课程提交整理：按新版 `FinalProject.pdf` 改写 README、公司产品简介、作业逐条说明与核对表；姓名待本人填写，学号由用户确认为23300660020。新增 `src/product_demo.py` 与可分享合成输入/档案，明确 SYNTHETIC，不复制市场数据。新增 `src/build_submission_zip.py`，将检查 Git 干净/非浅克隆、跟踪文件与历史 blob 的秘密模式、私有数据扩展名、ZIP 内完整 `.git/` 与 CRC。最终测试、Git/ZIP 验证结果在打包命令输出中记录；39日真实运行仍未批准。

2026-11-18 五日终态与验收：固定 root 单次状态为 COMPLETE/PASS、40/40、5/5、0错、REMOTE_EXIT=0、COMPLETE存在，墙钟[aggregate-redacted]秒；无第二次 launcher。`scp` 白名单抓回 exit0：40分片、5日统计、6结果及状态/批准/manifest。`python src/verify_five.py runs/five_day_terminal runs/preflight/source_cache_manifest.json C:/example-user/Desktop/wxt2.0` exit0，独立复算 PASS：35条日IC、18对相关、20个历史参照单元 parity。OC159 对 OC129 rho=[aggregate-redacted]，生产与独立去重均判 `enter_39d=false`。正式摘要见 `FIVE_DAY_ACCEPTANCE.md`。原始数据/充分统计不提交；39日仍在候选冻结与新预算门前。

2026-11-18 五日缓存课程回放唯一启动：负责人在本聊天批准 manifest SHA `7094f4318183e3f53f60c04bb8af8fcbeff726e10ee785d958d7082e42e5cc4b`、20分钟上限、无付费 API。批准收据 SHA `77331b5a5758cd837ea6ea6888baf5e22dac09c6af2e67da3cdc332e88b844bd`，上传后远端 SHA 一致；远端最后只读 preflight exit0/PASS，root_absent=true；本地 `claim_once` 只写一次 launch intent。唯一 `launch_five.sh` 调用 exit0，返回 PID `55268`、新 root `/example/tsic_course_l10_five_20261118_v1`、claim `tsic-course-l10-five-20261118-v1`。首次只读身份快照 exit0：CLAIM/PID/进程命令匹配，RUN_STATE `RUNNING`、0/40、0错；REMOTE_EXIT 待产生，COMPLETE 缺失。原始本地收据、manifest、远端快照保存在未提交的 `runs/preflight/`，项目内摘要与 Git 记录保留。启动阶段停止：未轮询、不重复 launcher、不自动进入39日；下阶段须单次状态/终态抓回与独立复算。

2026-11-18 缓存五日新 stage `/example/tsic_course_l10_stage_20261118_v1` 已建立，只上传新仓库七件代码/规格/launcher/preflight与旧来源 manifest；无市场数据复制、无业务 root 启动。五件初始 payload 本地/远端 SHA 一致；`run_cached_decomp.py self-check` exit0，8锚点与生产finalizer PASS；固定 `20251009/1/600519` 缓存 audit exit0，4740帧、OC129/OC132 parity PASS。首次远端只读资源探针因 heredoc 封装错误非零退出，已保留首错；仅修 shell 写法重验 exit0，三个拟议目标路径均不存在。正式五日 manifest SHA `7094f4318183e3f53f60c04bb8af8fcbeff726e10ee785d958d7082e42e5cc4b`，源缓存 manifest SHA `b365674cb06c7de4b88c1179207eca31d028c3ae20cc25e83dae70e9d63fbcce`，七 payload 本地身份门 `LOCAL_PASS`，远端 preflight exit0/PASS、root_absent=true；证据在忽略提交的 `runs/preflight/` 与 `examples/replay5d_*.txt`。20分钟是拟议停止上限，尚无本批人工签收；未调用 launcher。

2026-11-18 最新范围：负责人取消直读四表，课程案例假设客户已有五日/39日基础缓存。本批仅只读并验证缓存身份后计算因子/IC；不查询原始四表、不重建缓存。先前四表预算提问和性能审计合同已失效，须按缓存运行另定小预算。历史范围变更记录保留，不改写为成功。

2026-11-18 用户质疑旧80–94分钟外推并要求公式/向量化提速。静态性能审计发现旧 OC113 的worker累计读取占81.02%，OC129读取47.3%/核心48.3%；OC129及OC159已有NumPy归箱/向量化，不能凭猜测承诺提速。新建 `PERFORMANCE_AUDIT.md`，规定固定股日分层计时、针对热点最小改造、逐帧等值和同分片基准。尚未执行本批远端基准或报告本批预计耗时。

2026-11-18 最新用户纠正：本次直接从远端四表读取，运行中构造共享状态，不重建持久缓存，也不读旧温缓存。上一条“选择四表重建”的表述已被本条替代；旧记录保留以呈现真实修订过程。直读四表的旧 OC113 39日约80.83分钟、OC129约94.47分钟；新批仍待预算答复及直读四表统一 payload/parity。

2026-11-18 负责人选择四表重建，尚未确认新预算。旧 OC129 四表39日94.47分钟，OC159共享基础首次构建141.99分钟；新四列成本不直接由旧温缓存5分钟外推。已提出五日2小时、39日4小时上限，等待答复。依赖预算的远端启动未进行。

2026-11-18 本地来源预检：`python src/preflight_sources.py --source-root C:/example-user/Desktop/wxt2.0 --output examples/source_identity_check.json` 退出 0，六件原冻结规格 SHA 6/6 PASS；这仅证明旧文件身份，不证明新四列 payload 或远端准入。预算/缓存范围问题已发研究负责人，等待答复；依赖它的远端步骤未启动。

2026-11-18 新阶段：用户指定四列并要求尝试多 Agent 自动化。两个只读审计 Agent 分别核对旧规格/结果和新旧控制器。发现旧四列去重组不同，OC159 39 日只含 OC159/OC129，且新仓库控制器只支持合成数据。已形成 `REPLAY_CONTRACT_DRAFT.md`；未获得统一四列 payload、资源/预算预检或新批次批准收据，远端启动保持 PRELAUNCH-HOLD。旧工作区现有五日 v3 与未提交改动未触碰。

2026-11-18：建立独立仓库；旧工作区只读。课程 PDF 为一页，要求持久多阶段工作流、带注释图、恢复与独立验证、真实 Git 历史及含 .git 的 ZIP。真实数据可用性与未接触评价期尚未核实，真实研究 HOLD。后续命令与结果见 `examples/demo_evidence.json` 及提交历史。

2026-11-18 本地验证：python -m unittest discover -s tests -v，2/2 PASS，退出码 0；python src/demo.py 退出码 0，13 条合成结果、3 条标签、独立复算 PASS、越级/重复启动 HOLD。Git 提交 fe375ed、d2e09c3；本地 Git 身份为 Codex Agent <codex@local.invalid>，不代表学生作者。真实数据、真实批准和远端执行均未发生。
