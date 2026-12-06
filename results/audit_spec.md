# AUDIT-2 报告：REBUILD_SPEC.md 对照已知事实核验
> 审计人：strict-auditor（独立审核员）· 2026-09-10
> 对象：C:/EpiPrev/REBUILD_SPEC.md（REBUILD_SPEC v1）
> 方法：逐条对照 team-lead 下发的 8 项已知事实 + SPEC 内部一致性检查 + 旧项目（D:/EpiPrev）实证经验移植审查。
> 纪律：只读 SPEC + 本报告输出；未修改任何项目文件。

## 一、8 项事实逐条核验（全部 PASS）

| # | 事实 | SPEC 位置 | 核验结果 | 证据 |
|---|---|---|---|---|
| ① | Zenodo record 10448728, hfc_pubEpitopes.csv, md5=439afa380a4c9154dc8e90a3b8514bc4, 83MB | §1 数据表 | PASS | line 13 逐字一致：record **10448728** (v2) / 83MB / md5=439afa380a4c9154dc8e90a3b8514bc4（全小写 32 位，格式合法） |
| ② | Dolphyn split wildtype 分组 random_state=1；test 176 / balanced train 2272 / train 全量 3280 | §2 | PASS | line 23-24 逐字一致；且 line 25 加固：四份产物 sha256 入 split_locks.json + 运行前强制复验（超出事实要求，方向正确） |
| ③ | 嵌入维度 mean 5248 / meanmax 10496（2560+1152+1536 及 ×2） | §3.1 + §4 锚点表 | PASS | line 33 "mean concat 5,248-d / meanmax concat 10,496-d"；算术自检 2560+1152+1536=5248 ✓ ×2=10496 ✓；line 70 锚点表同值 |
| ④ | fuse_plm 评估公式 clip-before-exp：`1/(1+np.exp(-np.clip(out,-30,30)))`；训练损失走 raw logits（BCEWithLogitsLoss） | §3.3 | PASS | line 45 公式逐字一致并标注"钉死/clip 必须在 exp 之前"；line 47 "训练 BCEWithLogitsLoss 走 raw logits（clip 仅评估路径）"——评估/训练两路径分离表述准确 |
| ⑤ | SIR-9 三防线（F1 mp 子进程心跳 / F2 进度绑心跳 loading 3600s run 900s / F3 ctypes 父死自毁） | §3.1 | PASS | line 34：F1 `{log_dir}/{task_id}.heartbeat` 与 gpuq 调度器约定一致（gpu_scheduler.py:464-465 `LOG_DIR/{task_id}.heartbeat`）；F2 progress 戳 + 3600/900 双阈值；F3 OpenProcess(SYNCHRONIZE)；embed_fn `if hasattr(out,"detach"): out=out.detach().cpu().numpy()`（今晚 TypeError 事故的修复已固化为规格） |
| ⑥ | 锚点数字表 | §4 | PASS | line 64-70 逐项核对：RF 0.6760/0.7686/0.9914 (Δ≤0.02) ✓；peds_rf 0.6873±0.0185 ✓；peds_mlp 0.6280±0.0029 ✓；B3 0.8232 ✓；logit_stack 0.82808 ✓；zca_concat reg 0.598/0.580 ✓；Y2 mcc B3 0.0851 / stack 0.0883 ✓。SPEC 额外附 ef10 6.63/6.56、precision@0.5pct≈0.0514、论文参考值 0.6726/0.7624/0.9924——与已知事实不冲突，属合理补充 |
| ⑦ | esm3 嵌入必须 L2 归一化（原始 std≈253） | §3.1 + §3.3 | PASS | line 31 "嵌入必须 L2 归一化——原始 std≈253 是未归一化特征"；line 48 "ESM3 通道入融合前 L2 归一化"——提取端与融合端双覆盖 ✓ |
| ⑧ | head 结构 Linear(d,128)→Linear(128,1) 禁直出 | §3.2 | PASS | line 40 "Linear(d_in,128) → Linear(128,1)（雷区：禁 Linear(d,1) 直出头）" |

**结论：8/8 全部 PASS，无事实性错误。**

## 二、发现的问题与隐患（非阻塞，建议 lead 裁决）

