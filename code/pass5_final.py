# -*- coding: utf-8 -*-
"""Pass 5 final touches + full recompile + verify + deliver."""
import re, os, shutil, subprocess
p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
t = open(p, encoding='utf-8').read()
log = []
def F(old, new, tag):
    global t
    if old in t:
        t = t.replace(old, new, 1); log.append('OK   ' + tag)
    else:
        log.append('MISS ' + tag)

F('Restricting to the 171 segments with at least 40 variants, a within-segment five-fold model, trained only on variants of the same segment, ranks held-out variants of that segment with median AUROC 0.9271',
  'Within the 171 segments with at least 40 variants, a within-segment five-fold model trained only on variants of the same segment ranks held-out variants with median AUROC 0.9271',
  'P5a restricting dangle')
F('(Figure \\ref{fig:fig7}G), and the MyImm rule set is similarly compact (Figure \\ref{fig:fig7}G).',
  '(Figure \\ref{fig:fig7}G); the MyImm rule set is similarly compact.',
  'P5b dup 7G')
F(', explaining simultaneously why the model transfers across cohorts', ', explaining why the model transfers across cohorts', 'P5c simultaneously')

open(p, 'w', encoding='utf-8').write(t)
print('\n'.join(log))

# ---- final recompile ----
os.chdir(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers')
for f in ['main.aux', 'main.bbl', 'main.blg', 'main.out', 'main.log', 'main.pdf']:
    if os.path.exists(f):
        os.remove(f)
for args in [['pdflatex', '-interaction=nonstopmode', 'main.tex'],
             ['bibtex', 'main'],
             ['pdflatex', '-interaction=nonstopmode', 'main.tex'],
             ['pdflatex', '-interaction=nonstopmode', 'main.tex']]:
    subprocess.run(args, capture_output=True, text=True)
logf = open('main.log', encoding='utf-8', errors='replace').read()
pages = re.findall(r'Output written on \S+ \((\d+) page', logf)
undef = [l for l in logf.split('\n') if 'undefined' in l.lower() and ('Citation' in l or 'Reference' in l)]
errs = [l for l in logf.split('\n') if re.search(r'(! |Emergency)', l)]
blg = open('main.blg', encoding='utf-8', errors='replace').read()
bwarn = [l for l in blg.split('\n') if 'Warning' in l or 'error' in l.lower()]
print('FINAL: pages', pages, '| undef', len(undef), '| errors', len(errs), '| bibtex warns', len(bwarn))

# cite-check final
bib = open('references.bib', encoding='utf-8').read()
bk = set(re.findall(r'@\w+\{([^,]+),', bib))
used = set(k.strip() for m in re.findall(r'citep\{([^}]+)\}', t) for k in m.split(',') if k.strip())
print('unique keys:', len(used), '| invalid:', sorted(used - bk) or 0)
print('?? in tex:', '??' in t)

pdf = 'main.pdf'
shutil.copy(pdf, r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\EpiCENSUS_main.pdf')
print('delivered:', round(os.path.getsize(pdf)/1e6, 2), 'MB')