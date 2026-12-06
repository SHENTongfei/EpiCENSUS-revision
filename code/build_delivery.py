# -*- coding: utf-8 -*-
"""Inline polished body into the desktop standalone main.tex and produce self-contained PDF."""
import re

desk = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS'
main_path = desk + r'\main.tex'
body_path = r'C:\EpiPrev\manuscript\final_paper\body_fixed_final.tex'

main = open(main_path, encoding='utf-8').read()
body = open(body_path, encoding='utf-8').read()

# Isolate desktop main.tex preamble (up to and incl \maketitle)
mi = main.find('\\maketitle')
if mi < 0:
    raise SystemExit('no maketitle')
preamble = main[:mi + len('\\maketitle')]

# Isolate the tail after \input{tables} (figure captions + bibliography + end)
ti = main.find('\\input{tables}')
if ti < 0:
    raise SystemExit('no input tables')
tail = main[ti:]  # contains \input{tables} ... figures ... \bibliography{references} \end{document}

# Ensure body ends with Funding (has conflict/author/funding) - yes
# Build new main: preamble + polished body + tail
new = preamble + '\n\n' + body.strip() + '\n\n' + tail

open(main_path, 'w', encoding='utf-8').write(new)
print('new desktop main.tex len:', len(new))

# copy polished body as the body version for reference
import shutil
shutil.copy(body_path, desk + r'\body_final.tex')
print('copied body_final.tex')

# compile in desktop folder
import subprocess, os
cwd = desk
r = subprocess.run(['pdflatex', '-interaction=nonstopmode', 'main.tex'], cwd=cwd,
                   capture_output=True, text=True)
print('pdflatex rc:', r.returncode)
r = subprocess.run(['pdflatex', '-interaction=nonstopmode', 'main.tex'], cwd=cwd,
                   capture_output=True, text=True)
rc2 = r.returncode
# bibliography
r = subprocess.run(['bibtex', 'main'], cwd=cwd, capture_output=True, text=True)
print('bibtex rc:', r.returncode)
# two more passes
for _ in range(2):
    r = subprocess.run(['pdflatex', '-interaction=nonstopmode', 'main.tex'], cwd=cwd,
                       capture_output=True, text=True)
print('final pdflatex rc:', r.returncode)
# verify
log = open(cwd + r'\main.log', encoding='utf-8', errors='replace').read()
undef = [l for l in log.split('\n') if 'Citation' in l and 'undefined' in l.lower()]
pages = re.findall(r'Output written on \S+ \((\d+) page', log)
print('desktop PDF pages:', pages, 'undefined citations:', len(undef))
print('PDF exists:', os.path.exists(cwd + r'\main.pdf'))
if os.path.exists(cwd + r'\main.pdf'):
    print('PDF size MB:', round(os.path.getsize(cwd + r'\main.pdf')/1e6, 2))