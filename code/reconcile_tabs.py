# -*- coding: utf-8 -*-
import re
main = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\main.tex'
t = open(main, encoding='utf-8').read()

# Reconcile table refs: tab:1->cohorts, tab:2->headline, tab:3->baselines, tab:4->ablations
mapping = {'tab:1': 'tab:cohorts', 'tab:2': 'tab:headline', 'tab:3': 'tab:baselines', 'tab:4': 'tab:ablations'}
for old, new in mapping.items():
    n = t.count(old)
    t = t.replace(old, new)
    print(f'{old} -> {new}: {n}')

# Check figure label presence
for i in range(1, 9):
    print(f'fig label fig:fig{i} present in main:', f'\\label{{fig:fig{i}}}' in t)
    print(f'  body ref fig:fig{i}:', f'\\ref{{fig:fig{i}}}' in t)

open(main, 'w', encoding='utf-8').write(t)
print('\nsaved main.tex len:', len(t))

# check figure includegraphics paths
figs = re.findall(r'\\includegraphics[^\n]*\{([^}]*)\}', t)
print('includegraphics:', figs[:12])