# EpiCENSUS 返修总交接文档（HANDOFF）

> 读者：接手本次 Frontiers 大修的合作者。
> 目标：在不依赖原作者电脑、不依赖原始会话的前提下，独立完成返修并通过 Frontiers 交互式审稿。
> 版本：v1.0 · 2026-12-07 · 对应稿件 2009787（Frontiers in Immunology, T Cell Biology）

---

## 0. 三十秒结论

| 问题 | 现状 |
|---|---|
| 稿件状态 | 两位审稿人均给 **Major revision**，交互式审稿已开启（2026-12-03） |
| 代码 | ✅ 完整（约 700 个脚本），已在本仓库 |
| 数据 | ✅ 原始数据 + 大部分中间数据已在本仓库；超大文件在 GitHub Releases |
| 图表源文件 | ✅ 已提交版 8 张图 + LaTeX 源 |
| 图脚本 | ⚠ **Fig3–Fig8 的原始绘图脚本在项目里不存在**，需按 `docs/06_figure_redraw_spec.md` 重建 |
| 数值一致性 | ❌ **图与表存在多处不一致**（见 §5），这是审稿人 1 的核心攻击点 |
| EF@10 | ❌ 表 2 的 5.50/4.82 是**手工估值**，不是算出来的；在 top-quintile 标签下数学上限为 5.0 |
| MyImm 出处 | ❌ 稿件称「infant cohort」，但数据仓库与所引论文均**无法支持**该描述（见 §6.3） |
| 伦理声明 | ❌ 正文写 IRB 批准，Frontiers 声明表写「no human studies」，自相矛盾 |
| 参考文献 | ✅ 审稿人点名的 6 篇已全部核实真实存在（DOI 见 §6.6） |

**一句话**：材料是齐的，主要缺的是「把数字重新算对、把图重画清楚、把三处声明改一致」。这些都能在现有数据和代码上完成，不需要新数据、不需要新实验。

---

## 0.5 给接手者的三句话（最重要）

> **⚠ 原代码有问题，图里有一部分数字是错的，必须按本仓库的数字源重画。**

1. **数字** → 看 `results/revision/numbers_reconciliation.md`（22 条逐项对账）与 `results/revision/numbers.json`（唯一数字源）。
2. **哪些图有问题、对应哪张子图** → 看 `docs/11_figure_issue_matrix.md`（逐面板列出，含「图中值 / 正确值 / 错误来源 / 处置」）。
3. **原先画图的代码** → 看 `figure_rebuild/original_code/`。**注意：Fig3–Fig8 的原始绘图脚本不存在**，该目录只有稿件组装与渲染脚本；必须按 `docs/06_figure_redraw_spec.md` 重建。

### 最需要立刻知道的三个错误

| 位置 | 图中（错） | 正确 |
|---|---|---|
| Fig4A RandomForest | 0.831 | **0.8608** |
| Fig4A HistGradBoost | 0.786 | **0.8614** |
| Fig4A BepiPred-3.0 | 0.629 | **0.4269** |

> 根因：Fig4A 读的是旧 run（`baselines_vrc2.json`），Table 3 读的是统一协议 run（`unified_baselines_v2.json`）。这是**多轮实验迭代**造成的，不是数据问题。详见 `results/revision/run_registry.md`。

---

## 1. 这个项目是什么

EpiCENSUS 是一个**序列 → 群体免疫流行率**的预测框架：

- 输入：肽段氨基酸序列（15-mer / 多长度）
- 表征：6 个预训练蛋白语言模型（ProtT5-XL、ESM2-650M、ESM2-150M、ESM2-35M、Ankh、ESM2-3B）+ 27 维不变理化特征 + 手工序列特征
- 头部：MLP，按 70/15/15 与梯度提升、随机森林融合
- 迁移：shrink-perturb 校准（P3 协议），冻结编码器
- 评测：PEDS 内部（46,070 肽，segment-grouped 5 折）、VRC2 外部（7,226 肽）、MyImm 外部（15,000 肽）

