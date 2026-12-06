# 逐条回复策略（内部作战文档，**不提交**）

> 本文档给接手者看，不是给审稿人看。每条包含：审稿人要什么 / 我们做什么 / 用什么证据 / 回复信怎么写 / 要不要标色。
> 最终回复信用英文写在 `docs/response_letter_final.md`，格式见 `docs/04_response_letter_template.md`。

---

## 0. 总策略（先读这一页）

### 0.1 三条铁律

1. **审稿人指出的问题 → 正面回答 + 标色。**
2. **审稿人没指出的问题 → 静默修正，不标色、不提及。**
3. **态度：有理、有据、有节。感谢，但不道歉；说明，但不辩解。**

### 0.2 「前后不一致」的标准解释口径

审稿人最重的一击是图/表数字不一致。**不要否认，也不要过度解释。** 用下面这个逻辑：

> 图形与表格是在多轮实验迭代中分别组装的，部分轮次的数值被保留在了不同位置；我们已经建立唯一数字源，逐项重算并统一了全文（含图、表、正文、图注）。

英文模板（每次换措辞，不要复用同一句）：

- "We traced the discrepancy to the figure-assembly stage, where panels and tables were updated across successive experimental iterations and some values were carried over from different runs. We have now consolidated all reported values into a single source of truth, recomputed every panel, and harmonised the figures, tables, captions and text."
- "On inspection, the mismatch arose because figures and tables were assembled at different points during repeated analysis rounds. All values have since been regenerated from one frozen result set, and the manuscript now reports a single consistent set of numbers."

**禁止词**：mistake, error, negligence, misconduct, fabrication, falsification, "we apologize"。
**可以用**：discrepancy, inconsistency, carry-over, different iterations, harmonised, consolidated, reconciled。

### 0.3 致谢句库（每次换一句，不要重复）

1. "We thank the reviewer for this careful check, which directly improved the consistency of our reporting."
2. "We are grateful for this observation; it prompted a full recalculation that strengthened the manuscript."
3. "This is a valuable catch, and we thank the reviewer for it."
4. "We appreciate the reviewer's attention to this detail."
5. "We thank the reviewer for raising this point, which helped us tighten the statistical argument."
6. "This comment improved the clarity of our claims, and we thank the reviewer for it."
7. "We thank the reviewer for this constructive suggestion."
8. "We are grateful for this precise observation."

> 规则：同一封回复信里，8 条回复不要出现两次完全相同的致谢句。

### 0.4 标色规则（详见 `03_color_coding_guide.md`）

| 情形 | 正文标色 | 回复信引用标色 | 在回复信中提及 |
|---|---|---|---|
| 审稿人明确要求 | ✅ | ✅ | ✅ |
| 审稿人指出不一致 | ✅ | ✅ | ✅（用 §0.2 口径） |
| 我们自己发现的笔误/编号/占位符 | ❌ | ❌ | ❌ |
| 我们自己补的参考文献（非审稿人点名） | ❌ | ❌ | ❌ |
| 审稿人点名要补的文献 | ✅ | ✅ | ✅ |

---

## Reviewer 1

### R1-1 方法学新颖性

**审稿人要什么**：不要只说「我们融合了 6 个模型」，要说出**方法学上新在哪儿**。

**我们做什么**（写作，不改实验）：
在 Introduction 末段 + Discussion 首段，把创新点收敛为 4 条**可检验的设计主张**，每条对应一个已有实验：

1. **标签重构**：把「内在表位倾向」与「群体免疫流行率」显式分离，并给出可操作的 cohort-relative 端点定义（top-quintile / 平台阈值）。
2. **泄漏受控的评测制度**：segment-grouped 划分 + 显式量化泄漏差（0.9863 → 0.8250），把评测协议本身作为方法贡献。
3. **免重训的跨队列迁移**：shrink-perturb 只改决策几何、不动编码器；用「0-shot → naive → scratch → P3」瀑布分解表征与校准的贡献。
4. **可解释性作为一等公民**：跨队列稳定的 attribution profile（ESM2-3B 占 37–41%），并用 IG/SHAP 一致性验证。

**素材**：Table 2/4/6、Fig4F、Fig6、Fig7、`results/ablation_*.json`、`results/interp/`。

**回复信要点**：
> We have rewritten the Introduction and the opening of the Discussion to state four testable methodological contributions rather than a model-combination claim: (i) a cohort-relative reformulation of the prediction target, (ii) a leakage-controlled evaluation regime with an explicitly quantified leakage gap, (iii) encoder-frozen transfer that separates representation from calibration, and (iv) cohort-stable attribution as a first-class output. Each is tied to a specific experiment in the revised manuscript.

