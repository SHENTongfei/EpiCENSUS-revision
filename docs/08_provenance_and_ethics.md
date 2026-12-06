# 数据溯源与伦理声明（R2-3 专用）

> 这一条是**阻断项**：在作者裁决前，回复信不能承诺「infant cohort」，也不能在伦理声明上二选一地随意勾选。

---

## 1. MyImm 溯源：已核实的事实

| 项 | 内容 |
|---|---|
| 数据仓库 | OSF `https://osf.io/6ht43/` |
| 仓库标题 | *Data from "Virome-wide detection of natural infection events and the associated antibody dynamics using longitudinal highly-multiplexed serology"* |
| 版权/贡献者 | J.A. Altin; J.T. Ladner; E.J. Kelley (2023) |
| 对应论文 | Kelley EJ, Henson SN, Rahee F, et al. *Nat Commun.* 2023;14:1783. **doi: 10.1038/s41467-023-37378-z**；PMID 36997517；PMCID PMC10062260 |
| 目录 | `dataAndCode/data/MyImmunity/` |
| 使用的文件 | **`counts_annotated_MyImmunity.csv`** |
| 本地路径 | `data/raw/osf_6ht43/63e0291a2781fc06850094f7` |
| 大小 | 60,197,316 B |
| md5 | `c6ec059808878f57cf5fc58f0e460816` |
| OSF 短链 | https://osf.io/download/nwyx6/ |
| 同目录其他文件 | `scores_MyImmunity.csv`（107,396,589 B, md5 `6f1513cec86b0cbf11afeae04ff5dd0a`）；`PV1_annot_tax.csv`（46,903,488 B, md5 `7f2f3edf8372e4e755525f9714c689cc`） |
| 文件结构 | 71 列：`library_member, peptide, annotation` + 68 个样本列（命名如 `P16_8.6.19_P5.1A_expt8`，日期集中在 2019） |
| 我们的派生 | `myimm_sub15k.npz`：随机抽 15,000 条（seed 42），`Y = fraction of samples with count > 0` |

---

## 2. 核心矛盾

稿件当前写法（`main.tex` 第 88 行附近）：

> "MyImm comprises 15,000 peptides profiled in an **infant cohort**. Given transplacental maternal IgG transfer, infant reactivity partly reflects maternally derived serology; we therefore interpret MyImm as a **cross-age-group**, cross-cohort test..."

**但**：

1. Kelley et al. 2023 报告的队列是：
   - 南非青少年（12–18 岁，Adolescent Cohort Study，2006–2008）
   - 成人干血斑队列
   - **没有婴儿队列**。
2. OSF 的 MyImmunity 目录没有 README / 数据字典说明队列年龄。
3. 样本命名（P3/P10/P16 + 2019 年日期）无法推出「infant」。

**结论**：「infant cohort」与「cross-age-group replication」目前**没有可核验依据**。审稿人 2 的质疑成立。

---

## 3. 三条处置路径（作者必须选一条）

### 路径 1（推荐）：降级描述，改结论

- 删除 "infant" 与 "cross-age-group" 措辞。
- 改为：
  > "MyImm is a 15,000-peptide panel derived from the MyImmunity dataset deposited with Kelley et al. (2023). It provides a **separate cohort and a different assay format**, and we use it as an external replication of the calibration protocol rather than as a cross-age-group test."
- 影响：Discussion 中关于「母传抗体」的段落要删；摘要/结论中「cross-age-group」要改。
- **优点**：完全可核验，改动可控，不依赖外部回复。

### 路径 2：联系数据提供者确认

- 联系人：John A. Altin（`jaltin@tgen.org`，TGen）。
- 问题：
  > "Could you confirm the cohort characteristics (age range, recruitment site, IRB approval number) for the `MyImmunity` samples in OSF 6ht43? We are revising a manuscript that uses the `counts_annotated_MyImmunity.csv` file and need to describe the cohort accurately."
- 若回复确认是婴儿队列 → 保留原描述，并把回复作为 provenance 证据（写入 Data availability 或补充材料）。
- **风险**：等待时间不确定。

### 路径 3：提供其他来源

- 若确有另一个婴儿队列数据集被误标为 MyImmunity → 提供 citation/accession，并替换数据。
- **不推荐**：成本最高，且需要重新跑全部 MyImm 结果。

---

## 4. 无论选哪条，都必须做的三件事

### 4.1 补 citation 与 accession

Methods 队列段 + Data availability 都要写：

