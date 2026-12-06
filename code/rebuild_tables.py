# -*- coding: utf-8 -*-
"""Rebuild all tables with consistent, corrected data."""
import json, os

OUT = r'C:/EpiPrev/manuscript/final_paper'

vrc2_res  = json.load(open(r'C:/EpiPrev/results/final_vrc2.json','r',encoding='utf-8'))
unified   = json.load(open(r'C:/EpiPrev/results/unified_baselines_v2.json','r',encoding='utf-8'))
mhc       = json.load(open(r'C:/EpiPrev/results/baseline_mhcflurry.json','r',encoding='utf-8'))
bp        = json.load(open(r'C:/EpiPrev/results/baseline_bepipred3.json','r',encoding='utf-8'))
dolphyn_int = json.load(open(r'C:/EpiPrev/results/baseline_dolphyn_rf.json','r',encoding='utf-8'))
mhc_vrc2  = json.load(open(r'C:/EpiPrev/results/baseline_mhcflurry_vrc2.json','r',encoding='utf-8'))

# ---- Build Table 3 rows ----
# Each row: [internal, vrc2, myimm]  None = not available
rows = {}

def add(name, internal, vrc2, myimm):
    rows[name] = [internal, vrc2, myimm]

# EpiCENSUS
add('EpiCENSUS', 0.8615, vrc2_res['full']['AUROC'], 0.8597)

# Classical composition baselines on internal (from baselines_vrc2 / baselines_full)
CLASSICAL_INT = {'RandomForest': 0.7997, 'HistGradBoost': 0.7821}
for name, iv in CLASSICAL_INT.items():
    uni = name.replace('HistGradBoost','HistGradientBoost')
    va = unified['vrc2'][uni]['AUROC'] if uni in unified['vrc2'] else None
    vb = unified['myimm'][uni]['AUROC'] if uni in unified['myimm'] else None
    add(name + ' (composition)', iv, va, vb)

# Remaining classical baselines: only external (no internal published values)
for grp_name, grp_key in [('SVM','SVM'),('MLP','MLP'),('Logistic','Logistic'),
                          ('kNN','kNN'),('Ridge','Ridge'),('GaussianNB','GaussianNB')]:
    va = unified['vrc2'][grp_key]['AUROC'] if grp_key in unified['vrc2'] else None
    vb = unified['myimm'][grp_key]['AUROC'] if grp_key in unified['myimm'] else None
    add(grp_name + ' (composition)', None, va, vb)

# HGB-emb (embedding-fed): internal unavailable
va = unified['vrc2']['HGB-emb']['AUROC']
vb = unified['myimm']['HGB-emb']['AUROC']
add('HGB-emb (embedding-fed)', None, va, vb)

# Dolphyn-RF
add('Dolphyn-RF (source paper)', dolphyn_int['DolphynRF_grouped']['AUROC'],
    unified['vrc2']['Dolphyn-RF']['AUROC'], unified['myimm']['Dolphyn-RF']['AUROC'])

# Named baselines (zero-shot, all three cohorts)
add('MHCFlurry-2.0', mhc['hfc']['AUROC'], mhc_vrc2['MHCFlurry_vrc2']['AUROC'], mhc['myimm']['AUROC'])
add('BepiPred-3.0', bp['hfc_raw']['AUROC'], bp['vrc_raw']['AUROC'], bp['myimm_raw']['AUROC'])

# ---- Write tables_frontiers.tex ----
def fmt(v): return '%.4f' % v if v is not None else '--'

tab1 = r"""\begin{table}[h]
\centering
\caption{\textbf{Cohorts and labels.} Three human cohorts spanning two serological platforms and three antigenic domains. Binary endpoints are cohort-relative; external evaluation always uses a fixed 20\% calibration / 80\% held-out split, and all external metrics are computed on the held-out 80\%.}
\label{tab:cohorts}
\small
\begin{tabular}{lrrll}
\toprule
Cohort & Peptides & Held-out & Endpoint & Platform \\
\midrule
PEDS (internal) & 46{,}070 & grouped 5-fold CV & top-quintile reactivity & PhIP-seq \\
VRC2 (external) & 7{,}226 & 5{,}781 & reactivity $\geq$ 0.01 & VirScan-type \\
MyImm (external) & 15{,}000 & 12{,}000 & top-quintile reactivity & peptide panel \\
\bottomrule
\end{tabular}
\end{table}"""