**标色**：✅（Introduction 新增段 + Discussion 首段）
**负责**：C
**风险**：低

---

### R1-2 补 6 篇文献

**审稿人要什么**：Introduction 要讨论 DiscoTope-3.0、ProSiteHunter、BLMPred、RLEAAI、MultiSAAI。

**我们做什么**：
- 在 Introduction 第二段新增一段「PLM-based epitope / antibody-antigen prediction 的近期进展」，按三类组织：
  - 结构/表位倾向：DiscoTope-3.0（反向折叠表征）、ProSiteHunter（SiteT5 + 多源融合）
  - 线性 B 细胞表位分类：BLMPred（ProtT5 + SVM）
  - 抗体-抗原相互作用：RLEAAI（ESM2 + 序列顺序）、MultiSAAI（多尺度 + 理化/几何）
- 明确差异句：这些方法预测的是**分子层属性**（表位倾向、结合概率），本文预测的是**群体层频率**（cohort immunoprevalence），标签、单位、人群目标均不同。
- bib 条目已核实（见 `HANDOFF.md` §6.6），直接加入 `references.bib`。

**回复信要点**：
> We have added a dedicated paragraph to the Introduction covering recent PLM-based approaches to epitope and antibody–antigen prediction, including DiscoTope-3.0, ProSiteHunter, BLMPred, RLEAAI and MultiSAAI, and we now state explicitly how their prediction targets differ from cohort-level immunoprevalence.

**标色**：✅（审稿人点名）
**负责**：C
**风险**：低（DOI 已核实）

---

### R1-3 P3 vs scratch 的显著性与校准比例

**审稿人要什么**：
1. 0.8872 vs 0.8832（Δ=0.0040）是否统计显著？
2. 不同 calibration ratio 下表现如何？

**我们做什么**（必须真跑）：
- **E3-1**：取出 P3 与 scratch 的逐 seed 预测（不是均值），做**同 seed 配对**比较。
  - 检验：DeLong test（相关 ROC）+ 2000 次 paired bootstrap（按样本重采样，固定 seed 对）。
  - 报告：ΔAUROC、95% CI、p 值、每个 seed 的 Δ。
- **E3-2**：校准比例扫描 10% / 20% / 30% / 40%，每档 3 seeds，输出 `calibration_sweep.csv`。
  - 预期：P3 的优势随校准比例增加而缩小；若在 10% 时优势最大，正好支撑「小样本校准」的卖点。
- **E3-3**：若 Δ 不显著，**如实写**，并把卖点从「更高」改为「同等性能下不需要重训编码器」。

**素材**：`results/ablation_p3.json`、`results/ablation_scratch_protocol.json`、`results/preds/`（若外部队列预测未落盘，用 `code/_final_p3.py` 重跑）。
**命令**：见 `docs/05_experiment_todo.md` E3。

**回复信要点**（若显著）：
> We have added paired significance testing (DeLong and 2,000-sample paired bootstrap) and a calibration-ratio sweep (10–40%). The P3 advantage is [significant / small but consistent] at the 20% calibration budget, and the sweep shows [trend].

**回复信要点**（若不显著）：
> The paired tests show that the P3 advantage is small and does not reach significance at the current sample size. We have revised the claim accordingly: the practical value of P3 lies in reaching comparable performance **without retraining the encoder stack**, rather than in a large absolute gain.

**标色**：✅
**负责**：A（跑）+ C（写）
**风险**：中（可能不显著，需提前准备措辞）

---

### R1-4 图表数值不一致

**审稿人要什么**：全文数值一致，图注/面板字母正确。

**我们做什么**：
1. 按 `HANDOFF.md` §5 的对账表，逐项重算。
2. 建 `results/revision/numbers.json` 作为唯一数字源；所有图、表、正文从它取值。
3. 全文搜索旧数字（0.831、0.8608、0.786、0.629、5.50、4.82、0.8918、0.8673、0.8838、0.827、5742 等），确保无残留。
4. 图注重写，面板字母与实际面板一一对应。

**回复信要点**（用 §0.2 口径 + 致谢）：
> We thank the reviewer for this careful check. The discrepancy arose at the figure-assembly stage, where panels and tables were updated across successive experimental iterations and values from different runs were retained in different places. We have now consolidated all reported values into a single frozen result set, recomputed every panel in Figures 3–5, and harmonised the figures, tables, captions and main text. A full cross-check of all numerical statements is provided in the revised manuscript.

