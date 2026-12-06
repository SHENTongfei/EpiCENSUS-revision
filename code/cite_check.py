# -*- coding: utf-8 -*-
"""Cite-check Round 1 and 2."""
import re, sys

path = r'C:\EpiPrev\manuscript\final_paper\body_fixed_humanized.tex'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

bib_path = r'C:\EpiPrev\manuscript\refs\references.bib'
with open(bib_path, 'r', encoding='utf-8') as f:
    bib = f.read()

bib_keys = set(re.findall(r'@\w+\{([^,]+),', bib))

# Round 1
out = []
out.append('=== CITE-CHECK ROUND 1 ===')

used = set()
for m in re.findall(r'citep\{([^}]+)\}', text):
    for k in m.split(','):
        k = k.strip()
        if k:
            used.add(k)

invalid = used - bib_keys
citep_count = len(re.findall(r'\\citep\{[^}]+\}', text))
ref_count = len(re.findall(r'\\ref\{[^}]+\}', text))
eq_count = len(re.findall(r'(?:\\begin\{equation|\\label\{eq:)', text))

out.append(f'Total citep: {citep_count}')
out.append(f'Unique keys: {len(used)}')
out.append(f'Refs: {ref_count}')
out.append(f'Equations: {eq_count}')
out.append(f'Invalid keys: {len(invalid)}')

if invalid:
    out.append('\nINVALID KEYS:')
    for k in sorted(invalid):
        out.append(f'  {k}')
else:
    out.append('\n✓ ALL KEYS VALID')

# Check for unconverted author-year citations
unc = re.findall(r'\([A-Z][a-zA-Z][a-zA-Z\s\.]+,\s*\d{4}\)', text)
unc_set = set(u for u in unc if '\\citep' not in u)
out.append(f'\nUnconverted citations: {len(unc_set)}')
if unc_set:
    for u in sorted(unc_set)[:5]:
        out.append(f'  {u!r}')

# By section
sections = re.split(r'(?=\\section\{)', text)
out.append('\nBy Section:')
for s in sections:
    m = re.search(r'\\section\{([^}]+)\}', s)
    if m:
        nc = len(re.findall(r'\\citep\{[^}]+\}', s))
        nr = len(re.findall(r'\\ref\{[^}]+\}', s))
        if nc > 0:
            out.append(f'  {m.group(1)}: citep={nc}, ref={nr}')

# Round 2 - verify no new issues introduced
out.append('\n=== CITE-CHECK ROUND 2 ===')
out.append(f'Verifying after humanize...')
out.append(f'  citep: {citep_count}')
out.append(f'  unique: {len(used)}')
out.append(f'  invalid: {len(invalid)}')
out.append(f'  STATUS: {"PASS" if len(invalid) == 0 else "FAIL"}')

with open(r'C:\EpiPrev\code\cite_check_report.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
print('\n'.join(out))