> "MyImm was derived from the MyImmunity panel deposited in OSF (https://osf.io/6ht43/), accompanying Kelley et al. (2023) (*Nat Commun* 14:1783; doi:10.1038/s41467-023-37378-z). The file used is `counts_annotated_MyImmunity.csv` (md5 c6ec059808878f57cf5fc58f0e460816)."

### 4.2 Data availability 改写

**现状**（`main.tex` 第 396 行）：

> "All per-sample prediction files, result files, and source scripts that regenerate every figure and headline number will be deposited in a public repository (Zenodo) upon acceptance. ... VRC2 and MyImm processed peptide panels and their provenance will be released with the code."

**问题**：
- "upon acceptance" = 现在没有；
- "will be released with the code" = 审稿人无法核验。

**改为**：

> "All code, processed peptide panels, per-sample predictions, result files and scripts that regenerate every figure and headline number are available at [GitHub URL] (release v1.0-revision). The PEDS dataset is available from the original publication (Larman et al., 2011; Xu et al., 2015). VRC2 was derived from the VirScan library described by Xu et al. (2015). MyImm was derived from the MyImmunity panel deposited in OSF (https://osf.io/6ht43/), accompanying Kelley et al. (2023) (*Nat Commun* 14:1783)."

### 4.3 图注/正文同步

- Fig5 图注中的 "infant cohort" 同步处理。
- Results 中 "Replication in an independent infant cohort" 这个小标题要改（若走路径 1）。

---

## 5. 伦理声明统一

### 5.1 现状矛盾

**正文**（`main.tex` 第 393 行）：

> "The PEDS, VRC2, and MyImm datasets were collected under protocols approved by the respective institutional review boards of the original studies, with written informed consent from all adult participants and from parents or guardians of infant participants. All data were analyzed de-identified."

**Frontiers 声明表**：勾了「no human studies are presented」。

两者直接冲突。

### 5.2 正确口径（二选一）

#### 选项 A：二次分析公开去标识数据（**最可能适用**）

Frontiers 声明表：
> "This study is a secondary analysis of publicly available, de-identified datasets. No new human participants were recruited, and no new human samples were collected."

正文：
> "This study is a secondary analysis of de-identified data that were previously collected and publicly deposited by the original studies. Ethical approval and informed consent for the original data collection were obtained by the respective original studies (PEDS: Larman et al., 2011 / Xu et al., 2015; VRC2: Xu et al., 2015; MyImm: Kelley et al., 2023). No new human subjects were involved in the present work."

> ⚠ 注意：如果正文提到 "parents or guardians of infant participants"，而婴儿队列无法证实，这句话必须删或改。

#### 选项 B：确有新采集

- 声明表选 "human studies"。
- 补 IRB 名称与批准号。
- **仅当确实有新样本时使用。**

### 5.3 与 Frontiers 系统的关系

- 声明表在投稿系统里单独填，**改了正文不等于改了声明表**。
- 提交修订版时要重新检查声明页每一项。
- 回复信里要明确说「the Frontiers ethics declaration has been updated to match the manuscript」。

---

## 6. 回复信措辞（英文，按路径 1）

> **Comment 2.3**
>
> **Response.** We thank the reviewer for identifying this gap. MyImm is derived from the `MyImmunity` panel deposited in OSF `6ht43`, which accompanies Kelley et al. (*Nat Commun* 2023;14:1783; doi:10.1038/s41467-023-37378-z). We now cite the source study and accession explicitly and give the exact file and checksum used. On re-checking the deposited metadata, we could not verify the earlier "infant cohort" descriptor; we have therefore removed it and now describe MyImm as a separate cohort profiled with a different assay format, used as an external replication of the calibration protocol rather than as a cross-age-group test. We have also harmonised the ethics statement: this work is a secondary analysis of de-identified, publicly available data, the original ethical approvals are attributed to the source studies, and the Frontiers declaration has been updated to state that no new human participants were involved.

**Revised text（标蓝）**：
- Methods 队列段（MyImm 描述）
- Ethics statement 整段
- Data availability 整段
- Fig5 图注
- Results 小标题（若改了）

---

## 7. 待作者确认清单

- [ ] 选路径 1 / 2 / 3
- [ ] 若选 2，是否已发出邮件、是否收到回复
- [ ] 伦理声明选 A 还是 B
- [ ] 若选 B，IRB 名称与编号
- [ ] GitHub 仓库公开 URL 是否已确定（本仓库）
- [ ] 是否有 Zenodo DOI（若打算同时存 Zenodo）
