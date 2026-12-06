# -*- coding: utf-8 -*-
import re, os
desk = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers'
pdf = os.path.join(desk, 'main.pdf')
print('PDF exists:', os.path.exists(pdf))
if os.path.exists(pdf):
    print('size MB:', round(os.path.getsize(pdf)/1e6, 2))
# check fp4 log (final pass)
t = open(r'C:\EpiPrev\code\fp4.log', encoding='utf-8', errors='replace').read()
pages = re.findall(r'Output written on \S+ \((\d+) page', t)
undef = [l.strip()[:110] for l in t.split('\n') if 'Citation' in l and 'undefined' in l.lower()]
errs = [l.strip() for l in t.split('\n') if re.search(r'(! |Emergency)', l)]
print('pages:', pages)
print('undefined citations:', len(undef))
print('errors:', len(errs))
for e in errs[:5]: print('  ', e)
# check bibtex log
bib = open(r'C:\EpiPrev\code\fp2.log', encoding='utf-8', errors='replace').read()
print('\nbibtex log tail:', bib[-200:].strip())
# check bbl
bbl = os.path.join(desk, 'main.bbl')
if os.path.exists(bbl):
    print('bbl items:', len(re.findall(r'\\bibitem', open(bbl, encoding='utf-8').read())))