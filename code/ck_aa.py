# -*- coding: utf-8 -*-
import re, os, shutil
t = open(r'C:\EpiPrev\code\aa4.log', encoding='utf-8', errors='replace').read()
pages = re.findall(r'Output written on \S+ \((\d+) page', t)
undef = [l.strip()[:100] for l in t.split('\n') if 'Citation' in l and 'undefined' in l.lower()]
errs = [l.strip() for l in t.split('\n') if re.search(r'(! |Emergency)', l)]
print('pages:', pages)
print('undefined citations:', len(undef))
print('errors:', len(errs))
b = open(r'C:\EpiPrev\code\aa2.log', encoding='utf-8', errors='replace').read()
warns = [l.strip()[:110] for l in b.split('\n') if 'Warning' in l or 'error' in l.lower()]
print('bibtex warns/errs:', len(warns))
for w in warns: print('  ', w)
pdf = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.pdf'
print('PDF:', os.path.exists(pdf), round(os.path.getsize(pdf)/1e6,2) if os.path.exists(pdf) else 'MB')
# copy to root
if os.path.exists(pdf):
    shutil.copy(pdf, r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\EpiCENSUS_main.pdf')
    print('copied to EpiCENSUS_main.pdf')