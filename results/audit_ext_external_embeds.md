# AUDIT-EXT 报告：extract_external_embeds.py 专项审计
> 审计人：strict-auditor · 2026-09-10 · 对象：C:/EpiPrev/code/extract_external_embeds.py（705 行，gpu-filler 崩溃前交付版）
> 对照：extract_peds_embeds.py R1 终验版 + tasks_all_rebuild.json v2 + external_validation_inventory.md + 实测（py_compile/--smoke/路径/fasta 契约）。
> 未改动 gpu-filler 任何文件。不阻塞 peds 主线点火。

## 一、R1 防线继承核对——10 项 PASS（行号证据）
| 防线 | 位置 | 结果 |
|---|---|---|
| fp16 + pool 前 upcast | :237-238 / :255 | ✓ |
| BOS/EOS 剥离（esmc/esm3 zeros+[:,1:-1]；esm2 attention_mask 精确） | :301-302 / :341-342 / :249,:256 | ✓ |
| SCHEDULER_LOG_DIR 心跳契约 | :200 | ✓ |
| last_hidden_state（禁 output_hidden_states/pooler_output） | :253 | ✓ |
| SIR-4 续跑幂等 + manifest str(ci) 键 | :464-470 + smoke :630 实测断言 | ✓ |
| SIR-9 F1/F2/F3 fail-dead（逐字同 R1 终验版） | :145-195 | ✓ |
| detach().cpu().numpy() 三塔边界 | :255/:300/:337 | ✓ |
| esm3 L2 归一化 / esmc tokenizer 回退 / finally model=None / 单实例锁 / 5 重试原子写 | :338-340 / :283-291 / :495 / :377-395 / :366-370 | ✓ |
| SIR-0 gate + --smoke 前置豁免（R1 MINOR-1 同步继承） | :671-675 | ✓ |
| per-set 契约断言（行数/unique/长度范围/AA，严于主链） | :122-140 | ✓ |
实测：py_compile PASS；--smoke CPU 全绿 exit 0；assemble 维度断言 5,248/10,496 实测命中（:534-537）。

## 二、FAIL 项

### [P0-1] load_esm3 未继承 R1 终验修复：esm3 塔加载必崩
:51 `ESM3_ROOT="C:/PLM/models/ESM3_sm_open_v0"` 实测 isdir=**False**（真实根 C:/PLM/models/esm3_sm）；:316 直接 `ESM3.from_pretrained(ESM3_ROOT)` 用错路径。R1 的同款 P0 已在主链修复（resolve 契约+常量纠正），本模块（崩溃前交付）未同步。
**最小修法**：照抄 R1 终验版 load_esm3——import 失败诊断与加载分支均走 `esm_local_roots.resolve(ESM3_NAME)`，常量纠正为真实根。

### [P0-2] 变长集无按长度分桶：vrc7k（14-56aa）esm3 塔必炸 + esmc fallback pad 污染
- esm3_embed_batch :332 `torch.stack(tensors)`：peds 15mer 全同长掩盖了同长假设；vrc7k 变长 → stack RuntimeError **无捕获** → vrc7k esm3 塔必崩。旧 D 盘 ext 版有 `groups.setdefault(len)` 按长度分桶，重建版丢失。
- esmc_embed_batch :280 stack 变长失败 → 走 tokenizer 回退 :288-291（pad_sequence 尾部 pad）→ 但 mask :301-302 `[:,1:-1]=True` **未排 pad**（pad 在尾部被保留）→ pad token embedding 污染 mean/max（静默数值污染）。
- pv2t(64)/phagescan(168) 定长不受影响。
**最小修法**：embed_group 恢复按长度分桶（groups.setdefault(len) 后逐桶 embed），或 embed_batch 内 pad+attention mask；esmc 回退路径 mask 与 tokenizer attention_mask 对齐。

### [P0-3·链路] JSON v2 三条 ext cmd 共享 --out-dir：三集数据混串
tasks_all_rebuild.json :28/:40/:51 三条 ext cmd 均传 `--out-dir C:/EpiPrev/data/external/embeddings`。模块产物（{tower}/chunk_*.npy、per-tower manifest、concat_*.npy、emb_ids.txt）**无 set 前缀**：P1 vrc7k 完成后，P2 pv2t 的 run_tower 读到 P1 的 manifest（键命中即 skip 到错误数据），assemble 跨集混装。模块默认 out-dir 是 per-set（:687-688 data/embeddings_external/{set}，正确），JSON 显式传参覆盖成共享目录。
**最小修法**：JSON 回填时 --out-dir 改 per-set（.../embeddings/vrc7k、/pv2t、/phagescan），或删 --out-dir 用模块默认。

### [P1·链路] ext cmd 解释器仍是占位符
三条 cmd[0] = "PLACEHOLDER-PENDING-R6-CLI"（JSON :28/:40/:51）。CLI 已定稿（本模块），可回填真实解释器路径。当前 HELD，不阻塞主线。

### [P1·数据] 三个外部 fasta 未生成（实测 MISSING）
C:/EpiPrev/data/external/ 目录不存在；vrc_7k.fasta / pv2t.fasta / phagescan_tiles.fasta 均无。源数据核实：VRC_reactivity_validation.csv ✓ 与 PhageScan_PeptideAnno.tsv ✓ 已在 Dolphyn-src（VRC/PhageScan fasta 可重建）；PV2T 源待 OSF 补。**ext 链点火前置 = fasta 构建任务（#41/数据线），且需按 DATASETS 契约（7,226/15,000/48,128 行 + 长度域）产出行数对齐的产物**。另：JSON --fasta 命名（vrc_7k.fasta 平铺）与模块默认约定（external/{set}/{set}.fasta）不一致，回填时统一。

### [MINOR] smoke 无法暴露变长缺陷
dry mock 对变长天然免疫（:449-460 自产同 L 张量），[P0-2] 只有真塔才炸。建议 gpu_smoke 增加一条变长用例（如 14aa+56aa 双序列），让同长假设在放行前炸出来。

### [NOTE]
smoke 恢复 EPIPREV_CPU=1 纪律（:598）✓；phagescan 168aa 正确触发 long-seq guard（batch 24→12，:408-409）✓；chunk 粒度 per-set（1000/1500/2000）替代主链 105 是合理的 per-set 设计，续跑机制同源。

## 三、结论
**ext 模块 = FAIL（P0×2 模块内 + P0×1 链路 + P1×2 + MINOR×1）。**
继承质量整体高（10 项防线全落地），但 ①esm3 根路径修复未同步、②变长集分桶缺失（vrc7k 功能性必炸）、③JSON 共享 out-dir 混串三处必须在 ext 链点火前修复。均不阻塞 peds 主线（depends_on peds_embed_all + JSON HELD）。修复派单 chief 裁决，修后我复验；ext 点火另需 fasta 构建完成。
