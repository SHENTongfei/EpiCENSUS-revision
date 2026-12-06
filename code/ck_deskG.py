# -*- coding: utf-8 -*-
import re, os
desk = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS'
# check bibtex log + bbl
bib = open(r'C:\EpiPrev\code\deskF2.log', encoding='utf-8', errors='replace').read()
print('=== bibtex log ===')
print(bib[:800])
bbl = os.path.join(desk, 'main.bbl')
print('\nbbl exists:', os.path.exists(bbl))
if os.path.exists(bbl):
    print('bbl items:', len(re.findall(r'\\bibitem', open(bbl, encoding='utf-8').read())))
# check final G2 log for undefined citations
for lg in ['deskG1', 'deskG2']:
    p = r'C:\EpiPrev\code\\' + lg + '.log'
    if os.path.exists(p):
        t = open(p, encoding='utf-8', errors='replace').read()
        undef = [l.strip()[:110] for l in t.split('\n') if 'Citation' in l and 'undefined' in l.lower()]
        pages = re.findall(r'Output written on \S+ \((\d+) page', t)
        errs = len([l for l in t.split('\n') if re.search(r'(! |Emergency)', l)])
        print(f'{lg}: pages={pages} undefined_cit={len(undef)} errors={errs}')
# final pdf
pdf = os.path.join(desk, 'main.pdf')
print('\nfinal main.pdf:', os.path.exists(pdf), round(os.path.getsize(pdf)/1e6,2) if os.path.exists(pdf) else '', 'MB')