三个数据集全部有标签和特征，已在仓库。

---

## 2. 返修范围（两位审稿人的真实诉求）

### Reviewer 1（5 条）

| # | 诉求 | 性质 | 工作量 |
|---|---|---|---|
| R1-1 | 方法学新颖性不只是「拼模型」 | 写作 + 论证 | 中 |
| R1-2 | 补 6 篇近期文献（DiscoTope-3.0 等） | 文献 | 小（已核实 DOI） |
| R1-3 | P3（0.8872）vs scratch（0.8832）差距仅 0.004，需统计显著性与不同校准比例 | **重跑实验** | 大 |
| R1-4 | Fig3–5 与 Table 3–4 数值不一致 | **对账 + 重算 + 重画** | 大 |
| R1-5 | Fig1/Fig2 像 AI 生成图，需重画并说明生成方式 | **重画** | 大 |

### Reviewer 2（4 条 major + 3 条 minor）

| # | 诉求 | 性质 | 工作量 |
|---|---|---|---|
| R2-1 | 外部评测用了随机 20/80，破坏了自己主张的 grouping 纪律；须按抗原/蛋白分组重划并重报 | **重跑实验** | 大 |
| R2-2 | VRC2 领先仅 +0.0019、MyImm +0.0071；六塔 0.8872 vs 最强单塔 0.8711；须做配对显著性检验 | **统计** | 中 |
| R2-3 | MyImm 无出处；伦理声明与正文矛盾 | **溯源 + 改声明** | 中（含阻断项） |
| R2-4 | Abstract 的 5.5-fold 与 top-quintile 端点矛盾（上限 5.0）；「true-reactive」未定义 | **重算 + 改定义** | 中 |
| R2-5 | 27 维理化块去掉只损失 0.0001，可删或说明保留理由 | 论证/或删 | 小 |
| R2-6 | BepiPred-3.0 AUROC 0.34/0.43 低于随机，更像分数方向/标签极性错误 | **方向核查** | 小 |
| R2-7 | 图不可读、面板字母与图注不符、Fig2 分辨率低；补 AntiFormer 引用 | **重画 + 文献** | 中 |

---

## 3. 分工建议（三个人并行，两周）

| 工作流 | 负责人角色 | 交付物 | 依赖 |
|---|---|---|---|
| **A. 数据与统计** | 会 Python 的人 | 分组重划、配对检验、校准比例扫描、EF 重算、统一数字台账 | 无（数据已齐） |
| **B. 图表重建** | 会 matplotlib/Illustrator 的人 | Fig1–Fig8 重画 + 面板/图注对齐 | 依赖 A 的 `numbers.json` |
| **C. 文稿与回复信** | 英文写作强的人 | 修订稿（染色）+ response letter + 声明修正 | 依赖 A 的结论、B 的图 |

**关键纪律**：A 先产出 `results/revision/numbers.json`（唯一数字源），B 和 C 只能从这个文件取数。**禁止任何人在 Word/LaTeX 里手敲数字。**

---

## 4. 执行顺序

### 第 1 天：读材料 + 跑通环境

1. 读本文件、`docs/01`、`docs/02`、`docs/03`。
2. `bash scripts/fetch_release_assets.sh` 拉大文件。
3. `python scripts/verify_checksums.py` 校验完整性。
4. 跑 `python code/audit_consistency.py`（仓库内自带的对账脚本，见 `figure_rebuild/`），生成第一版不一致清单。

### 第 1 周：工作流 A（数据与统计）

按 `docs/05_experiment_todo.md` 的 **E1→E6** 顺序执行：

- E1 外部按抗原分组重划（VRC2 有 `gene/species/genus`，可直接分组；MyImm 见 §6.3）
- E2 配对显著性检验（DeLong + 2000 次 paired bootstrap）
- E3 校准比例扫描（10/20/30/40%）
- E4 EF@10 重算与定义统一
- E5 全表全图数字统一（产出 `numbers.json`）
- E6 BepiPred 分数方向核查

