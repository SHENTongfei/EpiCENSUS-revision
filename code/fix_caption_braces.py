# -*- coding: utf-8 -*-
t = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex', encoding='utf-8').read()

# Rewrite the 4 imbalanced caption OPENINGS to be brace-balanced.
# We replace the opening "\textbf{...panel} (46{,}070...fi..." prefix with a balanced version.
# Strategy: replace the specific unbalanced opening fragment with a balanced one.

fixes = [
    # Fig3
    (r'\textbf{Internal benchmark confirms EpiCENSUS beats every baseline on the PEDS alanine-scan panel} (46{,}070 peptides, 544 segments, segment-grouped five-fold cross-validation).',
     r'\textbf{Internal benchmark confirms EpiCENSUS beats every baseline on the PEDS alanine-scan panel (46{,}070 peptides, 544 segments, segment-grouped five-fold cross-validation).}'),
    # Fig4
    (r'\textbf{External validation verifies EpiCENSUS transfers across platforms and defeats all baselines on the VRC2 viral panel} (20\% calibration, 80\% held-out).',
     r'\textbf{External validation verifies EpiCENSUS transfers across platforms and defeats all baselines on the VRC2 viral panel (20\% calibration, 80\% held-out).}'),
    # Fig5
    (r'\textbf{External replication confirms EpiCENSUS generalizes to an independent infant cohort, defeating all baselines}}',
     r'\textbf{External replication confirms EpiCENSUS generalizes to an independent infant cohort, defeating all baselines}'),
    # Fig7
    (r'\textbf{Interpretability confirms a universal attribution lens that calibration does not disturb.}}',
     r'\textbf{Interpretability confirms a universal attribution lens that calibration does not disturb.}'),
]
for old, new in fixes:
    if old in t:
        t = t.replace(old, new, 1)
        print('fixed:', old[:50])
    else:
        print('MISS:', old[:60])

open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex', 'w', encoding='utf-8').write(t)

# verify brace balance again
ls = t.split('\n')
for i, l in enumerate(ls):
    if '\\caption{' in l:
        net = l.count('{') - l.count('}')
        if net != 0:
            print(f'STILL IMBALANCED L{i+1}: net={net}')
print('brace check done')