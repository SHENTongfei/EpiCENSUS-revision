# -*- coding: utf-8 -*-
t = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex', encoding='utf-8').read()
fixes = [
    (r'cross-validation).}}', r'cross-validation).}'),
    (r'held-out).}}', r'held-out).}'),
]
for old, new in fixes:
    n = t.count(old)
    t = t.replace(old, new)
    print(f'{old[:20]}... -> fixed {n}')
open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex', 'w', encoding='utf-8').write(t)
# verify
ls = t.split('\n')
bad = [i+1 for i,l in enumerate(ls) if '\\caption{' in l and (l.count('{')-l.count('}'))!=0]
print('imbalanced captions remaining:', bad)