# AUDIT-R1 报告：extract_peds_embeds.py（GPU 首跑脚本完整快审）
> 审计人：strict-auditor · 2026-09-10 · 解释器：PGPR-PHYTOSHIELD env
> 版本说明：审计中途 gpu-filler 修正落盘（文件 mtime 02:45:42），本报告针对**修正后版本**；修正前版本另经实测比对（见"已修"节）。
> 方法：逐行静态审查 + rg 契约核对 + 独立动态实验（JSON 键往返/续跑插桩/CPU 冒烟复跑）。

## 一、已修项（chief 修正令，实测复验通过）
1. 红线 a（output_hidden_states 白存 36 层）：现 :201 `model(**enc)` + :202 `out.last_hidden_state`——py_compile + 冒烟复验 ✓。
2. CHUNK_SIZE_DEFAULT 104→105：:49，算术自洽 32×105+73=3433 ✓。
3. 【修正令未列、审计实测逮到且已同步修复】manifest 键类型 bug：原版 `manifest[ci]`（int 键）经 json.dump/load 往返变 str，`ci in manifest` 永远 False → **断点续跑永不生效（SIR-4 失效）**。现 :391 `key = str(ci)` 修复；实测第二次 run_tower "new=0 skipped=3" ✓。

## 二、当前版本实测复验
- py_compile PASS；`--smoke`（CPU dry mock）PASS：lock/续跑 skip/dual-pool shape/manifest/心跳子进程实测存活并出 alive 行/SIR-0 gate 实测 fire。

## 三、PASS 项（证据=文件:行号，当前版本）
1. 红线 b F3 fail-dead：:112-123 每循环 OpenProcess，`if not h: return`（0/NULL→自毁），WaitForSingleObject != WAIT_TIMEOUT 一律视为父死（WAIT_FAILED 也自毁），CloseHandle 每循环释放——**严于旧版**，孤儿假活窗口已封死。
2. 红线 c detach 赋值：:203-204 / :239-240 / :266-267 三塔输出 `detach().cpu().numpy()`。
3. esm3 L2 归一化：:268-270 提取端归一化，norm==0 防除零。
4. SIR-9 F1/F2：mp.Process daemon 子进程（:160-162）30s 原子写 heartbeat（tmp+replace :143-146）；F2 progress json {phase,last_advance_ts}，loading 3600s 豁免 / run 900s 停跳（:124-141）；每塔启动时重置 loading 戳（:158-159）+ 加载完成转 run（:387）+ 每 chunk touch（:413）——阶段覆盖完整。
5. 单实例锁：rg.make_lock 目录锁 + 活主让位 + **陈锁改名不删**（_runtime_guard.py:110-133，实测语义核对）；release 只删自己 pid（:314-326）；finally 释放（:420）。
6. 断点续跑：manifest 记 sha256/rows/ids（:408-411）原子写（:412）；skip 实测生效。
7. 写盘 5 重试：rg.atomic_write_bytes unique tmp + os.replace + fsync + 5 重试（_runtime_guard.py:58-75）。
8. 双口径 mean‖max [N,2*dim] 一次前向：meanmax_pool :282-288 + shape 断言 :405-406。
9. 长序列 guard（L≥100 减半 batch）:341-342；esm2 口径 add_special_tokens=False + attention_mask 精确 residue（:198/:205，与旧版剥 special_tokens_mask 数值等价）。
10. SIR-0 gate（无 SCHEDULER_TASK_ID 且非 chain_local 拒跑）实测 fire；spawn 安全（main `__main__` guard + worker 模块级可 pickle）。
11. gpu_smoke 单序列三塔 + 逐塔 del+empty_cache（:431-453）；fasta 三断言 3456/3433 + sorted 确定性。
12. esm_local_roots strict + HF_HUB_OFFLINE/DSR_DISABLE_ESM_LOCAL_PATCH（rg:21-22）。

## 四、仍 FAIL——P0 ×4（放行 GPU 首跑前必须修）
### [P0-1] load_esm2 无 fp16：首塔加载即 OOM
:190 `AutoModel.from_pretrained(ESM2_3B_PATH, local_files_only=True)` 无 torch_dtype——ESM2-3B 2.8B 参数 fp32 ≈ 11.2GB，PGPR 邻居占 9GB 后可用 6-7GB，**必 OOM**。旧版实测用 fp16（5.6GB）。修：`torch_dtype=torch.float16`。建议 SPEC §3.1 补 dtype 规格（esm2 fp16；esmc/esm3 官方默认）。