### [MINOR-1] §3.1 "hidden_states[-1] mean-pool" 表述歧义，有实现踩坑风险
line 31 写 esm2 塔 "`hidden_states[-1]` mean-pool，禁 pooler_output"，但 line 33 规定存储口径是 mean‖max 双池化。两处并读有歧义；更实际的坑是：实现者若按字面理解去传 `output_hidden_states=True` 再取 [-1]，会白白保存全部 36 层隐状态、显存翻倍（batch 256 下极可能 OOM）。
**建议**：明确写为"取 `last_hidden_state`（数值上即 hidden_states[-1]，无需 output_hidden_states=True）；池化方式按本节 mean‖max 双口径执行"。

### [MINOR-2] "33 chunks 级"数字来源不明，chunk_size 未定值
line 36 写 "3,433 unique 分块跑（33 chunks 级）"，但旧实现默认 chunk_size=2000 → 3433 行仅 2 chunks；batch 256 全同长 15aa → 14 batches/塔。33 与两者都不匹配。§3.1 全文未规定 chunk_size，gpu-filler 实现时只能猜。
**建议**：lead 明确 chunk_size 定值（或删除"33"这一无依据数字，只保留"分块 + SIR-4 幂等续跑"要求）。

### [ADVISORY-1] 旧项目实证隐患，重建时应随规格移植（对应 §3.1 SIR-9）
以下三条来自今晚对旧 D:/EpiPrev 版本的逐行审计实证，SPEC 当前措辞照抄旧代码会把隐患带进 C 盘新版：
1. **F3 OpenProcess 失败返回 0 而非 None**：ctypes `OpenProcess` 失败返回 0（不抛异常），旧代码 `h is not None` 挡不住 0；`WaitForSingleObject(0,...)` 返回 WAIT_FAILED(-1)≠0 → 不自杀。仅当父进程在 spawn 引导（~15s）内死亡时触发，此时心跳子进程成孤儿永生喂心跳——假活复发窗口。参考实现（gpu-filler 三关验证版）用 `if not h: 视为父死` 正确覆盖了此分支。
   **建议**：重建时写 `h = k32.OpenProcess(SYNCHRONIZE, False, pid) or None`，且 WaitForSingleObject 返回非 WAIT_TIMEOUT 时一律视为父死（fail-dead，与假活事故"宁可误杀不可假活"的教训同向）。
2. **ext 外部提取脚本必须继承 detach 防线**：旧 `extract_external_embeds.py`（vrc7k/pv2t/phagescan 三臂用）存在与今晚 peds 事故同款的 TypeError（embed_fn CUDA tensor 直接赋 numpy 数组，无 `.detach().cpu().numpy()`），当时未修。§5 执行顺序包含 ext P1-P3，但 §3 模块清单未单列 ext 脚本规格。
   **建议**：SPEC 补一行"ext 提取脚本 = §3.1 规格的参数化复用（含 SIR-9 全防线 + detach 赋值）"，防止重建时漏带。
3. **组装/concat 阶段的 F2 覆盖**：assemble（秒级 CPU 活）不会触发 900s 停跳，安全；但建议重建时在组装完成、concat 完成、写 manifest 后各补一次 touch_progress，保证阶段切换处进度戳连续。

### [ADVISORY-2] 解释器共用邻居环境
line 4 指定 `C:/Users/TS/.conda/envs/PGPR-PHYTOSHIELD/python.exe`（PGPR 是邻居项目环境）。存在依赖耦合风险：对方升级/卸载包会直接影响本管线复现。无法从 8 项事实判定对错，仅提示风险；若为临时借用，建议 milestone 后迁独立 env 或冻结 pip freeze 快照入 results/。

### [NOTE] 未独立验证项（依赖下游证据）
- 模型白名单 9/9 "已实测 OK"（line 5）与 C:/PLM 路径迁移：我无法从 SPEC 本身验证，依赖 gpu-filler 的 verify 证据，属后续逐模块审计范围。
- MOESM7/OSF/外部 fasta 的行数与校验值：数据重下完成后按 §1 表逐项复核。

## 三、审计结论
- REBUILD_SPEC.md 与 8 项已知事实 **8/8 逐条一致**，可作为唯一真相源使用。
- 3 个 MINOR/ADVISORY 事项均为措辞或实现提示级，**不阻塞**六模块重建启动；建议 lead 对 MINOR-1/2 做一句话裁决（改 SPEC 或口头定值），ADVISORY-1 三条转给 gpu-filler 作为实现红线。
- 后续：等待 lead 逐模块转入，按 SPEC §3 逐条审计（py_compile + 冒烟证据 + 逻辑正确性），不 rubber-stamp。

---
审计证据留档：本报告即核验底稿；SPEC 行号引用均指 C:/EpiPrev/REBUILD_SPEC.md 当前版本（2026-09-10 01:4x 生成）。
