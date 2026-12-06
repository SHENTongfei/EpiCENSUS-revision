# 实验与重算任务清单（可直接执行）

> 每个任务都有：目标 / 输入 / 步骤 / 产出 / 验收标准。
> 建议顺序：E0 → E1 → E2 → E3 → E4 → E5 → E6 → E7 → E8。E5 是枢纽，B/C 两条工作流都等它。

---

## E0. 环境与路径（半天）

### 问题
仓库里的脚本大量硬编码 `C:/EpiPrev/...`，接手者的机器上不存在这个路径。

### 做法
```bash
# 1) 建虚拟环境
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

```bash
# 2) 批量改写路径（脚本已提供）
python scripts/rewrite_paths.py --root . --dry-run     # 先看会改哪些
python scripts/rewrite_paths.py --root .               # 真正改写
```

改写规则：`C:/EpiPrev/data/` → `<repo>/data/`，`C:/EpiPrev/results/` → `<repo>/results/`，`C:/PLM/models/` 保留为环境变量 `PLM_ROOT`。

### 验收
任选一个脚本 `python code/_final_vrc2.py --help`（或直接读顶部常量）确认路径已变成相对路径。

> ⚠ **重要**：`code/_final_p3.py` 顶部读取 `data/vrc_immunoprev_train.npz`，该文件在当前数据集中**不存在**（已被 DNA 污染隔离为 `.QUARANTINED_DNA`）。
> **VRC2 的正式脚本是 `code/_final_vrc2.py`**，它读取 `vrc2_embeddings/vrc2` + `vrc2_immunoprev.npz`。以它为准，不要用 `_final_p3.py` 复现 VRC2。

---

## E1. 外部按抗原分组重划 + 重报（**最高优先级**）

### 目标
回应 R2-1：把随机 20/80 换成按「源抗原/蛋白」分组，重报全部外部指标。

### 输入
| 文件 | 内容 |
|---|---|
| `data/vrc2_immunoprev.npz` | 7,226 肽；字段 `seqs, Y, genus, species, gene, u_pep_id, peds_overlap` |
| `data/myimm_sub15k.npz` | 15,000 肽；字段 `seqs, Y`（**无任何元数据**） |
| `data/vrc2_embeddings/vrc2/*/embeddings.npz` | 六塔嵌入 |
| `data/myimm_embeddings/myimm/*/embeddings.npz` | 六塔嵌入 |

### 分组键的现实情况（已核实）

| 键 | 可用性 |
|---|---|
| `gene` | 297 个唯一值，但 **1,724/7,226 行为空**（24%） |
| `species` | 15 个唯一值（过粗，不能单独用） |
| `u_pep_id` 前缀 | 只有 2 个唯一值（`VirscanLar_001/002`），**不可用** |
| `peds_overlap` | 48 行总重叠，其中 39 行在 held-out；用于 clean 子集，不用于分组 |

### 推荐方案（双轨）

**主分析：序列相似度聚类分组**
1. 用 CD-HIT 或 MMseqs2 对 7,226 条 VRC2 肽做 90% identity 聚类（`-c 0.9`）。
2. 以 cluster id 为 group，做 `GroupShuffleSplit`，保持 20% calibration / 80% held-out。
3. 对 MyImm 15,000 条做同样处理。
4. 理由：审稿人真正担心的是 **overlapping tiles from the same protein**，90% identity 聚类直接对应这个担忧，且不需要缺失的元数据。

**敏感性分析：gene 分组**
- 只在 `gene != ""` 的 5,502 行上做 `GroupShuffleSplit(groups=gene)`，报告该子集的结果。
- 明确写出：1,724 行缺少 gene 注释，无法纳入 gene 级分组；主分析采用序列聚类。

### 步骤
```bash
# 1) 聚类
mmseqs easy-cluster data/processed/vrc2_peptides.fasta tmp/vrc2_clu tmp/vrc2_clu_tmp -c 0.9 --min-seq-id 0.9
mmseqs easy-cluster data/processed/myimm_peptides.fasta tmp/myimm_clu tmp/myimm_clu_tmp -c 0.9 --min-seq-id 0.9

# 2) 分组重跑（脚本需新增，放在 code/revision/grouped_external.py）
python code/revision/grouped_external.py \
  --cohort vrc2 \
  --labels data/vrc2_immunoprev.npz \
  --emb-root data/vrc2_embeddings/vrc2 \
  --clusters tmp/vrc2_clu_cluster.tsv \
  --calib-frac 0.2 --seed 42 \
  --out results/revision/grouped_vrc2.json