### [P0-2] esmc/esm3 mask 全真未剥 BOS/EOS：静默产错数字
:241 / :271 `mask = np.ones(res.shape[:2])`——旧版实测口径是 `res[:, 1:-1]=True`（剥 BOS/EOS，"逐残基"）。当前版本把特殊 token 计入 mean‖max → esmc/esm3 特征与旧管线不可比 → B3 0.8232 / zca 0.598/0.580 / logit_stack 0.82808 等全部下游锚点漂移，**且无报错**。修：两处 mask 剥首尾（esm2 不动，其 attention_mask 本就精确）。

### [P0-3] 心跳路径与 gpuq 契约脱钩：1200s 必误杀
start_heartbeat :154 硬编码 `rg.LOGS_DIR`（C:/EpiPrev/results/logs），而 gpuq 调度器监控的是它注入的 `SCHEDULER_LOG_DIR`（gpu_scheduler.py:1158-1159 注入、:464-465 LOG_DIR/{task_id}.heartbeat）。两者不一致 → 调度器永远看不到 worker 更新 → heartbeat_timeout 1200s 循环误杀。修：`log_dir = os.environ.get("SCHEDULER_LOG_DIR") or rg.LOGS_DIR`。

### [P0-4] 缺 concat/双口径最终产物步骤
脚本只落 per-tower chunk_*.npy（mean‖max）+ per-tower manifest；**无三塔 concat 5,248/10,496 落盘、无 mean 前半切片、无 emb_ids.txt、无全局 manifest.json**——SPEC §3.1 产物规格（锚点表"嵌入维度 mean 5,248/meanmax 10,496 精确"）缺实现，下游 internal_cells 无输入。修：三塔循环后补 assemble+concat 阶段（含 advance_progress 覆盖）。

### [P0-5·链路] gpuq 任务 JSON cmd 与脚本 CLI 不匹配（放行即崩）
tasks_all_rebuild.json peds_embed_all cmd 含 `--batch_size 256 --out ...`——argparse 无这两个参数（--out-dir 带连字符、batch_size 是模块常量）→ **启动即 argparse exit 2**。internal_cells（--emb-dir/--out）、fusion_ladder（--ladder/--seeds/--out）、y2_calib（--metrics/--out）同样不匹配各自 CLI。需 lead 统一裁决：改 JSON 对齐 CLI 或各脚本补参（建议脚本加 `--batch_size`）。另：JSON --fasta=peds_15mer_unique.fasta vs 脚本默认 peds_15mer.fasta，文件名二义需确认。

## 五、WARN/P2
1. [P1] esmc tokenization 链未实测：:220-231 ESMProtein.encode(model.tokenizer) 无旧版实测过的 `_tokenize` 回退，失败即 raise；gpu_smoke 会验证，建议补回退。
2. [P1] esm3 本地权重路由单点：仅 esm_local_roots.install(strict=True)；ImportError fallback（:69-75）只校验 esm2 目录（与 esm3 无关，逻辑错位），无 esm_local_roots 包时 esm3 塔会试图联网→被 OFFLINE 挡→崩。
3. [P2] run_tower finally :419-428 无 del model/tok——SPEC"在持有作用域 del"字面违规；finally 内 empty_cache 因 model 仍被引用而空转（函数返回后帧销毁兜底，实际后果轻）。修：finally 开头 `model = tok = None`。gpu_smoke 已有 del（:445）。
4. [NOTE] 每塔 start_heartbeat 起新子进程，三塔累计 3 个心跳进程并行写同一文件（原子替换无害，冗余）；F2 停跳即 return（单向门，进度恢复不续跳）——fail-dead 取向可接受，语义与旧版不同，记录在案。

## 六、结论
**R1 = FAIL（P0×5 含 1 条链路），不可放行 GPU 首跑。** chief 快查的 2 处违规已修并复验；审计另逮 manifest 键类型续跑失效（已同步修）、fp16 缺失、BOS/EOS 口径回归、心跳路径脱钩、concat 产物缺失、JSON-CLI 不匹配六处。P0-1/P0-2/P0-4/P0-5 + 两条 P1 修完并重跑冒烟后，我复审放行。
