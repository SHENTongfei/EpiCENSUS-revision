# -*- coding: utf-8 -*-
"""Final gate: health + locate floats + render every float page + copy PDF."""
import re, os, shutil, subprocess, glob
t = open(r'C:\EpiPrev\code\h4.log', encoding='utf-8', errors='replace').read()
pages = re.findall(r'Output written on \S+ \((\d+) page', t)
undef = [l for l in t.split('\n') if 'undefined' in l.lower() and ('Citation' in l or 'Reference' in l)]
errs = [l for l in t.split('\n') if re.search(r'(! |Emergency)', l)]
b = open(r'C:\EpiPrev\code\h2.log', encoding='utf-8', errors='replace').read()
warns = [l for l in b.split('\n') if 'Warning' in l or 'error' in l.lower()]
print('pages:', pages, '| undef:', len(undef), '| errors:', len(errs), '| bibtex warns:', len(warns))

pdf = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.pdf'
shutil.copy(pdf, r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\EpiCENSUS_main.pdf')
print('copied:', round(os.path.getsize(pdf)/1e6, 2), 'MB')

d = r'C:\EpiPrev\code\pages'
for f in glob.glob(os.path.join(d, 'pg-*.png')):
    os.remove(f)
subprocess.run(['pdftoppm', '-png', '-r', '80', pdf, os.path.join(d, 'pg')], check=True)
subprocess.run(['pdftotext', pdf, os.path.join(d, 'all.txt')], check=False)
txt = open(os.path.join(d, 'all.txt'), encoding='utf-8', errors='replace').read()
pgs = txt.split('\x0c')
floatmap = []
for i, pg in enumerate(pgs, 1):
    m = re.findall(r'Figure (\d)\.', pg)
    tabs = re.findall(r'Table (\d)\.', pg)
    if m or tabs:
        floatmap.append((i, m, tabs))
        print(f'  page {i}: fig={m} tab={tabs}')
print('float pages done')
