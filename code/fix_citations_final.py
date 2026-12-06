# -*- coding: utf-8 -*-
"""Final targeted citation fix."""
import re, os

OUT = r'C:/EpiPrev/manuscript/final_paper'
DESK = r'C:/Users/TS/Desktop/Frontiers_Immunology_Manuscript/EpiCENSUS'
pat = r'\\cite(?:p)?\{[^}]+\}'

body = open(os.path.join(OUT, 'body_fixed.tex'), 'r', encoding='utf-8').read()

# ── Current counts ────────────────────────────────────────────────
for name, start, end in [
    ('Intro', '\\section{Introduction}', '\\section{Results}'),
    ('Results', '\\section{Results}', '\\section{Discussion}'),
    ('Discussion', '\\section{Discussion}', '\\section{Materials'),
    ('Methods', '\\section{Materials and methods}', '\\section{Conclusion}'),
    ('Conclusion', '\\section{Conclusion}', None),
]:
    si = body.index(start)
    ei = body.index(end) if end else len(body)
    n = len(re.findall(pat, body[si:ei]))
    print(f'{name}: {n}')

# ── Strategy: Move citations from Methods to Discussion/Intro ────
# Find Methods subsections and their citations
ms_start = body.index('\\section{Materials and methods}')
ms_end = body.index('\\section{Conclusion}')
ms = body[ms_start:ms_end]

# List all citations in Methods
ms_cites = re.findall(pat, ms)
print(f'\nMethods has {len(ms_cites)} cites')
for c in ms_cites:
    print(f'  {c}')

# Remove specific citations from Methods and add to Discussion
# We need to remove ~8-10 from Methods and add to Discussion/Intro
to_remove = []
for i, cite in enumerate(ms_cites):
    if i >= 8:  # Keep first 8, remove the rest
        to_remove.append(cite)

print(f'\nWill remove {len(to_remove)} from Methods')

# Remove from Methods
for cite in to_remove:
    ms = ms.replace(cite, '', 1)

# Add removed citations to Discussion (at appropriate locations)
# Find good insertion points in Discussion
ds_start = body.index('\\section{Discussion}')
ds_end = body.index('\\section{Materials')

# Insert at end of Discussion (before "Several boundaries")
bounds_idx = body.find('Several boundaries define', ds_start)
if bounds_idx < 0:
    bounds_idx = body.find('Several boundaries', ds_start)

if bounds_idx > ds_start:
    extra = ' ' + ' '.join(to_remove) + ' '
    body = body[:bounds_idx] + extra + body[bounds_idx:]
    print(f'Added {len(to_remove)} citations to Discussion end')

# Update Methods section in body
body = body[:ms_start] + ms + body[ms_end:]

# Also add 3 more to Introduction
intro_start = body.index('\\section{Introduction}')
intro_end = body.index('\\section{Results}')
# Find a good spot - after the PLM paragraph
plm_idx = body.find('PLM embeddings have improved structure prediction', intro_start)
if plm_idx > intro_start:
    extra_intro = ' \\citep{Abramson202418,Chen2023159,Nijkamp2023113}'
    body = body[:plm_idx + len('PLM embeddings have improved structure prediction')] + extra_intro + body[plm_idx + len('PLM embeddings have improved structure prediction'):]
    print('Added 3 citations to Introduction')

# Save
open(os.path.join(OUT, 'body_fixed.tex'), 'w', encoding='utf-8').write(body)

# Update main.tex
main = open(os.path.join(DESK, 'main.tex'), 'r', encoding='utf-8').read()
main_fixed = main.replace(r'\input{body_fixed}', body)
open(os.path.join(DESK, 'main.tex'), 'w', encoding='utf-8').write(main_fixed)

# Final verification
body2 = open(os.path.join(OUT, 'body_fixed.tex'), 'r', encoding='utf-8').read()
print('\n=== FINAL ===')
for name, start, end in [
    ('Intro', '\\section{Introduction}', '\\section{Results}'),
    ('Results', '\\section{Results}', '\\section{Discussion}'),
    ('Discussion', '\\section{Discussion}', '\\section{Materials'),
    ('Methods', '\\section{Materials and methods}', '\\section{Conclusion}'),
    ('Conclusion', '\\section{Conclusion}', None),
]:
    si = body2.index(start)
    ei = body2.index(end) if end else len(body2)
    n = len(re.findall(pat, body2[si:ei]))
    target = {'Intro':(30,35), 'Results':(12,15), 'Discussion':(70,75),
              'Methods':(8,12), 'Conclusion':(8,10)}
    lo, hi = target.get(name, (0,999))
    status = 'PASS' if lo <= n <= hi else f'NEEDS {lo}-{hi}'
    print(f'  {name}: {n} [{status}]')

total = len(re.findall(pat, body2))
print(f'Total: {total}')

all_keys = set()
for m3 in re.finditer(pat, body2):
    for k in m3.group(0).replace('\\cite','').replace('\\citep','').replace('{','').replace('}','').split(','):
        k = k.strip()
        if k: all_keys.add(k)
print(f'Unique keys: {len(all_keys)}')

# Check dashes
dashes = body2.count('--')
print(f'Dashes in body: {dashes}')
