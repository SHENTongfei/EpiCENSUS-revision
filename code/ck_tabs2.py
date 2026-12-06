# -*- coding: utf-8 -*-
tabs = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\tables.tex', encoding='utf-8').read()
lines = tabs.split('\n')
for i in range(60, len(lines)):
    print(f'T{i+1}: {lines[i][:110]}')