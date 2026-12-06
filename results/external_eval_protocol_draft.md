# External Evaluation Protocol (EpiCENSUS) — DRAFT v2

> Owner: ext-protocol | Version: v2.0 (2026-09-10) | Status: DRAFT for team-lead review
> Supersedes: v1 (lost with D drive); v2 re-encodes all surviving rulings (tasks #21/#22/#23) plus lead rulings D1–D3.
> Companion documents: `external_validation_inventory.md` (set inventory), `frozen_clf_pipeline.json` (frozen quartet registration, numeric fields null until internal pipeline completes).

---

## 1. The Frozen Quartet (pre-registration artifact)

External evaluation is unlocked **only** after all four components below are frozen, hash-registered, and committed to `frozen_clf_pipeline.json`. Until then, every numeric field stays `null` and no external peptide may be scored.

| Component | Content | Registration field |
|-----------|---------|--------------------|
| F1. Model weight fingerprints | sha256 of each tower's weight artifact actually loaded at freeze time (esm2_3B / ESM-C-600M / ESM3-sm-open + all heads: B0/B2/B3/fusion) | `model_fingerprints` |
| F2. Frozen thresholds | mcc_optimal threshold and topk_10pct operating point, cross-fitted on internal validation only (per `y2_calibration.py` spec, REBUILD_SPEC §3.6) | `thresholds` |
| F3. Logistic-regression stacking coefficients | logit_stack LR coefficients + intercept, 5-seed set | `lr_coef` |
| F4. Pipeline md5 | md5 of the full evaluation pipeline source (feature build → stacking → calibration → scoring) | `pipeline_md5` |

Plus `freeze_date` (ISO 8601) — the quartet is void if any post-freeze change to code or weights is detected; any change forces a full re-freeze and re-registration before external scoring resumes.

**Numeric fields are placeholders (`null`) until the internal C-drive pipeline reproduces the anchor numbers (REBUILD_SPEC §4). No back-filling from memory: every value must be recomputed on C:/EpiPrev and hash-verified.**

### 1.1 Stacking feature definition (lead ruling D1 — binding)

External stacking features = **3 dimensions**: per-tower probability averaged over the 5 internal seeds, computed inside each tower ("within-tower 5-seed probability mean"), then stacked. This bit-exactly replicates the internal C-arm pipeline (三塔 zca_concat / logit_stack C 臂).

- The **15-dim full-feature representation is NOT part of the external path.** It is reserved for an internal-ablation appendix only.
- Probability formula is pinned: `1/(1+np.exp(-np.clip(out, -30, 30)))` — clip **before** exp (REBUILD_SPEC §3.3). Any deviation voids the run.
- ESM3 channel enters fusion L2-normalized (P2.2 rule 7); embeddings use the meanmax primary pooling convention.

## 2. Dual threshold strategy (coexisting, both reported)

| Strategy | Definition | Portability rationale | Reporting role |
|----------|-----------|----------------------|----------------|
| **mcc_optimal** | Frozen MCC-optimal threshold from internal cross-fitted calibration (F2) | Threshold value transfers across sets as a fixed decision rule | Primary headline metric: mcc@frozen |
| **topk_10pct** | Score-ranked top 10% of each external set flagged positive (fixed screening budget) | No threshold transfer needed; robust to prevalence shift | Screening-mode metric: precision@topk_10pct, enrichment |

Both strategies are computed on every labeled external subset. Neither may be chosen post hoc per set — that constitutes outcome selection and is forbidden.

### 2.1 Expected metric shift under mcc@frozen (lead ruling D3 — binding for VRC)

VRC positives under the primary definition (**min≥1**) will have a different positive rate than the internal `y2_public` literature-boolean rate. Therefore:

- **mcc@frozen on VRC is expected to shift relative to internal MCC.** The direction and rough magnitude of the shift is pre-declared here: any prevalence mismatch between internal calibration and external positive rate mechanically depresses mcc@frozen even with unchanged ranking quality. A lower external mcc@frozen is **not evidence of model failure** and must not be narrated as such.
- min≥2 is a **sensitivity contrast only**. If min≥2 happens to look better, that observation is reported as a threshold-definition sensitivity, not a headline.
- AUC / PR-AUC (ranking-based, threshold-free) are reported alongside to disentangle ranking quality from threshold-transfer effects.

## 3. External three-prohibition discipline (non-negotiable)

1. **Zero re-training** — no gradient update of any parameter on any external data point, ever. No fine-tuning, no pseudo-labeling, no self-training loops.
2. **Zero re-calibration** — thresholds (F2) and stacking coefficients (F3) are frozen at internal values. No Platt scaling, isotonic regression, temperature fitting, or any other post-hoc calibration fitted on external data.
3. **Zero seed selection** — the 5-seed set (0–4) is fixed; no seed may be added, dropped, or re-rolled based on external results. Reported external numbers are the fixed-set mean (± sd across the same 5 seeds).

Violations void the affected result. Any temptation to "peek and adjust" is a pre-registration breach and must be escalated to team-lead, not resolved locally.

## 4. Label policy for external clf (lead ruling D2 — binding)

- **Primary:** external label `p*` = the **original paper's definition** of the dataset's epitope/response call, applied verbatim (e.g., VRC min≥1 under D3).
- **Fallback:** where the paper definition is unavailable or unrecoverable post-rebuild, the fallback is `prevalence > 0` (any observed response ⇒ positive). The fallback choice must be recorded in the results manifest with the reason.
- **Forbidden in main text:** quantile / same-rate manufactured labels (e.g., "top 30% of Z-scores = positive"). Using the predicted quantity to construct its own evaluation label is circular and carries no independent semantics. Permitted **only** as a clearly-flagged sensitivity appendix for TBprog / SISCAPA, with explicit circularity disclaimer.

## 5. Evaluation modes per dataset (links to inventory)

| Set | clf @ frozen thresholds | topk_10pct screening | Ranking / correlation | Manufactured-label appendix |
|-----|:---:|:---:|:---:|:---:|
| VRC (min≥1) | ✓ headline | ✓ | ✓ (AUC/PR-AUC) | min≥2 contrast (sensitivity) |
| PV2T | — (bridging semantics) | ✓ | ✓ | — |
| PhageScan | — | ✓ | ✓ (enrichment) | appendix only |
| MyImmunity | — | ✓ | ✓ | appendix only |
| TBprog | — | ✓ | ✓ (Spearman vs Z) | appendix only (D2) |
| SISCAPA | — | ✓ | ✓ (Spearman vs Z) | appendix only (D2) |

## 6. Pre-registered subsets (7, fixed before any scoring)

Stratification axes: **data source / peptide length / species**. Subsets are defined once here; no subset may be added, split, or merged after first external score is computed.

| ID | Subset | Definition | Stratification axis |
|----|--------|-----------|---------------------|
| S1 | VRC-full | All 7,226 VRC peptides, min≥1 primary label | Source + species (SARS-CoV-2-like) |
| S2 | PV2T-full | All PV2T peptides, bridging semantics (rate ≈ 31.1%) | Source (bridging) |
| S3 | PhageScan-full | All 48,128 tiles | Source + species (phage display) |
| S4 | MyImmunity-full | All 244,000 peptides | Source (human immunome) |
| S5 | TBprog-full | All ~15k peptides with Z-scores | Source + species (M. tuberculosis) |
| S6 | SISCAPA-full | All 14,875 rows × ~96 samples | Source (quantitative proteomics) |
| S7 | Length-stratified cross-source pool | Pooled labeled sets (VRC + PV2T) split: exact 15-aa vs non-15-aa; reported as paired sub-metrics | Peptide length |

Additional locked reporting rule: every metric is reported **per subset**, never as an unlabeled cross-set average. Species-level pooling beyond S7 is prohibited.

## 7. Run-order and gating

1. Internal pipeline reproduces REBUILD_SPEC §4 anchors → quartet frozen → `frozen_clf_pipeline.json` filled and hash-locked.
2. External fastas verified per inventory §5 checklist.
3. P1 VRC → P2 PV2T → P3 PhageScan → P4+ (per inventory §3).
4. Results written per-subset to `results/` with seed-level breakdown (5 seeds, no aggregation beyond fixed mean±sd).

## 8. Open items (blocking external scoring)

- [ ] All PLACEHOLDER rates in inventory §1 filled post re-download (owner: data line)
- [ ] PV2T row count + bridging definition re-confirmed
- [ ] PhageScan tile-level enrichment口径 re-derived (prior calibration notes lost with D drive; task #23 note unrecoverable)
- [ ] Internal anchors reproduced → quartet values filled (owner: internal pipeline line)