```

> 若 mmseqs 不可用：用 `sklearn.cluster.AgglomerativeClustering` 对 k-mer 特征聚类，或 CD-HIT。**不要因为工具缺失就退回随机划分。**

### 产出
- `results/revision/grouped_vrc2.json`
- `results/revision/grouped_myimm.json`
- `results/revision/grouped_vs_random.csv`（每模型两列：random / grouped / Δ）

### 验收
- [ ] 随机与分组两套数字都在，且能解释差异
- [ ] 分组后 calibration 与 held-out 的 cluster 无交集（必须断言）
- [ ] 方法排序是否变化，明确写出

### 预期与心理准备
分组后 AUROC **会下降**（预计 0.02–0.06）。这是正确结果，不是失败。审稿人明确认可「量化泄漏」的价值。

---

## E2. 配对显著性检验（1 天）

### 目标
回应 R2-2 与部分 R1-3。

### 对象
1. EpiCENSUS vs HGB-emb（VRC2、MyImm 的 held-out）
2. 六塔 vs 单塔 ESM2-650M（VRC2、MyImm）
3. P3 vs scratch（同 seed 配对）

### 做法
```python
# 伪代码
from scipy.stats import norm
# DeLong：相关 ROC 的 AUC 协方差
auc, se, (lo, hi), p = delong_roc_test(y_true, score_a, score_b)
# Paired bootstrap：固定样本，重采样 2000 次
deltas = []
for b in range(2000):
    idx = rng.randint(0, n, n)
    if len(np.unique(y[idx])) < 2: continue
    deltas.append(auc(score_a[idx], y[idx]) - auc(score_b[idx], y[idx]))