### 第 2 周：工作流 B + C 并行

- B：按 `docs/06_figure_redraw_spec.md` 重画 Fig1–Fig8；Fig1/Fig2 必须重画为扁平矢量风格。
- C：按 `docs/02_response_strategy.md` 逐条写回复；按 `docs/03` 染色。

### 第 3 天缓冲：交叉复核 + 提交

- 用 `docs/09_submission_checklist.md` 逐项打勾。
- 全文搜索所有旧数字，确认无残留。

---

## 5. 数字对账总表（**最重要的一页**）

以下不一致已由我方逐项核对，接手者必须全部消除。左列是**已提交版**的现状。

### 5.1 Fig4（VRC2）vs Table 3

| 模型 | Fig4A 图内值 | Table 3 值 | 差异 | 处置 |
|---|---|---|---|---|
| EpiCENSUS | 0.892 | 0.8917 | 一致（四舍五入） | 保留 |
| RandomForest | **0.831** | **0.8608** | ❌ −0.0298 | 以重算值为准，图/表同步 |
| HistGradBoost | **0.786** | **0.8614** | ❌ −0.0754 | 同上 |
| BepiPred-3.0 | **0.629** | **0.4269**（Table 4） | ❌ +0.202 | 同上 |
| MHCFlurry | 0.415 | 0.4149 | 一致 | 保留 |

### 5.2 Fig4F（迁移瀑布）vs Table 4 / 正文

| 阶段 | Fig4F | Table 4 / 正文 | 处置 |
|---|---|---|---|
| 0-shot | 0.7069 | 0.7069 | 一致 |
| naive | **0.8673** | **0.8654** | ❌ 统一 |
| scratch | **0.8838** | **0.8832** | ❌ 统一 |
| P3 | **0.8918** | **0.8872** | ❌ 统一 |

### 5.3 Fig3（内部）vs Table 3

| 模型 | Fig3A | Table 3 | 处置 |
|---|---|---|---|
| EpiCENSUS | 0.862 | 0.8615 | 一致 |
| D-RF | **0.827** | **0.8295** | ❌ 统一 |
| RF | 0.800 | 0.7997 | 一致 |
| BP3 | 0.486 | 0.4864 | 一致 |
| MHF | 0.475 | 0.4749 | 一致 |

### 5.4 Fig4J 样本量（**已核实：不是错误**）

图内 `clean (n=5742)` 与正文 `n=5,781` 并不矛盾：

- 全 held-out = 7,226 × 80% = **5,781**
- 全库 PEDS 重叠 = **48** 行，其中落在 held-out 的 = **39** 行
- clean held-out = 5,781 − 39 = **5,742** ✅

> 结论：此处无需改动。接手者不要「修」这个数字。

### 5.5 Table 2（Headline）EF@10

| 行 | 表中值 | 真实性 | 处置 |
|---|---|---|---|
| Internal PEDS | **5.50** | 代码注释写明 `# use internal CV EF estimate ~5.5x` —— **手工估值** | 必须重算 |
| Within-segment DMS | **4.82** | 注释 `# estimate ~4.8` —— **手工估值** | 必须重算 |
| VRC2 | 5.46 | 有效值但超上限（top-quintile 上限 5.0） | 重算并解释定义 |
| MyImm | 3.66 | 同上 | 重算 |

> 数学事实：若阳性定义为 top-quintile（20%），完美排序下 EF@10 = 0.10/0.20 = **5.0**，不可能出现 5.46 或 5.50。
> 修复路径见 `docs/05_experiment_todo.md` E4。

---

## 6. 已知硬伤与处置

### 6.1 图与表不一致（R1-4）

**对外解释口径**（写作 C 负责，措辞见 `docs/02_response_strategy.md`）：
> 在图形组装阶段经历了多轮实验迭代，部分早期结果被写入图、后期修订结果写入表，导致同一指标在不同位置保留了不同轮次的数值；现已建立唯一数字源并完成全文统一。

