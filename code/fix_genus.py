# -*- coding: utf-8 -*-
import re
tabs_path = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\tables.tex'
t = open(tabs_path, encoding='utf-8').read()

# Fix the 3 genus data rows: single trailing backslash -> double
fixes = [
    ('Cytomegalovirus & 3222 & 0.8759 & 0.4532 & 5.03 \\\\', '\tCytomegalovirus & 3222 & 0.8759 & 0.4532 & 5.03 \\\\\\\\'),
    ('Lymphocryptovirus (EBV) & 1795 & 0.9077 & 0.6329 & 3.42 \\\\', '\tLymphocryptovirus (EBV) & 1795 & 0.9077 & 0.6329 & 3.42 \\\\\\\\'),
    ('Enterovirus & 764 & 0.8642 & 0.6193 & 4.83 \\\\', '\tEnterovirus & 764 & 0.8642 & 0.6193 & 4.83 \\\\\\\\'),
]
# The above are tricky with escaping. Instead, target the exact raw lines ending in single backslash.
# Find lines with these genus values and no preceding backslash on the terminator.
lines = t.split('\n')
for i, l in enumerate(lines):
    if '5.03 \\\r' in l or '5.03 \\\n' in l or l.rstrip().endswith('5.03 \\'):
        lines[i] = l.replace('5.03 \\', '5.03 \\\\')
    if '3.42 \\' in l and '1795' in l and l.rstrip().endswith('3.42 \\'):
        lines[i] = l.replace('3.42 \\', '3.42 \\\\')
    if '4.83 \\' in l and '764' in l and l.rstrip().endswith('4.83 \\'):
        lines[i] = l.replace('4.83 \\', '4.83 \\\\')
t = '\n'.join(lines)
open(tabs_path, 'w', encoding='utf-8').write(t)
print('fixed genus rows')

# verify rows now end with \\
for i, l in enumerate(t.split('\n')):
    ls = l.strip()
    if '&' in ls and not ls.startswith('\\') and 'Cytomegalovirus' in ls or 'Lymphocryptovirus' in ls or 'Enterovirus & 764' in ls:
        print(f'  {i+1}:', repr(ls))