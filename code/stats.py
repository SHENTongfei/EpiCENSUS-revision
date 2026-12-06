# -*- coding: utf-8 -*-
import re, sys

path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

bib_path = r'C:\EpiPrev\manuscript\refs\references.bib'
with open(bib_path, 'r', encoding='utf-8') as f:
    bib = f.read()

# Stats
citep_count = len(re.findall(r'\\citep\{[^}]+\}', text))
ref_count = len(re.findall(r'\\ref\{[^}]+\}', text))
eq_count = len(re.findall(r'(?:\\begin\{equation|\\label\{eq:)', text))

used = set()
for m in re.findall(r'citep\{([^}]+)\}', text):
    for k in m.split(','):
        k = k.strip()
        if k:
            used.add(k)

bib_keys = set(re.findall(r'@\w+\{([^,]+),', bib))
invalid = used - bib_keys

# Unconverted author-year
unc = re.findall(r'\([A-Z][a-zA-Z][a-zA-Z\s\.]+,\s*\d{4}\)', text)
unc_set = set(unc)

out = []
out.append(f'Total citep: {citep_count}')
out.append(f'Unique keys: {len(used)}')
out.append(f'Refs: {ref_count}')
out.append(f'Equations: {eq_count}')
out.append(f'Invalid keys: {len(invalid)}')
if invalid:
    out.append('INVALID KEYS:')
    for k in sorted(invalid):
        out.append(f'  {k}')
out.append(f'Unconverted author-year: {len(unc_set)}')
for u in unc_set:
    out.append(f'  {u!r}')
out.append(f'Unused bib keys: {len(bib_keys - used)}')

# By section
sections = re.split(r'(?=\\section\{)', text)
for s in sections:
    m = re.search(r'\\section\{([^}]+)\}', s)
    if m:
        nc = len(re.findall(r'\\citep\{[^}]+\}', s))
        nr = len(re.findall(r'\\ref\{[^}]+\}', s))
        if nc > 0 or nr > 0:
            out.append(f'  {m.group(1)}: citep={nc}, ref={nr}')

# Invalid table values check
import re as re2
tables = re2.findall(r'\\begin\{tabular\}(.*?)\\end\{tabular\}', text, re2.DOTALL)
dash_count = sum(t.count('-') for t in tables)
out.append(f'Table dashes (potential missing): ~{dash_count}')

with open(r'C:\EpiPrev\code\stats_out.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))

print('\n'.join(out))