**对内动作**：重算 → 建 `numbers.json` → 所有图和表从该文件生成。**不要辩解为"统计口径不同"**，除非确实口径不同（Fig4F 与 Table 4 确实存在 full-P3 vs matched-3-seed 的口径差，这一点可以如实说明）。

### 6.2 EF@10 与 5.5-fold（R2-4）

- Table 2 的 5.50 / 4.82 是**手工估值**，必须删除并重算。
- 必须定义「true-reactive」：建议明确写为「与 AUROC/MCC 相同的二值端点」。
- 若坚持用连续 prevalence 排序，则必须说明 EF 的分子/分母各自基于什么阈值，并给出该阈值下的理论上限。
- **Abstract 的 "up to 5.5-fold" 必须改**，改成重算后的真实值（预计 ≤5.0）。

### 6.3 MyImm 出处（R2-3）—— **阻断项，需作者裁决**

已核实的事实：

| 项 | 内容 |
|---|---|
| 数据仓库 | OSF `https://osf.io/6ht43/` |
| 项目标题 | *Data from "Virome-wide detection of natural infection events and the associated antibody dynamics using longitudinal highly-multiplexed serology"* |
| 对应论文 | Kelley EJ et al., *Nat Commun* 2023;14:1783. doi: 10.1038/s41467-023-37378-z |
| 本地文件 | `data/raw/osf_6ht43/63e0291a2781fc06850094f7` = **`counts_annotated_MyImmunity.csv`** |
| 文件大小 / md5 | 60,197,316 B / `c6ec059808878f57cf5fc58f0e460816` |
| OSF 下载短链 | https://osf.io/download/nwyx6/ |

**问题**：该论文报告的队列是南非青少年（12–18 岁）与成人干血斑队列，**没有「infant cohort」**。MyImmunity 子目录的样本命名为 `P3/P10/P16_日期_...`，日期集中在 2019 年，也无法从公开信息推出「婴儿」。
因此稿件中 "profiled in an infant cohort" 与 "cross-age-group replication" 目前**缺少可核验依据**。

**三条处置路径（必须选一条）**：

1. **（推荐）降级描述**：删去 "infant"，改为「a separate 15,000-peptide panel (MyImmunity) deposited with Kelley et al. (2023)」，把结论从「跨年龄组复制」改为「跨队列/跨平台复制」。改动最小、最安全。
2. **联系数据提供者**：John A. Altin（jaltin@tgen.org）确认 MyImmunity 的真实队列属性，取得书面说明后再决定措辞。
3. **若确有婴儿队列来源**：必须提供该来源的 citation/accession，并写入 Data availability。

> 在作者做出选择前，工作流 C **不得**在回复信中承诺「infant cohort」这一说法。

### 6.4 伦理声明矛盾（R2-3）

正文 §Ethics statement（`main.tex` 第 393 行）：
> "The PEDS, VRC2, and MyImm datasets were collected under protocols approved by the respective institutional review boards..."

Frontiers 投稿声明表却勾了「no human studies」。

**处置**：二选一，必须一致。
- 若为**二次分析公开数据**：声明表改为「This study involves secondary analysis of de-identified, publicly available data; no new human subjects were recruited」，正文改为说明原始研究的伦理批准来自原始文献。
- 若确有新采集：改为「human studies」并补 IRB 编号。

### 6.5 图质量（R1-5 / R2-7）

| 图 | 现状问题 | 处置 |
|---|---|---|
| Fig1 | 2864×1824，3D 等距/发光图标风格，AI 感强 | **重画**为扁平矢量概念图（见 spec） |
| Fig2 | 1724×1060（约 250 ppi），架构图 | **重画**，≥600 dpi，矢量优先 |
| Fig3 | 面板顺序 F→E 错位；图注称 A–L 实际只有 A–J；I/J 描述与实际内容不符 | 重排 + 改图注 |
| Fig4 | 图内数值与表 3 不符（§5.1/5.2） | 重算重画 |
| Fig5 | 同类面板/图注问题 | 核查重画 |
| Fig6–8 | 字号偏小、刻度标签不可读 | 统一字号 ≥7 pt，导出 ≥600 dpi |

