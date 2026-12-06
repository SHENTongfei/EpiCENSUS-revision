# -*- coding: utf-8 -*-
import re, os, shutil, subprocess
t = open(r'C:\EpiPrev\code\e4.log', encoding='utf-8', errors='replace').read()
pages = re.findall(r'Output written on \S+ \((\d+) page', t)
undef = [l for l in t.split('\n') if 'undefined' in l.lower() and ('Citation' in l or 'Reference' in l)]
errs = [l for l in t.split('\n') if re.search(r'(! |Emergency)', l)]
b = open(r'C:\EpiPrev\code\e2.log', encoding='utf-8', errors='replace').read()
warns = [l for l in b.split('\n') if 'Warning' in l or 'error' in l.lower()]
print('pages:', pages, '| undef:', len(undef), '| errors:', len(errs), '| bibtex warns:', len(warns))
pdf = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.pdf'
shutil.copy(pdf, r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\EpiCENSUS_main.pdf')
print('PDF copied:', round(os.path.getsize(pdf)/1e6,2), 'MB')
# render page 1
d = r'C:\EpiPrev\code\pages'
subprocess.run(['pdftoppm', '-png', '-r', '110', '-f', '1', '-l', '1', pdf, os.path.join(d, 'p1')], check=True)
print('page1 rendered:', [f for f in os.listdir(d) if f.startswith('p1')])
