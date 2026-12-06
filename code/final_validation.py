# -*- coding: utf-8 -*-
import re, sys

path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()
bib_path = r'C:\EpiPrev\manuscript\refs\references.bib'
with open(bib_path, 'r', encoding='utf-8') as f:
    bib = f.read()

bib_keys = set(re.findall(r'@\w+\{([^,]+),', bib))
used = set()
for m in re.findall(r'citep\{([^}]+)\}', text):
    for k in m.split(','):
        k = k.strip()
        if k:
            used.add(k)
invalid = used - bib_keys

sections = re.split(r'(?=\\section\{)', text)
out = []
out.append(f'Total citep: {len(re.findall(r"\\citep\{[^}]+\}", text))}')
out.append(f'Unique: {len(used)}')
out.append(f'Refs: {len(re.findall(r"\\ref\{[^}]+\}", text))}')
out.append(f'Equations: {len(re.findall(r"(?:\\begin\{equation|\\label\{eq:)", text))}')
out.append(f'Invalid: {len(invalid)}')
if invalid:
    for k in sorted(invalid):
        out.append(f'  INVALID: {k}')
for s in sections:
    m = re.search(r'\\section\{([^}]+)\}', s)
    if m:
        nc = len(re.findall(r'\\citep\{[^}]+\}', s))
        nr = len(re.findall(r'\\ref\{[^}]+\}', s))
        if nc > 0:
            out.append(f'  {m.group(1)}: citep={nc}, ref={nr}')

# Check unconverted
unc = re.findall(r'\([A-Z][a-zA-Z][a-zA-Z\s\.]+,\s*\d{4}\)', text)
unc_set = set(u for u in unc if '\\citep' not in u)
out.append(f'Unconverted: {len(unc_set)}')

with open(r'C:\EpiPrev\code\final_validation.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
print('\n'.join(out))
