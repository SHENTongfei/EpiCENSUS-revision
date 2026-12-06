# Response Letter — TEMPLATE (fill in, do not submit as-is)

> **使用方法**
> 1. 复制本文件为 `docs/response_letter_final.md`。
> 2. 把所有 `[[ ... ]]` 占位符替换为真实内容。
> 3. 蓝色文本用 `<span style="color:#1F4E9C">...</span>` 包住；这是**唯一**需要上色的部分。
> 4. 提交前删掉本段说明和所有 `<!-- -->` 注释。
> 5. 若提交 Word/PDF：把蓝色引用原样保留为蓝色字体，并在文首加图例。

---

**Manuscript ID:** 2009787
**Title:** EpiCENSUS: Explainable Protein Language Model Fusion for Population-Level Antibody-Epitope Landscapes and Cross-Platform Immunoprevalence Prediction
**Journal:** Frontiers in Immunology — T Cell Biology
**Article type:** Original Research
**Revision:** First revision
**Date:** [[YYYY-MM-DD]]

---

Dear Editor and Reviewers,

We thank the editor and both reviewers for the time and care invested in evaluating our manuscript. The comments were constructive and have materially improved the rigour, consistency and clarity of the work. We have revised the manuscript accordingly and provide a point-by-point response below.

Three principles guided this revision. First, we rebuilt the external evaluation so that it follows the same antigen-level grouping discipline as the internal benchmark. Second, we consolidated every reported value into a single frozen result set and regenerated all figures and tables from it, so that the numbers are now identical across the abstract, main text, tables, figures and captions. Third, we made the definition of the enrichment endpoint explicit and recomputed all enrichment values against the same binary endpoint used for AUROC and MCC.

In the revised manuscript, **text changed in response to reviewer comments is shown in blue**. Changes made for internal consistency that were not raised by the reviewers are not marked. We hope the revision meets the reviewers' concerns.

---

## Reviewer 1

### Comment 1.1

> The methodological novelty of EpiCENSUS is not sufficiently clear. The proposed framework mainly combines existing protein language models and conventional machine learning algorithms. The authors should better highlight the methodological innovations beyond model integration.

**Response.** [[3–6 sentences. State the four contributions and point to where each is now argued. Do not claim novelty for the individual encoders.]]

**Revised text.**

<span style="color:#1F4E9C">[[quote the revised Introduction paragraph, or its key sentences]]</span>

(Introduction, p. [[X]], lines [[Y–Z]])

---

### Comment 1.2

> The Introduction lacks sufficient discussion of recent advances in protein language model-based epitope prediction and antibody-antigen interaction prediction. The authors are encouraged to discuss relevant studies, such as DiscoTope-3.0, ProSiteHunter, BLMPred, RLEAAI, and MultiSAAI, to better highlight the differences and advances of the proposed method over existing approaches.

**Response.** [[Name each of the five studies, say what it predicts, and state the label-level difference from cohort immunoprevalence.]]

**Revised text.**

<span style="color:#1F4E9C">[[quote the revised paragraph]]</span>

(Introduction, p. [[X]], lines [[Y–Z]])

---

### Comment 1.3

> The improvement of the P3 transfer learning strategy over training from scratch is relatively marginal (AUROC: 0.8872 versus 0.8832). Statistical significance and performance under different calibration ratios should be investigated.

**Response.** [[Report ΔAUROC, 95% CI from paired bootstrap, DeLong p, and the calibration-ratio sweep result. If not significant, say so and reframe the claim.]]

**Revised text.**

<span style="color:#1F4E9C">[[quote the new statistical sentence and the sweep description]]</span>

(Methods/Results, p. [[X]], lines [[Y–Z]]; Table [[N]]; Figure [[N]])

---

### Comment 1.4

> Several numerical results in Figures 3-5 are inconsistent with those reported in Tables 3-4. For example, the Random Forest AUROC in Figure 4A is 0.831, whereas Table 3 reports 0.8608. The authors should carefully check all numerical results, figure captions, and panel labels.

**Response.** We thank the reviewer for this careful check, which directly improved the consistency of our reporting. The discrepancy arose at the figure-assembly stage, where panels and tables were assembled across successive experimental iterations and values from different runs were retained in different places. We have now consolidated every reported value into a single frozen result set, recomputed all panels in Figures 3–5, and harmonised the figures, tables, captions and main text. [[List the specific values that changed, e.g. RandomForest 0.8310, HistGradBoost 0.xxxx, BepiPred-3.0 0.xxxx.]]

**Revised text.**

<span style="color:#1F4E9C">[[quote the corrected Table 3 row(s) and the corrected Figure 4A/4F caption]]</span>

(Table 3, p. [[X]]; Figure 4 caption, p. [[Y]]; Results, p. [[Z]])

---

### Comment 1.5

> Figures 1 and 2 exhibit noticeable characteristics commonly associated with AI-generated illustrations. Both figures are overly complicated and contain redundant information. The authors are advised to redraw them in a clear and professional scientific style. The authors should also clarify how these figures were produced and ensure that the generative AI disclosure is accurate.

**Response.** [[Say they were redrawn from scratch in a flat vector style; state the software; state explicitly that no data panels were AI-generated; point to the disclosure.]]

**Revised text.**

<span style="color:#1F4E9C">[[quote the new production-method sentence in the legends and the AI-use disclosure]]</span>

