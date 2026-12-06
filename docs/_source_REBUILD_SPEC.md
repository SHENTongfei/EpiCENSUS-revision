# EpiCENSUS 复现重建规格（REBUILD_SPEC v1）
> 生成：2026-09-10 01:4x，team-lead 依 takeover+do-sci-research 协议从记忆台账提取。
> 旧工作区 D:/EpiPrev 已随坏 D 盘报废，全部迁 **C:/EpiPrev**。本文件是唯一真相源。
> 解释器（唯一）：`C:/Users/TS/.conda/envs/EpiPrev/python.exe`
> 硬性：HF_HUB_OFFLINE=1、DSR_DISABLE_ESM_LOCAL_PATCH 严禁设 1（0=放行本地路由）、esm_local_roots.install(strict=True)、PLM 白名单 9 模型 9/9 已实测 OK。

## 0. 目标（一句话）
在 C 盘重建 EpiCENSUS 全管线（数据→三塔嵌入→基线→融合→Y2 校准→外部验证），对拍已知锚点数字，全部复现（NO-FAIL）。

## 1. 数据清单（全部重下，落 C:/EpiPrev/data/）
| 项 | 来源 | 规格 | 校验 |
|---|---|---|---|
| hfc_pubEpitopes.csv | Zenodo record **10448728** (v2)，文件 hfc_pubEpitopes.csv | 83MB | md5 = 439afa380a4c9154dc8e90a3b8514bc4 |
| MOESM7（public_epitope_2015 布尔标注 = y2_public 标签本体） | ~~Dolphyn Nat Commun 2024 补充材料~~ | **[2026-09-10 数据线修正：MOESM7 不存在]** 论文页面仅 MOESM1-4（3 pdf + 1 zip SourceData），其中无 public_epitope_2015 文件。y2_public 改道裁决（lead）：**首选 (b) repo 现成 peds_labels_15mer.csv**（论文原定义、已过 split 锁对齐、RF delta=0）；先验其正类率是否 ≈0.409%（D 盘时代记录的 clf 正类率锚点）以确认语义同源；若不符再查 2023 virome 论文（s41467-023-37378-z）补充材料，最后才允许 (a) hfc_pubEpitopes.csv 阈值派生且仅作敏感性附录（D2 循环性免责） | xlsx/csv | 行数对齐 PEDS 肽集 |
| PEDS 原始（544 免疫优势肽 丙氨酸扫描+k-mer 扫描，59 人 425 样本） | GitHub **kepsi/Dolphyn**（codeload zip 直连）+ Zenodo | 仓库可能自带 data | 与 fasta 对拍 |
| peds_15mer fasta | 由 PEDS 生成：剥 GGGGS linker 取 15-aa | **3,456 行 / 3,433 unique**，零非标准氨基酸 | 行数+unique 数双重断言 |
| OSF 批量（SISCAPA Zscores 14,875×~96 样本、MyImmunity counts 244,000 肽、TBprog Zscores 50.7MB、PV2T） | osf.io（103 文件 ~294MB） | 逐文件字节校验+断点续传 | summary.json |
| 外部 fasta ×4 | MyImmunity 244k / TBprog 15k / VRC 7,226 / PhageScan 48,128 tiles | 各自质量全绿 | 数断言 |
| 外部嵌入提取脚本 | extract_external_embeds.py | **必须继承 §3.1 全部防线（SIR-9 三防线 fail-dead F3、detach 赋值、单实例锁、断点续跑、双口径）**——旧版 ext 脚本有同款 CUDA→numpy TypeError 未修，重建时一并修复 | py_compile+合成冒烟 |

网络纪律：代理 1099/10807 并列候选现探，都不通则 **hf-mirror.com 直连（实测 10.3MiB/s，禁止多线程）**、GitHub 走 codeload zip、Zenodo/Springer/OSF 直连与代理逐个 failover；404=跳过不重试；全部下载带断点续传+md5。

## 2. Dolphyn 划分（哈希锁，重建后先锁再跑）
- 分组：wildtype 分组，`random_state=1`，Dolphyn 原 split 1:1 还原。
- 三份：test 176 行 / balanced train 2,272 行 / train 全量 3,280 行。
- 重建后对四份产物各算 sha256 记入 `results/split_locks.json`；每次运行前强制复验，漂移即 raise。

## 3. 代码模块规格（全部重建于 C:/EpiPrev/code/）
全部英文代码、绝对路径、write_guard 式 purge-before-write、py_compile 过、`import _runtime_guard`。

