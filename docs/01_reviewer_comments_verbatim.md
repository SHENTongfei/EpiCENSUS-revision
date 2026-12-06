# 审稿意见原文（逐字转录）

> 来源：Frontiers 交互式审稿论坛，2026-12-02 / 2026-12-03。
> 转录原则：保留原始编号、原始措辞、原始拼写。**不要改写审稿人原话**，回复信引用时必须逐字一致。

---

## 稿件信息

- **Title:** EpiCENSUS: Explainable Protein Language Model Fusion for Population-Level Antibody-Epitope Landscapes and Cross-Platform Immunoprevalence Prediction
- **Manuscript ID:** 2009787
- **Journal:** Frontiers in Immunology — T Cell Biology
- **Article type:** Original Research
- **Received:** 25 Sep 2026
- **Editor:** Guilherme Curty Lechuga
- **Authors:** SHEN Tongfei, Hengjia Zhang, Zi'ao Pan, Yaoqi Liu, Leyang Li, Xiaohui Wang\*, Chengzhi Cui\*, Tianchi Lu\*
- **Keywords:** deep mutational scanning, epitope prediction, Explainable artificial intelligence, phage immunoprecipitation, protein language model, seroprevalence, VirScan

---

## Reviewer 1 — 03 Dec 2026 00:58

**Initial recommendation: Major revision is required**

### Q1

> This manuscript presents EpiCENSUS, a computational framework that integrates multiple pretrained protein language models for population-level antibody immunoprevalence prediction. The topic is interesting and potentially relevant to epitope prioritization. However, several issues should be addressed before the manuscript can be considered for publication.

**1.**
> The methodological novelty of EpiCENSUS is not sufficiently clear. The proposed framework mainly combines existing protein language models and conventional machine learning algorithms. The authors should better highlight the methodological innovations beyond model integration.

**2.**
> The Introduction lacks sufficient discussion of recent advances in protein language model-based epitope prediction and antibody-antigen interaction prediction. The authors are encouraged to discuss relevant studies, such as DiscoTope-3.0, ProSiteHunter, BLMPred, RLEAAI, and MultiSAAI, to better highlight the differences and advances of the proposed method over existing approaches.

**3.**
> The improvement of the P3 transfer learning strategy over training from scratch is relatively marginal (AUROC: 0.8872 versus 0.8832). Statistical significance and performance under different calibration ratios should be investigated.

**4.**
> Several numerical results in Figures 3-5 are inconsistent with those reported in Tables 3-4. For example, the Random Forest AUROC in Figure 4A is 0.831, whereas Table 3 reports 0.8608. The authors should carefully check all numerical results, figure captions, and panel labels.

**5.**
> Figures 1 and 2 exhibit noticeable characteristics commonly associated with AI-generated illustrations. Both figures are overly complicated and contain redundant information. The authors are advised to redraw them in a clear and professional scientific style. The authors should also clarify how these figures were produced and ensure that the generative AI disclosure is accurate.

### Q2 Check List

| 项 | 回答 |
|---|---|
| a. Is the quality of the figures and tables satisfactory? | **No** |
| b. Does the reference list cover the relevant literature adequately and in an unbiased manner? | **No** |
| c. Are the statistical methods valid and correctly applied? | **Yes** |
| d. Is a statistician required to evaluate this study? | **Yes** |
| e. Are the methods sufficiently documented to allow replication studies? | **Yes** |

### Q7 Declaration of AI use

> No

---

## Reviewer 2 — 02 Dec 2026 19:11

**Initial recommendation: Major revision is required**

### Q1

> This manuscript introduces EpiCENSUS, a framework that predicts cohort-level peptide immunoprevalence from sequence by concatenating mean-pooled embeddings from six pretrained protein language models with physicochemical and Dolphyn-style handcrafted features, passing them through an MLP head blended 70/15/15 with gradient boosting and a random forest, and transferring to new cohorts through a shrink-perturb calibration protocol. It is evaluated with segment-grouped cross-validation on 46,070 alanine-scan peptides from PEDS and transferred to VRC2 and MyImm, with ablations over encoders, features and transfer protocol, and integrated-gradients and SHAP attribution analyses. The framing of immunoprevalence as a distinct label from intrinsic epitope propensity is correct and well argued, the segment-grouped protocol is the right call, and quantifying the leakage gap explicitly (0.9863 row-wise versus 0.8250 grouped) is exactly the kind of reporting this literature needs.