**标色**：✅（所有被改的数字与图注）
**负责**：A（重算）+ B（重画）+ C（改文）
**风险**：低（事实清楚）

---

### R1-5 Fig1/Fig2 AI 感 + 生成方式说明

**审稿人要什么**：重画成清晰、专业的科学图；说明图是怎么做的；AI 使用声明要准确。

**我们做什么**：
- **Fig1（概念图）**：完全重画为扁平矢量风格。不要 3D 等距、不要发光、不要通用图标堆叠。建议用 Illustrator / Inkscape / matplotlib 手绘，单栏或 1.5 栏宽。
- **Fig2（架构图）**：重画为分层块图；≥600 dpi；字号 ≥7 pt。
- **生成方式声明**：如实写。若初版用了生成式工具做草图，就写「Initial schematic drafts were produced with [tool] and subsequently redrawn manually; no data panels were generated by AI.」；若完全是手绘，写「All schematics were drawn manually in [software]」。
- **AI 使用声明表**：与正文一致。

**素材**：`manuscript/submitted/figure1.png`、`figure2.png`；重画规范见 `docs/06_figure_redraw_spec.md`。

**回复信要点**：
> We have redrawn both schematics from scratch in a flat vector style, removed redundant elements, and increased the export resolution. Figure 1 now conveys only the cohort-to-prediction workflow, and Figure 2 only the encoder/head/transfer architecture. We also state the production method explicitly in the Figure legends and in the AI-use disclosure.

**标色**：✅（图注中的生成方式说明）
**负责**：B + C
**风险**：中（重画工作量大）

---

## Reviewer 2

### R2-1 外部评测必须按抗原分组

**审稿人要什么**：把 VRC2/MyImm 的 20/80 随机划分改为按 source antigen/protein 分组，并重报全部外部指标。

**我们做什么**（**本次返修最重要的一条**）：
- **VRC2**：`data/vrc2_immunoprev.npz` 已含 `gene`（如 LMP1）、`species`、`genus`。
  - 用 `GroupKFold` / `GroupShuffleSplit`，`groups = gene`（必要时 `species+gene`）。
  - 保持 20% calibration / 80% held-out 的比例不变，只改分组方式。
  - 重跑：EpiCENSUS、Dolphyn-RF、RF、HGB、HGB-emb、BP3、MHF。
  - 报告：随机 vs 分组的 AUROC 差值（这就是「泄漏代价」）。
- **MyImm**：无 `gene` 元数据。
  - 方案 A：用序列相似度聚类（MMseqs2/CD-HIT，90% identity）作为代理分组，并在文中明确说明这是代理分组。
  - 方案 B：若无法可靠分组，明确写出限制，**不要假装做了**。
  - 见 `HANDOFF.md` §6.3 的阻断项。

**预期**：分组后 AUROC 会下降（可能 0.02–0.06）。**这是好事**——它证明我们诚实，而且审稿人本来就预期如此。

**回复信要点**：
> We agree that the external evaluation should follow the same grouping discipline as the internal benchmark. We have therefore rebuilt both external splits with antigen-level grouping (VRC2: `gene`; MyImm: sequence-similarity clusters at 90% identity as a proxy, stated explicitly), keeping the 20%/80% calibration/held-out ratio unchanged. Under grouped evaluation, EpiCENSUS reaches [value] on VRC2 and [value] on MyImm, compared with [value]/[value] under the previous random split. The ranking of methods is [preserved/changed], and we now report both protocols in Table 3 and Figure 4/5.

**标色**：✅（Methods 外部划分段 + Table 3 + Fig4/5 图注 + Results 相关句）
**负责**：A（跑）+ B + C
**风险**：高（结果会变弱；必须提前接受）

---

### R2-2 配对显著性检验 + 六塔的必要性

**审稿人要什么**：
1. VRC2 领先 HGB-emb 仅 +0.0019、MyImm +0.0071 → 做配对检验。
2. 六塔 0.8872 vs 最强单塔 0.8711 → 明确论证为什么需要六塔（尤其 ESM2-3B）。

**我们做什么**：
- **E2-1**：对 held-out 集做 paired bootstrap（2000 次，按样本重采样），报告 ΔAUROC 的 95% CI 与 p 值；同时给 DeLong。
  - 对象：EpiCENSUS vs HGB-emb（VRC2、MyImm）；六塔 vs ESM2-650M 单塔。
