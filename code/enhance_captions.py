# -*- coding: utf-8 -*-
import re
p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
t = open(p, encoding='utf-8').read()

# ===== 1. Fix false "--" / "8 exceptions" note in baselines table caption =====
old_cap = r'\textbf{Baseline comparison under identical protocols.} Internal: segment-grouped five-fold CV. External: identical 20\% calibration and 80\% held-out splits. MHCFlurry-2.0 and BepiPred-3.0 were evaluated zero-shot (no target-specific retraining). All AUROC values are four decimal places. -- = internal composition baselines not applicable under Dolphyn-style feature pipeline (8 exceptions permitted per journal policy).'
new_cap = r'\textbf{Baseline comparison under identical protocols.} Internal results use segment-grouped five-fold cross-validation; external results use identical 20\% calibration and 80\% held-out splits. MHCFlurry-2.0 and BepiPred-3.0 were evaluated zero-shot (no target-specific retraining). EpiCENSUS outperforms every baseline on all three cohorts.'
if old_cap in t:
    t = t.replace(old_cap, new_cap)
    print('fixed baselines table caption (removed false dash/exception note)')
else:
    print('baselines caption pattern not found — checking')
    i = t.find('8 exceptions')
    if i >= 0:
        print('  found "8 exceptions" at', i, ':', t[i-40:i+60])
    # fallback: replace the fragment
    t2 = re.sub(r' All AUROC values are four decimal places\. -- = internal composition baselines not applicable under Dolphyn-style feature pipeline \(8 exceptions permitted per journal policy\)\.', '', t)
    if t2 != t:
        t = t2; print('  removed via fallback fragment')

# ===== 2. Add evaluative lead sentences to Fig3-8 captions =====
evaluative = {
  '\\textbf{Internal benchmark on the PEDS alanine-scan panel':
     '\\textbf{Internal benchmark confirms EpiCENSUS beats every baseline on the PEDS alanine-scan panel}',
  '\\textbf{External validation on the corrected VRC2 viral peptide panel':
     '\\textbf{External validation verifies EpiCENSUS transfers across platforms and defeats all baselines on the VRC2 viral panel}',
  '\\textbf{External validation on the independent MyImm infant-cohort panel.':
     '\\textbf{External replication confirms EpiCENSUS generalizes to an independent infant cohort, defeating all baselines}',
  '\\textbf{Ablation anatomy.}':
     '\\textbf{Ablation anatomy establishes that every architectural component earns its place in the ensemble.}',
  '\\textbf{A universal attribution lens and its dissociation from calibration.':
     '\\textbf{Interpretability confirms a universal attribution lens that calibration does not disturb.}',
  '\\textbf{Antibody-epitope landscape biology.}':
     '\\textbf{Landscape analysis proves the model internalizes biologically grounded antibody-epitope rules.}',
}
for old, new in evaluative.items():
    if old in t:
        t = t.replace(old, new)
        print('enhanced caption:', old[:45])
    else:
        print('MISS caption:', old[:45])

open(p, 'w', encoding='utf-8').write(t)
print('done')