### Major comments

**M1.**
> The external evaluation abandons the grouping discipline the paper itself establishes as essential, using a random 20%/80% calibration/held-out split within each target cohort; VirScan-type libraries tile antigens with deliberately overlapping peptides, so near-duplicate tiles from the same protein can fall on both sides of that split - precisely the leakage shown internally to inflate AUROC by 0.16 - and the external splits should be grouped by source antigen or protein and re-reported.

**M2.**
> The advantage is slight where the paper claims it matters most: on VRC2 EpiCENSUS leads the embedding-fed gradient-boosting baseline by 0.0019 AUROC and on MyImm by 0.0071 (Table 3), while Table 6 shows the single strongest tower reaching 0.8711 against 0.8872 for all six, so paired significance tests on the held-out sets are needed, and the justification for six encoders including ESM2-3B over ESM2-650M alone should be made explicitly in terms of that margin.

**M3.**
> MyImm carries the cross-age-group replication claim but has no provenance - no citation, accession or source study, with Section 5 stating only that its provenance "will be released with the code" - and the Frontiers ethics statement declares that no human studies are presented while Section 5 states that all three cohorts were collected under IRB-approved protocols; both points need resolving before the external claims can be assessed.

**M4.**
> The abstract's headline enrichment of 5.5-fold cannot be reconciled with the stated endpoint, since a top-quintile binary label caps EF@10 at 5.0 under perfect ranking, and although the Methods note that EF is computed on the continuous prevalence ranking, the "true-reactive" set in the denominator is never defined, so this quantity needs an explicit definition and recomputation against the endpoint used for AUROC and MCC.

### Minor comments

**m1.**
> The 27-dimensional invariant physicochemical block receives a dedicated low-shift selection procedure in Section 2.3, yet removing it entirely costs 0.0001 AUROC and retaining all 30 features costs 0.0005 (Table 6), so both the block and its selection step could be dropped to simplify the pipeline, or their retention justified on other grounds.

**m2.**
> BepiPred-3.0 reaches 0.3440 AUROC on MyImm and 0.4269 on VRC2, which is meaningfully below chance rather than uninformative and more often indicates a score-orientation or label-polarity problem than a target mismatch, so the two paragraphs of task-mismatch rationalization would be more convincing alongside a direction check; relatedly, "two serological platforms" overstates the contrast, since VirScan is itself a PhIP-seq assay and both PEDS and VRC2 are attributed to Xu et al. (2015).

**m3.**
> The multi-panel figures are not readable at page size and their labelling does not match the captions - in Figure 3 the caption describes twelve panels (A-L) while only ten (A-J) appear, panel E sits to the right of panel F, the panels captioned as I (prevalence by decile) and J (ECDF) are absent, and several axis tick labels, the EF = 1 reference line and the lollipop annotations are at or below the limit of legibility; the schematic figures are also supplied at lower resolution (Figure 2 at roughly 250 ppi) than the data figures, so the full set should be rechecked for panel-caption correspondence, font size and export resolution.

**m4.**
> The related work covers epitope and presentation predictors but not language-model approaches to antibody-antigen recognition more broadly, and a reference such as Wang et al., "AntiFormer: graph enhanced large language model for binding affinity prediction" (Briefings in Bioinformatics), would situate the encoder-fusion design.

### Q2 Check List

| 项 | 回答 |
|---|---|
| a. Is the quality of the figures and tables satisfactory? | **No** |
| b. Does the reference list cover the relevant literature adequately and in an unbiased manner? | **Yes** |
| c. Are the statistical methods valid and correctly applied? | **Yes** |
| d. Is a statistician required to evaluate this study? | **Yes** |
| e. Are the methods sufficiently documented to allow replication studies? | **Yes** |

### Q7 Declaration of AI use

> No

---

## 面子分（两位审稿人明确认可的部分，回复信开头可以呼应）

- 把「immunoprevalence」与「intrinsic epitope propensity」区分为不同标签，论证正确且充分。
- segment-grouped 协议是正确选择。
- 显式量化泄漏差距（0.9863 row-wise vs 0.8250 grouped）正是该领域需要的报告方式。
- 统计方法有效、方法记录足以复现。

> 写作提示：回复信开头可以简短承认这些肯定，但不要过度自夸；重点放在逐条回应上。