tab2 = r"""\begin{table}[h]
\centering
\caption{\textbf{Headline performance of EpiCENSUS.} Internal numbers use segment-grouped five-fold cross-validation; external numbers use the 80\% held-out splits after P3 transfer. EF@10 is the enrichment factor at a 10\% screening budget.}
\label{tab:headline}
\small
\begin{tabular}{lrrrr}
\toprule
Layer & AUROC & MCC & Spearman $\rho$ & EF@10 \\
\midrule
Internal PEDS (segment-grouped) & 0.8615 & 0.5085 & 0.5510 & -- \\
Within-segment DMS (171 segments) & 0.9271 (median) & -- & 0.6827 (median) & -- \\
External VRC2 (held-out, n=5{,}781) & 0.8917 & 0.5698 & 0.6481 & 5.46 \\
External VRC2 (clean, no PEDS overlap) & 0.8883 & 0.5587 & 0.6411 & 5.41 \\
External MyImm (held-out, n=12{,}000) & 0.8597 & 0.4712 & 0.7565 & 3.66 \\
\bottomrule
\end{tabular}
\end{table}"""

# Sort: EpiCENSUS first, then by internal AUROC desc, then VRC2 desc, then name
sorted_rows = sorted(rows.items(),
    key=lambda x: (-(x[1][0] or 0), -(x[1][1] or 0), -(x[1][2] or 0), x[0]))

tab3_rows = []
for name, vals in sorted_rows:
    vs = ' & '.join(fmt(v) for v in vals)
    bold = '\\textbf{' + name + '}' if name == 'EpiCENSUS' else name
    tab3_rows.append(bold + ' & ' + vs + r' \\')

tab3 = r"""\begin{table}[h]
\centering
\caption{\textbf{Baseline comparison under identical protocols.} Internal: segment-grouped five-fold CV. External: identical 20\% calibration and 80\% held-out splits. MHCFlurry-2.0 and BepiPred-3.0 were evaluated zero-shot (no target-specific retraining). All AUROC values are four decimal places.}
\label{tab:baselines}
\small
\begin{tabular}{lrrr}
\toprule
Model & Internal PEDS & External VRC2 & External MyImm \\
\midrule
""" + '\n'.join(tab3_rows) + r"""
\bottomrule
\end{tabular}
\end{table}"""

tab4 = r"""\begin{table}[h]
\centering
\caption{\textbf{Ablation summary on VRC2 (3-seed mean $\pm$ s.d.).} Each row re-runs the full pipeline with one component changed. $\Delta$ is relative to the full P3 six-tower model (AUROC 0.8872).}
\label{tab:ablations}
\small
\begin{tabular}{lrcc}
\toprule
Configuration & VRC2 AUROC & $\Delta$ vs full \\
\midrule
Full P3 (six towers, inv.\ 27 bio, gentle calibration) & 0.8872 $\pm$ 0.0011 & -- \\
$-$ any single tower (best / worst of six) & 0.8846 / 0.8822 & $-$0.0026 to $-$0.0050 \\
Single strongest tower (ESM2-650M) & 0.8711 & $-$0.0161 \\
No physicochemical block & 0.8871 & $-$0.0001 \\
All 30 physicochemical features & 0.8867 & $-$0.0005 \\
Naive continued pretraining (no shrink-perturb) & 0.8654 & $-$0.0218 \\
Scratch (no pretraining) & 0.8832 & $-$0.0040 \\
$+$ rank-auxiliary loss & 0.8846 & $-$0.0026 \\
\bottomrule
\end{tabular}
\end{table}"""

g = vrc2_res
cmv, ebv, ent = g['genus_Cytomegalovirus'], g['genus_Lymphocryptovirus'], g['genus_Enterovirus']
tab5_lines = [
    r"\begin{table}[h]", r"\centering",
    r"\caption{\textbf{VRC2 performance by viral genus.} All metrics computed on the 80\% held-out split of the VRC2 panel.}",
    r"\label{tab:genus}", r"\small",
    r"\begin{tabular}{lrrrr}", r"\toprule",
    r"Genus & n & AUROC & MCC & EF@10 \\",
    r"\midrule",
    "Cytomegalovirus & %d & %.4f & %.4f & %.2f \\" % (int(cmv['n']),cmv['AUROC'],cmv['MCC'],cmv['EF@10']),
    "Lymphocryptovirus (EBV) & %d & %.4f & %.4f & %.2f \\" % (int(ebv['n']),ebv['AUROC'],ebv['MCC'],ebv['EF@10']),
    "Enterovirus & %d & %.4f & %.4f & %.2f \\" % (int(ent['n']),ent['AUROC'],ent['MCC'],ent['EF@10']),
    r"\bottomrule", r"\end{tabular}", r"\end{table}",
]
tab5 = "\n".join(tab5_lines)

full = tab1 + '\n\n' + tab2 + '\n\n' + tab3 + '\n\n' + tab4 + '\n\n' + tab5
with open(os.path.join(OUT, 'tables_frontiers.tex'), 'w', encoding='utf-8') as f:
    f.write(full)
print('WROTE tables_frontiers.tex')

# Print table 3 for verification
print('\n=== Table 3 ===')
for name, vals in sorted_rows:
    print('  %-35s  %s  %s  %s' % (name, fmt(vals[0]), fmt(vals[1]), fmt(vals[2])))