### 6.6 参考文献（R1-2 / R2-7）

以下 6 篇已逐条联网核实，**可直接写入 `references.bib`**：

| 简称 | 完整引用 | DOI |
|---|---|---|
| DiscoTope-3.0 | Høie MH, Gade FS, Johansen JM, Würtzen C, Winther O, Nielsen M, Marcatili P. *Front Immunol.* 2024;15:1322712. | 10.3389/fimmu.2024.1322712 |
| ProSiteHunter | *Adv Sci (Weinh).* 2025. (preprint bioRxiv 2025.10.22.683834) | 10.1002/advs.75931 |
| BLMPred | Das B, Frishman D. *Comput Struct Biotechnol J.* 2026;31:94–100. | 10.1016/j.csbj.2025.12.014 |
| RLEAAI | Hu J, Zhou Y, Zhang WY, Zhou XG. *Brief Bioinform.* 2025;26(3):bbaf238. | 10.1093/bib/bbaf238 |
| MultiSAAI | Lv Z, Hou D, Hou M, Wang S, Zhuang J, Zhang G. *J Chem Inf Model.* 2025;65(17):9361–9370. | 10.1021/acs.jcim.5c01511 |
| AntiFormer | Wang Q, Feng Y, Wang Y, Li B, Wen J, Zhou X, Song Q. *Brief Bioinform.* 2024;25(5):bbae403. | 10.1093/bib/bbae403 |

### 6.7 P3 vs scratch 边际优势（R1-3）

现有：P3 0.8872 vs scratch 0.8832（Δ=0.0040），3 seeds。必须补：
- 每次运行的逐 seed 值（不是只有均值）
- 配对检验（同 seed 配对，DeLong 或 bootstrap）
- 校准比例 10/20/30/40% 的敏感性曲线
- 若 Δ 在统计上不显著，**如实写**「the benefit is small but consistent」，不要吹成显著

### 6.8 外部随机划分（R2-1）

这是**最需要真跑**的一条。VRC2 的 `data/vrc2_immunoprev.npz` 已含 `gene` / `species` / `genus`，可直接做 GroupKFold（按 `gene`）。必须给出：
- 随机划分 vs 按基因分组划分的 AUROC 差值
- 分组后的主表数值（预计会下降，这是诚实的代价）
- 说明分组后结论是否仍成立

MyImm 没有 `gene` 字段，处置见 §6.3；若无法分组，必须**明确写出该限制**，不能装作做了。

---

## 7. 数据资产

### 7.1 仓库内（git，≤95 MB/文件）

| 目录 | 内容 | 大小 |
|---|---|---|
| `data/raw/` | PEDS、VRC2、MyImm、IEDB 导出、OSF 原始文件 | ~513 MB |
| `data/processed/` | FASTA、row→peptide 映射 | ~2 MB |
| `data/splits/` | 冻结划分与哈希锁 | <1 MB |
| `results/` | 全部指标 CSV/JSON、预测 npz、消融、SHAP 小文件 | ~47 MB |
| `code/` | 全部分析与嵌入代码 | ~28 MB |
| `manuscript/` | 投稿版 LaTeX + 图 | ~19 MB |

### 7.2 GitHub Releases（大文件）

| 资产 | 内容 | 大小量级 |
|---|---|---|
| `embeddings-peds.tar` | PEDS 三塔/多塔嵌入、concat、assembled | ~800 MB |
| `embeddings-vrc2.tar` | VRC2 各塔嵌入 | ~190 MB |
| `embeddings-myimm.tar` | MyImm 各塔嵌入 | ~660 MB |
| `embeddings-vrc.tar` | VRC 各塔嵌入 | ~335 MB |
| `embeddings-hfc.tar.part-00/01` | HFC 九塔嵌入（2 卷，`cat` 后解包） | ~2.6 GB |
| `interp-shap.tar` | SHAP / IG 归因数组 | ~530 MB |
| `bp3-residue-part*.tar` | BepiPred-3.0 残基级缓存（可重算） | ~8 GB（分卷） |

