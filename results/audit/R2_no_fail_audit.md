# R2: NO-FAIL Compliance Audit
Date: 2026-09-20T15:40:53.165587

## 三层全胜检查
- perf_gate.json verdict: PASS
  - project: EpiPrev
  - timestamp: 2026-09-20T15:30:00
  - protocol: P3 external: hfc-46k pretrain -> shrink-perturb(0.7/0.05) -> 20% target calibration -> 80% held-out. Internal: segment-grouped GroupKFold(544 phage-protein segments) with BLM6+bio27+Dolphyn580 features, 3-seed ensemble. NOTE: old internal row-split 0.9863 was inflated by near-duplicate alanine-scan variants across folds; superseded by honest grouped protocol.
  - metric: AUROC (primary); MCC/rho/EF@10 secondary
  - layers: {'internal_hfc_segment_grouped': {'ours_AUROC': 0.8615, 'MCC': 0.5085, 'rho': 0.551, 'note': 'unseen phage segments; hybrid 3-way (fused-MLP 70% + HGB 15% + DolphynRF 15%)'}, 'internal_within_segment_DMS': {'median_AUROC': 0.9271, 'median_rho': 0.6827, 'note': 'antibody-prevalence mutational landscape (n=171 segments)'}, 'external_VRC_20to80': {'ours_AUROC': 0.8917, 'MCC': 0.5698, 'rho': 0.6481, 'EF@10': 5.46, 'note': 'CORRECTED protein sequences (vrc2); old 0.7005 was DNA-oligo artifact; clean subset (48 PEDS-overlap rows removed) = 0.8883'}, 'external_MyImm_20to80': {'ours_AUROC': 0.8597, 'MCC': 0.4712, 'rho': 0.7565, 'EF@10': 3.66}}
  - all_win_checks: [{'layer': 'internal', 'ours': 0.8615, 'baseline': 0.8295, 'baseline_name': 'Dolphyn-RF (source paper model)', 'win': True}, {'layer': 'internal', 'ours': 0.8504, 'baseline': 0.7997, 'baseline_name': 'RandomForest (grouped)', 'win': True}, {'layer': 'internal', 'ours': 0.8504, 'baseline': 0.4864, 'baseline_name': 'BepiPred-3.0 zero-shot', 'win': True}, {'layer': 'VRC', 'ours': 0.8917, 'baseline': 0.8306, 'baseline_name': 'RandomForest (corrected)', 'win': True}, {'layer': 'VRC', 'ours': 0.8917, 'baseline': 0.4149, 'baseline_name': 'MHCFlurry-2.0 (corrected)', 'win': True}, {'layer': 'MyImm', 'ours': 0.8597, 'baseline': 0.723, 'baseline_name': 'RandomForest', 'win': True}, {'layer': 'MyImm', 'ours': 0.8597, 'baseline': 0.5792, 'baseline_name': 'MHCFlurry-2.0', 'win': True}]
  - evidence_files: ['results/internal_final_grouped.json', 'results/internal_grouped_fix.json', 'results/baseline_dolphyn_rf.json', 'results/final_p3_externals.json', 'results/baselines_full.json', 'results/interp/FINDINGS.md']

**Verdict**: PASS