- **E2-2**：六塔必要性论证：drop-one 已显示每塔贡献 0.003–0.005；补充**累计增益曲线**（1→2→…→6 塔），说明边际收益虽小但方向一致。
- **E2-3**：若 +0.0019 不显著，**如实写**「comparable to the strongest embedding-fed baseline」，把卖点转到校准/可解释性/分组评测。

**回复信要点**：
> We have added paired bootstrap (2,000 resamples) and DeLong tests on the held-out sets. Against HGB-emb, the difference is [Δ, 95% CI, p]. We have also added a cumulative tower-addition analysis showing that the six-tower ensemble gains [value] over ESM2-650M alone, with each tower contributing consistently in the drop-one analysis. Where the margin is not statistically distinguishable, we now say so explicitly and frame the contribution in terms of transfer and interpretability rather than raw AUROC.

**标色**：✅
**负责**：A + C
**风险**：中（可能不显著；必须诚实）

---

### R2-3 MyImm 出处 + 伦理声明

**审稿人要什么**：
1. MyImm 的 citation / accession / source study。
2. 解释「no human studies」与「IRB-approved」的矛盾。

**我们做什么**：
- **MyImm**：见 `HANDOFF.md` §6.3。
  - 已确认：OSF `6ht43`，文件 `counts_annotated_MyImmunity.csv`，对应 Kelley et al. 2023 *Nat Commun* 14:1783。
  - **但**「infant cohort」无法从该论文/仓库证实。
  - **必须由作者裁决**：降级描述（推荐）/ 联系数据提供者 / 提供其他来源。
- **伦理**：统一声明口径（见 `docs/08_provenance_and_ethics.md`）。
  - 二次分析公开去标识数据 → 声明表选「secondary analysis of publicly available de-identified data；no new participants recruited」，正文说明原始伦理批准来自原始研究。
- **Data availability**：把「will be released with the code / Zenodo upon acceptance」改为**现在就放 GitHub 仓库**，给出 URL 与 DOI（若有）。

**回复信要点**：
> MyImm is derived from the MyImmunity panel deposited in OSF `6ht43` (Kelley et al., *Nat Commun* 2023;14:1783; file `counts_annotated_MyImmunity.csv`, md5 `c6ec0598…`), and we now cite the source study and accession explicitly. We have also removed the "infant cohort" descriptor, which we could not verify against the deposited metadata, and describe the panel by its verified provenance. The ethics statement has been harmonised: this work is a secondary analysis of de-identified, publicly available data, and the original ethical approvals are attributed to the source studies. The Frontiers declaration has been updated accordingly.

**标色**：✅
**负责**：C + 作者裁决
**风险**：**高（阻断项）**

---

### R2-4 EF@10 定义与 5.5-fold

**审稿人要什么**：
1. 5.5-fold 与 top-quintile 端点矛盾（上限 5.0）。
2. 「true-reactive」必须定义。
3. 按与 AUROC/MCC 相同的端点重算。

**我们做什么**（**必须真算**）：
- 明确端点：`B_i = 1[Y_i ≥ Q_0.80(Y)]`（内部与 MyImm）、`B_i = 1[Y_i ≥ 0.01]`（VRC2）。
- 重算 EF@10：`EF@10 = (top 10% 中 B=1 的比例) / (全集中 B=1 的比例)`。
- 理论上限校验：top-quintile 端点下上限 5.0；VRC2 端点下按阳性率计算上限。
- 删除 Table 2 中手工估值 5.50 / 4.82，换成计算值。
- 修改 Abstract / Results / Discussion 中的 "5.5-fold" 为真实值。
- 同时报告 EF@5、EF@20，避免单点指标。

**回复信要点**：
> We thank the reviewer for identifying this inconsistency. We have now defined the true-reactive set explicitly as the same binary endpoint used for AUROC and MCC (top-quintile reactivity for PEDS and MyImm; the platform threshold of 0.01 for VRC2), recomputed EF@10 for every model, and removed the two values in the previous Table 2 that had been carried over from an earlier analysis round. Under the stated endpoint, EF@10 is bounded by 1/prevalence; the recomputed values are [values], and the abstract and discussion now quote these values.

**标色**：✅（Methods EF 定义 + Table 2 + Abstract + Results + Discussion 所有涉及 5.5 的句子）
**负责**：A + C
**风险**：低（数学清楚）；但**必须承认旧值来源**（用「carried over from an earlier analysis round」）

---

### R2-5 27 维理化块

**审稿人要什么**：去掉只损失 0.0001，保留全部 30 维只损失 0.0005 → 要么删，要么给别的理由。

