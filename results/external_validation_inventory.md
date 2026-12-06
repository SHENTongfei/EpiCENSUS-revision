# External Validation Set Inventory (EpiCENSUS)

> Owner: ext-protocol | Version: v1.0 (2026-09-10) | Status: DRAFT for team-lead review
> Scope: inventory only. No data downloaded by this role; all raw acquisition is owned by the data line (see REBUILD_SPEC.md §1).
> Internal reference point: PEDS (Dolphyn, Nat Commun 2024) — 3,456 rows / 3,433 unique 15-aa peptides (GGGGS linker stripped), label `y2_public` = literature boolean annotation from supplementary MOESM7 (`public_epitope_2015`). The internal clf task is thereby named **"public epitope status prediction"** — `y2_public` is a literature-boolean label, NOT a threshold-derived label.

---

## 1. Master inventory table

| # | Dataset | Scale | Unit | Label semantics | Positive rate / bridging rate | Known gaps |
|---|---------|-------|------|-----------------|------------------------------|------------|
| E1 | **VRC** (SARS-CoV-2-like) | 7,226 | peptides | Binary literature/assay-derived epitope calls; **primary positive definition = min≥1** (per lead ruling D3); min≥2 reserved as sensitivity contrast | PLACEHOLDER (`null` — recompute after re-download; D-drive value lost) | Positive-definition ambiguity (min≥1 vs min≥2) resolved by policy, not by data; exact provenance table of assay source per peptide to be re-verified post-download |
| E2 | **PV2T** | TBD rows (D-drive manifest lost) | peptides | Bridging label: fraction of population with response | Bridging rate ≈ **31.1%** (carried from prior audit; to be re-asserted ±0.1 pp after re-download) | Row count + exact bridging-definition (which assay threshold) must be re-confirmed; label is prevalence-like, NOT a per-peptide literature boolean |
| E3 | **PhageScan** | 48,128 | tiles | Tile-level enrichment counts only; **no direct epitope boolean** | N/A (unlabeled for clf; usable for ranking / enrichment-curve analysis) | Sequences-only for clf purposes; any positive call would be threshold-manufactured → forbidden in main text (ruling D2); calibration notes from prior round (task #23) lost with D drive and must be re-derived |
| E4 | **MyImmunity** | 244,000 | peptides | Raw counts only; **no labels** | N/A (unlabeled) | Sequence-only; suitable for pre-ranking / screening-mode evaluation under topk_10pct strategy; per-peptide metadata coverage unknown until re-download |
| E5 | **TBprog** | ~15,000 peptides (Zscores file ≈ 50.7 MB) | peptides × samples | Continuous progression Z-scores; **regression/ranking target, no boolean** | N/A (continuous) | No boolean label; quantile-manufactured labels only permissible as sensitivity appendix (D2); sample-level phenotype mapping to be re-verified |
| E6 | **SISCAPA** | 14,875 rows × ~96 samples | peptide × sample matrix | Quantitative Z-scores; **no boolean** | N/A (continuous) | No label; same D2 constraint as E5; missingness pattern across ~96 samples unquantified until re-download |

## 2. Label semantics ledger (honest audit)

| Dataset | Has independent boolean label? | Allowed evaluation mode for clf |
|---------|-------------------------------|--------------------------------|
| VRC | Yes (min≥1 primary, min≥2 sensitivity) | Full classification @ frozen thresholds + topk |
| PV2T | Bridging rate only (population-level) | Bridging-rate comparison; topk precision-style |
| PhageScan | No (enrichment counts) | Ranking / topk_10pct screening only |
| MyImmunity | No (counts) | Ranking / topk_10pct screening only |
| TBprog | No (continuous Z) | Spearman/ranking; quantile labels = sensitivity appendix ONLY |
| SISCAPA | No (continuous Z) | Spearman/ranking; quantile labels = sensitivity appendix ONLY |

**Hard rule (ruling D2):** the predicted quantity must never be used to manufacture its own evaluation label in the main text — a quantile/same-rate manufactured label has circular, non-independent semantics. Such labels are permitted only in a clearly-flagged sensitivity appendix.

## 3. Priority execution order (mirrors REBUILD_SPEC §5)

1. **P1 — VRC 7,226** (cleanest boolean label; primary external headline)
2. **P2 — PV2T** (bridging-rate headline)
3. **P3 — PhageScan 48,128** (large-scale screening-mode demonstration)
4. P4+ — MyImmunity / TBprog / SISCAPA (secondary, ranking/regression modes)

## 4. Cross-cutting gaps and risks

- **D-drive loss:** all per-file row counts, md5s, and prior calibration notes for external sets are lost except what is recorded in REBUILD_SPEC.md §1 and this file. Every number marked PLACEHOLDER must be re-asserted with a byte-level check (md5 + row/unique counts) after re-download before entering the evaluation path.
- **Peptide-length mismatch:** internal model is calibrated on 15-aa; VRC/MyImmunity/TBprog/SISCAPA contain variable-length peptides. Length stratification is pre-registered (see `external_eval_protocol_draft.md` §6, subset S7). No on-the-fly trimming or padding is allowed — sequences are consumed as-is.
- **Species mixing:** VRC (SARS-CoV-2-like) vs PhageScan (phage display) vs TBprog (M. tuberculosis) span wildly different antigen spaces; per-source metrics must never be pooled into a single headline number without per-subset breakdown.
- **Positive-rate drift:** internal PEDS positive rate under `y2_public` (literature boolean) differs from external prevalences; mcc_optimal frozen-threshold transfer therefore expects a metric shift — quantified and pre-declared in the protocol (ruling D3 applies to VRC; analogous drift warnings apply to all sets).

## 5. Provenance & verification checklist (per set, pre-evaluation gate)

For each of E1–E6, before any model scoring:
- [ ] Raw file md5 recorded into `results/` manifest
- [ ] Row count + unique-peptide count asserted against this inventory
- [ ] Sequence alphabet check: zero non-standard amino acids
- [ ] Label column semantics re-confirmed against source paper supplement
- [ ] Positive rate (or bridging rate) recomputed and filled into §1 PLACEHOLDER cells
