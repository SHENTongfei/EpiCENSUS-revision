# -*- coding: utf-8 -*-
import re

body = open(r'C:/EpiPrev/manuscript/final_paper/body_fixed.tex', 'r', encoding='utf-8').read()
tables = open(r'C:/Users/TS/Desktop/Frontiers_Immunology_Manuscript/EpiCENSUS/tables.tex', 'r', encoding='utf-8').read()
main = open(r'C:/Users/TS/Desktop/Frontiers_Immunology_Manuscript/EpiCENSUS/main.tex', 'r', encoding='utf-8').read()

out = []

# Check dashes in body
dashes_body = body.count('--')
out.append(f'Dashes in body: {dashes_body}')
for i, line in enumerate(body.split('\n'), 1):
    if '--' in line and '\\cite' not in line and '\\section' not in line:
        out.append(f'  BODY L{i}: {line.strip()[:80]}')

# Check dashes in tables
dashes_tables = tables.count('--')
out.append(f'Dashes in tables: {dashes_tables}')
for i, line in enumerate(tables.split('\n'), 1):
    if '--' in line:
        out.append(f'  TBL L{i}: {line.strip()[:100]}')

# Check Table 2
m = re.search(r'\\begin\{table\}.*?\\label\{tab:headline\}.*?\\end\{table\}', tables, re.DOTALL)
if m:
    out.append('Table 2: FOUND')
    out.append(m.group()[:300])
else:
    out.append('Table 2: NOT FOUND')
    for m2 in re.finditer(r'\\label\{([^}]+)\}', tables):
        out.append(f'  Label: {m2.group(1)}')

# Check main.tex cite count
cite_main = len(re.findall(r'\\cite(?:p)?\{[^}]+\}', main))
ref_main = len(re.findall(r'\\ref\{[^}]+\}', main))
out.append(f'Main.tex: cites={cite_main} refs={ref_main}')

# Check body_fixed cite count
cite_body = len(re.findall(r'\\cite(?:p)?\{[^}]+\}', body))
all_keys = set()
for m3 in re.finditer(r'\\cite(?:p)?\{([^}]+)\}', body):
    for k in m3.group(1).split(','):
        k = k.strip()
        if k: all_keys.add(k)
out.append(f'Body: cites={cite_body} unique_keys={len(all_keys)}')

# Per-section counts
sections = [
    ('Intro', '\\section{Introduction}', '\\section{Results}'),
    ('Results', '\\section{Results}', '\\section{Discussion}'),
    ('Discussion', '\\section{Discussion}', '\\section{Materials'),
    ('Methods', '\\section{Materials and methods}', '\\section{Conclusion}'),
    ('Conclusion', '\\section{Conclusion}', None),
]
for name, start, end in sections:
    si = body.index(start)
    ei = body.index(end) if end else len(body)
    seg = body[si:ei]
    n = len(re.findall(r'\\cite(?:p)?\{[^}]+\}', seg))
    out.append(f'  {name}: {n} cites')

open(r'C:/EpiPrev/code/debug_output.txt', 'w', encoding='utf-8').write('\n'.join(out))
print('DONE')