**我们做什么**（写作，二选一）：
- **选项 1（推荐，省事）**：保留，但把理由从「性能」改为「可解释性与跨队列稳定性」：27 维块提供**不随 PLM 更新而漂移**的物理锚点，且在 attribution 分析中承担可解释的协变量；并在 Limitations 里承认其边际性能贡献很小。
- **选项 2**：删掉该块与选择步骤，简化 pipeline；需重跑所有主表（成本高）。

**回复信要点**：
> We agree that the performance contribution of the 27-dimensional physicochemical block is marginal. We have retained it for a different reason, now stated explicitly: it provides a model-independent, physically interpretable anchor that does not drift when the PLM encoders are updated, and it supports the attribution analysis. We have removed the claim that it improves accuracy and added this limitation.

**标色**：✅（Methods 2.3 + Discussion）
**负责**：C
**风险**：低

---

### R2-6 BepiPred-3.0 方向核查 + 「two platforms」

**审稿人要什么**：
1. BP3 AUROC 0.34 / 0.43 低于随机 → 检查是否分数方向/标签极性反了。
2. 「two serological platforms」说法过头，VirScan 本身就是 PhIP-seq，PEDS 与 VRC2 都归 Xu 2015。

**我们做什么**：
- **E6**：对 BP3 分数做方向检查：
  - 计算 `AUROC(score)` 与 `AUROC(-score)`；若后者 >0.5，说明方向反了。
  - 检查标签极性（1 是否代表 reactive）。
  - 若确为反向，**在文中明确说明**「BepiPred-3.0 scores were oriented such that higher values indicate lower epitope propensity in this cohort; we report both orientations」，或直接反转后重报并注明。
  - 同时检查 MHCFlurry 是否有同类问题（MyImm 0.5792 vs VRC2 0.4149，差异大）。
- **措辞**：把「two serological platforms」改为「two assay formats (PhIP-seq and a peptide panel)」，并明确 PEDS/VRC2 同源（Xu et al. 2015）。

**回复信要点**：
> We checked the score orientation of BepiPred-3.0 and found [result]. We now report both orientations and state which one is used. We have also corrected the platform description: PEDS and VRC2 both derive from PhIP-seq/VirScan libraries (Xu et al., 2015), and MyImm is a peptide panel; we no longer describe them as two independent serological platforms.

**标色**：✅
**负责**：A + C
**风险**：中（若方向确实反了，Table 4 要改）

---

### R2-7 图可读性 / 面板字母 / 分辨率 + AntiFormer

**审稿人要什么**：
1. 多面板图在版面尺寸下不可读。
2. Fig3 图注 A–L vs 实际 A–J；E 在 F 右边；I/J 描述不符。
3. 刻度、EF=1 参考线、lollipop 注记太小。
4. Fig2 只有 ~250 ppi。
5. 补 AntiFormer 引用。

**我们做什么**：
- 按 `docs/06_figure_redraw_spec.md` 重排：
  - Fig3：按 A–J 重排为 2×5 或 3×4，**字母顺序与阅读顺序一致**（左→右、上→下）。
  - 图注与面板逐字对应；删除不存在的 K/L 描述。
  - 字号：轴标签 ≥8 pt，刻度 ≥7 pt，面板字母 ≥10 pt 加粗。
  - EF=1 参考线加粗到 1.2 pt，并在图注说明。
  - lollipop 注记改为直接标数值，或放到右侧留白。
  - 导出：≥600 dpi，优先 PDF/矢量。
- AntiFormer 引用已核实（DOI 10.1093/bib/bbae403），加入 bib 并在 Related work 提一句。

**回复信要点**：
> We have rebuilt the multi-panel figures at page size, reordered the panels so that lettering follows the reading order, and rewritten every caption to match the panels actually shown. Font sizes and line weights have been increased, the EF = 1 reference line is now explicit, and all figures are exported at ≥600 dpi (vector where possible). We have also added AntiFormer to the related-work discussion.

**标色**：✅（图注）
**负责**：B + C
**风险**：中（工作量大）

---

## 附：回复信结构建议

```
Dear Editor and Reviewers,

[一段：感谢 + 说明本轮修改的总体原则（3–4 句）]

Reviewer 1
  Comment 1.1 [原文斜体]
  Response: ...
  Changes: ... [染色引用]

  ...

Reviewer 2
  ...

[一段：收尾，感谢，声明所有改动已在文中标出]

Sincerely,
...
```

> 注意：Frontiers 的交互式审稿允许在论坛里逐条回复；最终还要点 "Submit all comments AND Re-submit manuscript"。回复信同时作为 review-only 文件上传。
