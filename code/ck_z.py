# -*- coding: utf-8 -*-
import re, os
# z1 first pdflatex
t = open(r'C:\EpiPrev\code\z1.log', encoding='utf-8', errors='replace').read()
pages = re.findall(r'Output written on \S+ \((\d+) page', t)
errs = [l.strip()[:130] for l in t.split('\n') if re.search(r'(! |Emergency)', l)]
print('z1 pages:', pages, 'errors:', len(errs))
seen=set()
for e in errs[:8]:
    if e not in seen: seen.add(e); print('  ', e)
# z2 bibtex full
b = open(r'C:\EpiPrev\code\z2.log', encoding='utf-8', errors='replace').read()
print('\n=== z2 bibtex FULL ===')
print(b[-900:])