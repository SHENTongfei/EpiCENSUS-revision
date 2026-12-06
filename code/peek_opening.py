# -*- coding: utf-8 -*-
t = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex', encoding='utf-8').read()
ls = t.split('\n')
for ln in [261, 268]:
    line = ls[ln]
    print(f'=== L{ln+1} opening 350 chars ===')
    print('   ', line[:350])
    print()