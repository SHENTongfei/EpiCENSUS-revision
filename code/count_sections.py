# -*- coding: utf-8 -*-
import re

path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

# Count by section
sections = {
    'Introduction': (text.find(r'\section{Introduction}'), text.find(r'\section{Results}')),
    'Results': (text.find(r'\section{Results}'), text.find(r'\section{Discussion}')),
    'Discussion': (text.find(r'\section{Discussion}'), text.find(r'\section{Materials and methods}')),
    'Methods': (text.find(r'\section{Materials and methods}'), text.find(r'\section{Conclusion}')),
    'Conclusion': (text.find(r'\section{Conclusion}'), len(text)),
}

out = []
total_citep = 0
total_ref = 0
total_eq = 0
for name, (s1, s2) in sections.items():
    if s1 < 0 or s2 < 0:
        out.append(f'{name}: NOT FOUND')
        continue
    sec = text[s1:s2]
    cites = re.findall(r'\\citep\{[^}]+\}', sec)
    refs = re.findall(r'\\ref\{[^}]+\}', sec)
    eqs = len(re.findall(r'(?:\\begin\{equation|\\label\{eq:)', sec))
    total_citep += len(cites)
    total_ref += len(refs)
    total_eq += eqs
    keys = set()
    for c in cites:
        for k in c.replace('\\citep{','').replace('}','').split(','):
            k = k.strip()
            if k:
                keys.add(k)
    out.append(f'{name}: citep={len(cites)}, unique_keys={len(keys)}, ref={len(refs)}, eq={eqs}')

# Overall
all_cites = re.findall(r'\\citep\{[^}]+\}', text)
all_keys = set()
for c in all_cites:
    for k in c.replace('\\citep{','').replace('}','').split(','):
        k = k.strip()
        if k:
            all_keys.add(k)

bib_path = r'C:\EpiPrev\manuscript\refs\references.bib'
with open(bib_path, 'r', encoding='utf-8') as f:
    bib = f.read()
bib_keys = set(re.findall(r'@\w+\{([^,]+),', bib))
invalid = all_keys - bib_keys

out.append(f'\nTOTALS:')
out.append(f'  Total citep: {total_citep}')
out.append(f'  Unique keys: {len(all_keys)}')
out.append(f'  Total ref: {total_ref}')
out.append(f'  Equations: {total_eq}')
out.append(f'  Invalid: {len(invalid)}')
if invalid:
    for k in sorted(invalid):
        out.append(f'    INVALID: {k}')

with open(r'C:\EpiPrev\code\section_counts.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
print('\n'.join(out))
