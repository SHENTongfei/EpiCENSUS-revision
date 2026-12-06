# -*- coding: utf-8 -*-
"""Fresh recompile (ensure PDF == tex), then render all pages for visual check."""
import os, re, shutil, subprocess, glob
os.chdir(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers')
for f in ['main.aux', 'main.bbl', 'main.blg', 'main.out', 'main.log', 'main.pdf']:
    if os.path.exists(f):
        os.remove(f)
for args in [['pdflatex', '-interaction=nonstopmode', 'main.tex'],
             ['bibtex', 'main'],
             ['pdflatex', '-interaction=nonstopmode', 'main.tex'],
             ['pdflatex', '-interaction=nonstopmode', 'main.tex']]:
    subprocess.run(args, capture_output=True, text=True)
log = open('main.log', encoding='utf-8', errors='replace').read()
pages = re.findall(r'Output written on \S+ \((\d+) page', log)
undef = [l for l in log.split('\n') if 'undefined' in l.lower() and ('Citation' in l or 'Reference' in l)]
errs = [l for l in log.split('\n') if re.search(r'(! |Emergency)', l)]
blg = open('main.blg', encoding='utf-8', errors='replace').read()
bwarn = [l for l in blg.split('\n') if 'Warning' in l or 'error' in l.lower()]
print('FRESH COMPILE: pages', pages, '| undef', len(undef), '| errors', len(errs), '| bibtex warns', len(bwarn))
pdf = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.pdf'
shutil.copy(pdf, r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\EpiCENSUS_main.pdf')
print('delivered fresh:', round(os.path.getsize(pdf)/1e6, 2), 'MB')
# render all pages
d = r'C:\EpiPrev\code\pages'
for f in glob.glob(os.path.join(d, '*.png')):
    os.remove(f)
subprocess.run(['pdftoppm', '-png', '-r', '80', pdf, os.path.join(d, 'pg')], check=True)
print('rendered:', len(glob.glob(os.path.join(d, 'pg-*.png'))))