(Figure 1/2 legends, p. [[X]]; AI-use disclosure)

---

## Reviewer 2

### Comment 2.1

> The external evaluation abandons the grouping discipline the paper itself establishes as essential, using a random 20%/80% calibration/held-out split within each target cohort ... the external splits should be grouped by source antigen or protein and re-reported.

**Response.** [[Agree. State the grouping variable for VRC2 (gene) and for MyImm (sequence-similarity clusters at 90% identity, as a proxy, if that is what was done). Report grouped vs random values and whether the ranking changed. Be explicit about any limitation.]]

**Revised text.**

<span style="color:#1F4E9C">[[quote the rewritten external-evaluation paragraph and the new table note]]</span>

(Methods, p. [[X]], lines [[Y–Z]]; Table 3; Figures 4–5 captions)

---

### Comment 2.2

> The advantage is slight where the paper claims it matters most ... paired significance tests on the held-out sets are needed, and the justification for six encoders including ESM2-3B over ESM2-650M alone should be made explicitly in terms of that margin.

**Response.** [[Report paired bootstrap and DeLong for EpiCENSUS vs HGB-emb and for six towers vs ESM2-650M. If the margin is not significant, state that and reframe.]]

**Revised text.**

<span style="color:#1F4E9C">[[quote the new statistical results and the tower-addition analysis]]</span>

(Results, p. [[X]]; Table [[N]]; Figure [[N]])

---

### Comment 2.3

> MyImm carries the cross-age-group replication claim but has no provenance ... and the Frontiers ethics statement declares that no human studies are presented while Section 5 states that all three cohorts were collected under IRB-approved protocols; both points need resolving.

**Response.** [[Give the exact provenance: OSF 6ht43, file name, md5, Kelley et al. 2023 Nat Commun 14:1783. State the corrected cohort description. State the ethics reconciliation: secondary analysis of de-identified public data, original approvals attributed to source studies. Do not claim "infant" unless verified.]]

**Revised text.**

<span style="color:#1F4E9C">[[quote the revised cohort paragraph, Ethics statement and Data availability]]</span>

(Methods, p. [[X]]; Ethics statement, p. [[Y]]; Data availability, p. [[Z]])

---

### Comment 2.4

> The abstract's headline enrichment of 5.5-fold cannot be reconciled with the stated endpoint, since a top-quintile binary label caps EF@10 at 5.0 under perfect ranking ... the "true-reactive" set in the denominator is never defined.

**Response.** [[Define true-reactive explicitly. State the bound. Give recomputed values. Explain that the previous values were carried over from an earlier analysis round and have been replaced.]]

**Revised text.**

<span style="color:#1F4E9C">[[quote the new EF equation/definition and the recomputed Table 2 column; quote the corrected abstract sentence]]</span>

(Methods, p. [[X]]; Table 2; Abstract, p. [[1]])

---

### Comment 2.5 (minor)

> The 27-dimensional invariant physicochemical block receives a dedicated low-shift selection procedure ... so both the block and its selection step could be dropped to simplify the pipeline, or their retention justified on other grounds.

**Response.** [[State the non-performance justification, or state that it was removed. If retained, remove the accuracy claim.]]

**Revised text.**

<span style="color:#1F4E9C">[[quote the revised justification and the limitation sentence]]</span>

(Methods 2.3, p. [[X]]; Discussion, p. [[Y]])

---

### Comment 2.6 (minor)

> BepiPred-3.0 reaches 0.3440 AUROC on MyImm and 0.4269 on VRC2 ... more often indicates a score-orientation or label-polarity problem ... relatedly, "two serological platforms" overstates the contrast.

**Response.** [[Report the orientation check result. State which orientation is used. Correct the platform description.]]

**Revised text.**

<span style="color:#1F4E9C">[[quote the orientation sentence and the corrected platform sentence]]</span>

(Results, p. [[X]]; Introduction/Results, p. [[Y]])

---

### Comment 2.7 (minor)

> The multi-panel figures are not readable at page size and their labelling does not match the captions ... the schematic figures are also supplied at lower resolution ... a reference such as Wang et al., "AntiFormer ..." would situate the encoder-fusion design.

**Response.** [[State the rebuild, the panel reordering, the caption rewrite, the font/line-weight changes, the export resolution, and the added citation.]]

**Revised text.**

<span style="color:#1F4E9C">[[quote the revised Figure 3 caption and the AntiFormer sentence]]</span>

(Figures 2–8 legends, p. [[X]]; Related work, p. [[Y]])

---

## Closing

We thank the editor and reviewers again for comments that substantially improved the manuscript. All changes requested by the reviewers are marked in blue in the revised manuscript, and every reported value now derives from a single frozen result set that is publicly available with the code and data at [[repository URL / DOI]].

Sincerely,

[[Corresponding author name]]
On behalf of all authors
[[Affiliation]]
[[Email]]

---

<!--
提交前检查：
1. 所有 [[ ]] 已替换。
2. 所有 <span style="color:#1F4E9C"> 只包住“审稿人要求导致的修订原文”。
3. 没有出现 mistake / error / apologize / misconduct 等词。
4. 每条致谢句不重复。
5. 页码/行号已核对（编译后的 PDF 页码）。
6. 蓝色引用与正文蓝色文本逐字一致。
-->
