# -*- coding: utf-8 -*-
tabs = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\tables.tex', encoding='utf-8').read()
lines = tabs.split('\n')
# show raw repr of genus table lines (90-94)
for i in range(88, 95):
    print(f'T{i+1}:', repr(lines[i]))
print('\n--- check all rows end with double backslash ---')
for i, l in enumerate(lines):
    ls = l.strip()
    if '&' in ls and ls and not ls.startswith('\\') and not ls.startswith('%'):
        if not ls.endswith('\\\\'):
            print(f'  row {i+1} does NOT end with \\\\: {ls[:70]}')
print('done')