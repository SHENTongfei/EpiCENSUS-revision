# -*- coding: utf-8 -*-
"""Health check after revision passes."""
import re, os
t = open(r'C:\EpiPrev\code\i4.log', encoding='utf-8', errors='replace').read()
pages = re.findall(r'Output written on \S+ \((\d+) page', t)
undef = [l for l in t.split('\n') if 'undefined' in l.lower() and ('Citation' in l or 'Reference' in l)]
errs = [l for l in t.split('\n') if re.search(r'(! |Emergency)', l)]
b = open(r'C:\EpiPrev\code\i2.log', encoding='utf-8', errors='replace').read()
warns = [l for l in b.split('\n') if 'Warning' in l or 'error' in l.lower()]
print('pages:', pages, '| undef:', len(undef), '| errors:', len(errs), '| bibtex warns:', len(warns))
# unique cites now
main = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex', encoding='utf-8').read()
bib = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib', encoding='utf-8').read()
bk = set(re.findall(r'@\w+\{([^,]+),', bib))
used = set(k.strip() for m in re.findall(r'citep\{([^}]+)\}', main) for k in m.split(',') if k.strip())
inv = used - bk
print('unique keys:', len(used), '| invalid:', sorted(inv) if inv else 0)
for k in ['Aghanim202072','Long2020116','Long2020117','Guo2020120','Bateman2024102','Belgiu201679','HeKaiming201602','Senior202059','Vaswani201701','HeKaiming201503']:
    print(f'  removed-check {k}: {"STILL CITED" if k in used else "gone"}')
for k in ['Virtanen202071','Walt201478','Cutler200781','Strobl200783','Temmam2022128','Yadegar2024131','Merchant2023103','Johnson201987']:
    print(f'  added-check {k}: {"cited" if k in used else "MISSING"}')
print('Ethics statement:', 'Ethics statement' in main)
print('Data availability:', 'Data availability' in main)