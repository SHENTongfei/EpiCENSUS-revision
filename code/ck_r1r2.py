# -*- coding: utf-8 -*-
import re
# r1 = first pdflatex, r2 = bibtex
t = open(r'C:\EpiPrev\code\r1.log', encoding='utf-8', errors='replace').read()
errs = [l.strip()[:130] for l in t.split('\n') if re.search(r'(! |Error|Emergency|not found|Undefined control)', l, re.IGNORECASE)]
seen=set()
print('=== r1 (first pdflatex) errors ===')
for e in errs:
    if e not in seen: seen.add(e); print(' ', e)
pages = re.findall(r'Output written on \S+ \((\d+) page', t)
print('pages:', pages)
# r2 bibtex
b = open(r'C:\EpiPrev\code\r2.log', encoding='utf-8', errors='replace').read()
print('\n=== r2 (bibtex) ===')
print(b[-500:])