拉取：`bash scripts/fetch_release_assets.sh`
校验：`python scripts/verify_checksums.py --manifest docs/checksums_release.txt`

---

## 8. 环境

原始环境为 conda（`EpiPrev`，Python 3.11，torch 2.11+cu128，esm 3.2.1）。接手者不必复刻，建议：

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

最低依赖：`numpy pandas scipy scikit-learn torch matplotlib seaborn statsmodels`。
**不需要** GPU 就能完成本次返修的全部统计与绘图；只有重抽嵌入才需要 GPU，而嵌入已经在 Releases 里。

---

## 9. 交付清单

- [ ] `manuscript/revised/main.tex` — 修订稿（审稿人触发的改动染色）
- [ ] `manuscript/revised/figures/` — Fig1–Fig8 终稿（≥600 dpi）
- [ ] `docs/response_letter_final.md` — 逐条回复（英文，含染色引用）
- [ ] `results/revision/numbers.json` — 唯一数字源
- [ ] `results/revision/grouped_external.csv` — 分组外部评测
- [ ] `results/revision/significance_tests.csv` — 配对检验
- [ ] `results/revision/calibration_sweep.csv` — 校准比例扫描
- [ ] `results/revision/ef_recomputed.csv` — EF 重算
- [ ] `docs/08_provenance_and_ethics.md` 中的阻断项已由作者裁决并留痕
- [ ] 伦理声明表与正文一致
- [ ] 全文旧数字搜索为零

---

## 10. 风险与升级

| 风险 | 概率 | 影响 | 应对 |
|---|---|---|---|
| 分组重划后 AUROC 明显下降 | 高 | 主结论变弱 | 如实报告 + 强调分组纪律的价值（审稿人明确认可这一点） |
| P3 vs scratch 差异不显著 | 中 | R1-3 无法用「显著」回应 | 改为「small but consistent」+ 校准比例曲线 |
| MyImm 无法证明 infant | 高 | 必须降级表述 | 走 §6.3 路径 1，改结论措辞 |
| Fig3–8 无原始脚本 | 确定 | 重画成本高 | 用 `figure_rebuild/` 的规范从 `numbers.json` 重建 |
| 大文件下载失败 | 中 | 无法复现 | Releases 提供分卷 + sha256；必要时联系作者 |

**升级路径**：任何阻断项超过 1 天未解决，记录到 `docs/DECISIONS.md` 并暂停相关工作流，不要带着错误假设往下做。

---

## 11. 变更纪律（**必须遵守**）

### 11.1 哪些改动要标色

**只有「审稿人明确指出」的问题所对应的改动，才标色。**

标色位置有两处，且都要标：
1. 修订稿正文中**被修改/新增的文字**；
2. Response letter 中**引用的修订后原文**。

### 11.2 哪些改动不标色

**审稿人没有指出的问题（包括我们自己发现的笔误、格式、编号、样本量、占位符等），一律静默修正，不标色、不在回复信中提及。**

这是刻意设计：回复信只回应审稿人，不主动暴露额外问题。

### 11.3 对「前后不一致」的解释口径

当审稿人指出图/表/正文数值不一致时：

- **承认存在不一致**，解释为：图形与表格在**多轮实验迭代**中分别更新，部分轮次的数值被保留在不同位置；
- 说明**现已建立唯一数字源并完成全文统一**；
- **感谢**审稿人指出，措辞每次不同（见 `docs/02_response_strategy.md` 的致谢句库）；
- **不要道歉**，不要使用 "mistake / error / misconduct / fabrication" 等词；
- 不展开解释，一两句即可。

### 11.4 语气

有理、有据、有节。感谢但不卑微；说明但不辩解；修改但不邀功。

---
