# -*- coding: utf-8 -*-
import re
# inspect desktop main.tex around line 45 (logo) and tables.tex
main = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\main.tex', encoding='utf-8').read()
lines = main.split('\n')
for i in range(38, 52):
    print(f'M{i+1}: {lines[i][:120]}')
print('\n--- tables.tex first 60 lines ---')
tabs = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\tables.tex', encoding='utf-8').read()
tl = tabs.split('\n')
for i, l in enumerate(tl[:60]):
    print(f'T{i+1}: {l[:110]}')