ci = np.percentile(deltas, [2.5, 97.5]); p = 2*min((deltas<=0).mean(), (deltas>=0).mean())
```

### 产出
`results/revision/significance_tests.csv`，列：
`comparison, cohort, n, auc_a, auc_b, delta, ci_low, ci_high, p_delong, p_bootstrap, n_boot`

### 验收
- [ ] 每个比较都有 Δ、95% CI、p
- [ ] 若 p ≥ 0.05，正文措辞改为「comparable」或「small but consistent」
- [ ] 多重比较：若同一张表做了 ≥5 个比较，加 Benjamini–Hochberg 校正列

---

## E3. 校准比例扫描（1 天）

### 目标
回应 R1-3 后半句：不同 calibration ratio 下的表现。

### 做法
对 10% / 20% / 30% / 40% 四档，每档 3 seeds（0–2）：
- P3（shrink-perturb + gentle calibration）
- scratch（无预训练）
- naive continued pretraining（无 shrink-perturb）

### 产出
`results/revision/calibration_sweep.csv`，列：
`cohort, ratio, protocol, seed, auroc, mcc, rho, ef10`

### 验收
- [ ] 四档齐全，每档 3 seeds
- [ ] 画一张折线图（ratio 为 x，AUROC 为 y，三条线），放进补充材料
- [ ] 若 P3 的优势只在某一档存在，如实说明

---

## E4. EF@10 重算（半天，**必做**）

### 目标
回应 R2-4。

### 定义（写进 Methods）
```
B_i = 1[Y_i ≥ Q_0.80(Y)]        内部 PEDS、MyImm
B_i = 1[Y_i ≥ 0.01]             VRC2
EF@K = (top K% 中 B=1 的比例) / (全集中 B=1 的比例)
```

### 步骤
1. 对每个模型、每个队列，用 held-out 预测分数排序。
2. 取 top 10%，算 EF@10；同时算 EF@5、EF@20。
3. 计算理论上限 `1/prevalence`，并断言 `EF ≤ 上限 + 1e-9`。
4. 删除 Table 2 中手工估值 5.50 / 4.82，替换为计算值。
5. 全文所有 "5.5-fold" 改为新值。

### 产出
`results/revision/ef_recomputed.csv`，列：
`cohort, model, prevalence, ef5, ef10, ef20, upper_bound, pass_assert`

### 验收
- [ ] 每个 EF 都 ≤ 理论上限（脚本内断言）
- [ ] Table 2、Abstract、Results、Discussion 全部同步
- [ ] 回复信里明确写出旧值的来源（earlier analysis round），不狡辩

---

## E5. 唯一数字源 `numbers.json`（枢纽，1 天）

### 目标
消除图/表/正文不一致的根源。

### 做法
写 `code/revision/build_numbers.py`：
1. 读取 `results/` 下所有相关 JSON/CSV。
2. 汇总为一个嵌套字典，键形如：
```json
{
  "table2_headline": {"internal_peds": {"auroc": ..., "mcc": ..., "rho": ..., "ef10": ...}},
  "table3_baselines": {"EpiCENSUS": {"internal": ..., "vrc2": ..., "myimm": ...}},
  "table4_ablations": {...},
  "fig3": {...}, "fig4": {...}, "fig5": {...},
  "text_claims": {"abstract_ef": ..., "p3_vs_scratch_delta": ...}
}
```
3. 写入 `results/revision/numbers.json`，并生成 `numbers.md`（人可读）。

### 强制规则
- 图脚本只能从 `numbers.json` 取数。
- LaTeX 表格由 `code/revision/make_tables.py` 从 `numbers.json` 生成，**禁止手敲**。
- 正文里的数字用 `\newcommand{\valA}{0.8615}` 之类从生成文件 `values.tex` 引入更好；至少要做到提交前全文搜索旧值。

### 验收
- [ ] `numbers.json` 覆盖 Table 2/3/4 与 Fig3/4/5/6 的全部数值
- [ ] `grep` 旧值（0.8608、0.831、0.786、0.629、5.50、4.82、0.8918、0.8673、0.8838、0.827）在 `manuscript/revised/` 中为 0 命中
- [ ] 表与图由同一脚本生成

---

## E6. BepiPred-3.0 方向核查（半天）

### 目标
回应 R2-6。

### 步骤
1. 读取 `data/bp3_residue/*_flat.npy` + `*_lens.npy`，复算每条肽的 BP3 分数（脚本 `code/_bp3_baseline.py`）。
2. 计算 `AUROC(y, score)` 与 `AUROC(y, -score)`。
3. 若 `AUROC(-score) > 0.5 > AUROC(score)`，说明方向反了：
   - 报告两种方向；
   - 明确写出「the score was oriented such that higher values indicate lower propensity」；
   - 在 Table 4 用正确方向的值，并加脚注。
4. 对 MHCFlurry 做同样检查（MyImm 0.5792 vs VRC2 0.4149，差异可疑）。

### 产出
`results/revision/orientation_check.csv`

### 验收
- [ ] BP3 两个方向都报
- [ ] 若反转，Table 4 与正文同步更新
- [ ] 回复信明确说明这是方向问题，不是「任务不匹配」的辩解

---

## E7. MyImm 溯源（**阻断项**，需作者裁决）

见 `docs/08_provenance_and_ethics.md`。技术侧已完成的核查不要重复做：

| 项 | 值 |
|---|---|
| OSF 节点 | `6ht43` |
| 文件 | `dataAndCode/data/MyImmunity/counts_annotated_MyImmunity.csv` |
| 本地路径 | `data/raw/osf_6ht43/63e0291a2781fc06850094f7` |
| 大小 | 60,197,316 B |
| md5 | `c6ec059808878f57cf5fc58f0e460816` |
| 下载 | https://osf.io/download/nwyx6/ |
| 关联论文 | Kelley et al., *Nat Commun* 2023;14:1783, doi 10.1038/s41467-023-37378-z |

**待裁决**：是否保留「infant cohort」与「cross-age-group replication」的表述。

---

## E8. 伦理声明统一（半天）

见 `docs/08_provenance_and_ethics.md`。两条线必须一致：
- Frontiers 声明表
- 正文 §Ethics statement

---

## E9. 图重建（3–4 天）

见 `docs/06_figure_redraw_spec.md`。要点：
- Fig1/Fig2 完全重画（扁平矢量，≥600 dpi）
- Fig3 面板重排 A–J，图注重写
- Fig4/Fig5 数值来自 `numbers.json`
- Fig6–Fig8 字号/线宽/导出分辨率统一

---

## 附：任务依赖图

```
E0 环境
 └─ E1 分组 ──┐
 └─ E2 显著性 ─┤
 └─ E3 校准扫描 ┤
 └─ E4 EF 重算 ─┼─ E5 numbers.json ─┬─ E9 图重建
 └─ E6 方向核查 ┘                   └─ C 写作/回复信
 E7 MyImm 裁决 ──────────────────────┘（阻断 C 的 R2-3）
 E8 伦理统一 ────────────────────────┘
```
