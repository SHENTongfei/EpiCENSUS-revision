# -*- coding: utf-8 -*-
import re
p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
t = open(p, encoding='utf-8').read()

targets = [
    'Bootstrap resampling of the held-out split',
    'strongest classical baseline',
    'the calibration layer (+0.16)',
    'mean cohort prevalence of 0.63 (Figure',
    'MyImm rule set is similarly compact',
    'attribution profile that is stable across six evaluation contexts',
    'All AUROC values are reported to four decimal places',
    'evaluation contexts, that is mechanistically',
    'exceeded every baseline',
    '(section 3.4)',
    '(Figure 1)',
    '(Figure 2)',
    'protein arrays and bead-based',
    'achieves strong but purely linear',
    'ranks held-out variants',
]
for pat in targets:
    i = t.find(pat)
    if i < 0:
        print(f'NOT FOUND: {pat[:50]}')
        continue
    print(f'--- {pat[:50]} ---')
    print('  ', repr(t[max(0,i-60):i+220])[:420])
