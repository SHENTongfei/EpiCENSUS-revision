# -*- coding: utf-8 -*-
t = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex', encoding='utf-8').read()
ls = t.split('\n')
for ln in [261, 268]:  # 0-indexed L262, L269
    line = ls[ln]
    print(f'=== L{ln+1} (len {len(line)}) ===')
    # show around any '}{' or '} (' or stray
    # find net brace per segment
    o = line.count('{'); c = line.count('}')
    print('  opens', o, 'closes', c, 'net', o-c)
    # print last 200 chars where imbalance might be
    print('  TAIL:', line[-200:])
    print()