# -*- coding: utf-8 -*-
t = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex', encoding='utf-8').read()
ls = t.split('\n')
for i, l in enumerate(ls):
    if '\\caption{' in l:
        o = l.count('{'); c = l.count('}')
        net = o - c
        # '\caption{' is one level; the outer caption brace is one of the { counts
        # a balanced caption line should have net == 0 after the '\caption{' opener accounted
        # actually just report net
        flag = '  <-- IMBALANCE' if net != 0 else ''
        print(f'L{i+1}: net braces = {net} {flag}')
        if net != 0:
            print(f'      {l[:150]}')