### 3.1 extract_peds_embeds.py（三塔嵌入，GPU，gpuq 托管）
- 三塔顺序：esm2_3B（`C:/PLM/models/esm2_3B`，2560-d，Transformers AutoModel，AutoTokenizer→EsmTokenizer 回退；**取 `outputs.last_hidden_state`（≡hidden_states[-1]），禁传 output_hidden_states=True（会白存 36 层爆显存）、禁 pooler_output**）→ ESM-C-600M（`ESMC_600M_202412`，1152-d，逐残基后池化）→ ESM3-sm-open（`ESM3_sm_open_v0`，1536-d，ESMProtein→encode→forward(sequence_tokens=)，**嵌入必须 L2 归一化**——原始 std≈253 是未归一化特征）。
- batch_size=256（15mer 全同长）；每塔结束 `del model; gc.collect(); torch.cuda.empty_cache()`（在持有作用域 del）。
- **双口径**：每 chunk 存 mean‖max [N, 2*dim]（一次前向）；meanmax 主口径、mean=前半列切片。mean concat 5,248-d / meanmax concat 10,496-d。
- SIR-9 防假死三防线：F1 mp 独立子进程写心跳（`{log_dir}/{task_id}.heartbeat`，免疫 GIL）；F2 进度绑心跳（`{task_id}.progress` 戳，loading 期豁免 3600s、run 期 >900s 停心跳让看门狗兜底；**组装/concat/manifest 各阶段均 touch_progress**）；F3 ctypes OpenProcess(SYNCHRONIZE) 检测父死自毁——**实现必须 fail-dead：`h = OpenProcess(...) or None`，OpenProcess 返回 0/句柄 NULL 视为 None；WaitForSingleObject 结果非 WAIT_TIMEOUT 一律按父死处理（防句柄无效假存活 → 孤儿心跳永生）**。embed_fn 输出 `if hasattr(out,"detach"): out = out.detach().cpu().numpy()`。
- 分块：3,433 unique 按 **chunk_size=105 → 33 chunks**（32 满 + 尾块 73 行）；先单序列 GPU smoke（esm2 2560 / esmc 1152 / esm3 1536）再全量。

### 3.2 baselines.py（B0/B2/B3）
- B0 = RF + 手工特征（与 Dolphyn 对齐：556 维手工特征族，含 sc_poseleccharged 类电荷/结构特征）。
- B2/B3 = PLM 嵌入 MLP：head 结构 `Linear(d_in,128) → Linear(128,1)`（雷区：禁 Linear(d,1) 直出头）。
- `stratified_split` 与 plm_cells 同源复用；5 seeds (0-4)；BCEWithLogitsLoss；GPU 不够时 CPU 可跑（MLP 很小）。

### 3.3 fuse_plm.py（融合梯子）
- FusionNet：可学习温度 `self.log_temp.exp()`（禁模块引用 t.exp()）；ZCA 白化（reg 端前提、clf 端毒药——两族分开裁决）；sag/full 门控融合。
- **评估概率公式（钉死）**：`1/(1+np.exp(-np.clip(out,-30,30)))`——clip 必须在 exp 之前。
- 模式：single×3 / concat / zca_concat / sag / full / full_minus_esmc / full_minus_esm3 + logit_stack（三单塔 logits 堆叠，5 seeds）。
- `--dump-preds` 落 npz（preds/y/ids，验证可复算）；训练 BCEWithLogitsLoss 走 raw logits（clip 仅评估路径）。
- ESM3 通道入融合前 L2 归一化（P2.2 第 7 条）。

### 3.4 chain_driver.py + trigger_post_embeds.py
- owner.pid + ctypes OpenProcess(SYNCHRONIZE) 验活（活=让位退出/死=清 stale/异常保守按活）；锁目录存在 ≠ 持有者存活。
- trigger 幂等：按 CSV tag 去重（B2/B3 按 tag、融合按 mode+plms+seed1）；manifest 齐后自动接力 B2/B3→融合梯子→Y2。
- 长任务经 gpuq 托管（run_in_background），禁裸跑；heartbeat_timeout/output_stall=1200s。

### 3.5 plm_cells.py（2×2 factorial 主表）
- {PEDS,PLM} × {RF,MLP} 四格；每格运行前强制复验 split-lock 4/4 哈希；5 seeds；产出 plm_vs_rf 主表（手稿"超越唯一前作"）。

### 3.6 y2_calibration.py
- val 内分层 2-fold cross-fitting（防乐观偏差）；双策略：mcc_optimal（冻结阈值可移植）+ topk_10pct（固定预算筛查）；零重训零重校准纪律用于外部。

## 4. 复现锚点数字（全部对拍，偏差超限即停）
| 锚点 | 值 | 容差 |
|---|---|---|
| Dolphyn RF 复现 Test / OOB / Whole | 0.6760 / 0.7686 / 0.9914（论文 0.6726/0.7624/0.9924） | Δ≤0.02 |
| peds_rf / peds_mlp | 0.6873±0.0185 / 0.6280±0.0029 | ±0.01（确定性应逐位） |
| B3_mlp_esm3_sm clf（5-seed mean） | 0.8232（range 0.782-0.851） | ±0.005 |
| logit_stack clf（5-seed） | 0.82808 | ±0.005 |
| 三塔 zca_concat reg spearman | 0.598/0.580（seeds 0/1），ef10 6.63/6.56 | ±0.01 |
| Y2 校准 mcc（topk_10pct） | B3 0.0851 / stack 0.0883；precision@topk_0.5pct ≈0.0514 | ±0.005 |
| 嵌入维度 | mean 5,248 / meanmax 10,496 | 精确 |

种子全固定（0-4）；确定性数字应逐位复现，容差仅为环境浮点漂移兜底。

## 5. 执行顺序（齐头并进）
1. 【并行 A】数据重下（网络 CPU）→ split 重建+哈希锁。
2. 【并行 B】代码重建 + py_compile + 合成数据冒烟（不碰 GPU）。
3. 【GPU 闸门】plm_ctl verify 9/9（进行中）。
4. 1+2 齐后：gpuq 提交三塔嵌入（SIR-0/心跳 1200s/单实例/cwd=C:/EpiPrev/gpuq）。
5. 嵌入齐 → trigger 自动接力 B0-B3 → 融合梯子 → Y2 → 外部验证（ext P1 VRC7k → P2 PV2T → P3 PhageScan）。
6. 全锚点对拍 → milestone 战报。
空间纪律：只下清单内文件；模型白名单 9/9 禁止新增；中间产物单副本，npz/chunk 完整后不留 tmp。
