# -*- coding: utf-8 -*-
"""Final citation surgery + full recompile + cite-check + copy."""
import re, os, shutil, subprocess
p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
bib = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib', encoding='utf-8').read()

# check titles of candidate additions
for k in ['Strobl200884', 'Zhao2020118', 'Vradi202361', 'Shin202048']:
    m = re.search(r'@\w+\{' + re.escape(k) + r',(.*?)\n\}', bib, re.DOTALL)
    t = re.search(r'title\s*=\s*\{([^}]{0,70})', m.group(1)) if m else None
    print(k, '=>', t.group(1) if t else '?')

t = open(p, encoding='utf-8').read()
# remove He/Senior from the three groups
for old, new in [
    ('Crotty2015tfh,Vaccine2020correlates,Szklarczyk202297,DallaTorre2024110,Brandes2022106,HeKaiming201602,Senior202059,Pardias201806',
     'Crotty2015tfh,Vaccine2020correlates,Szklarczyk202297,DallaTorre2024110,Brandes2022106,Zhao2020118,Pardias201806'),
    ('Pollard2021vaccinology,Vaccine2020correlates,Planas2021125,Szklarczyk202297,DallaTorre2024110,Brandes2022106,HeKaiming201602,Senior202059',
     'Pollard2021vaccinology,Vaccine2020correlates,Planas2021125,Szklarczyk202297,DallaTorre2024110,Brandes2022106,Zhao2020118'),
    ('Edwards2019144,Matijai2020133,Nayfach2021140,Szklarczyk202297,DallaTorre2024110,Planas2021125,Brandes2022106,HeKaiming201602,Senior202059',
     'Edwards2019144,Matijai2020133,Nayfach2021140,Szklarczyk202297,DallaTorre2024110,Planas2021125,Brandes2022106'),
]:
    n = t.count(old)
    t = t.replace(old, new)
    print('group surgery:', n)
# add Strobl200884 alongside 200783
t = t.replace('\\citep{Strobl200783}', '\\citep{Strobl200783,Strobl200884}')
open(p, 'w', encoding='utf-8').write(t)

used = set(k.strip() for m in re.findall(r'citep\{([^}]+)\}', t) for k in m.split(',') if k.strip())
bk = set(re.findall(r'@\w+\{([^,]+),', bib))
print('unique keys:', len(used), '| invalid:', sorted(used - bk) or 0)
print('He/Senior gone:', 'HeKaiming201602' not in used and 'Senior202059' not in used)

# ---- full recompile ----
os.chdir(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers')
for f in ['main.aux', 'main.bbl', 'main.blg', 'main.out', 'main.log', 'main.pdf']:
    if os.path.exists(f):
        os.remove(f)
for i, args in enumerate([['pdflatex', '-interaction=nonstopmode', 'main.tex'],
                          ['bibtex', 'main'],
                          ['pdflatex', '-interaction=nonstopmode', 'main.tex'],
                          ['pdflatex', '-interaction=nonstopmode', 'main.tex']]):
    r = subprocess.run(args, capture_output=True, text=True)
log = open('main.log', encoding='utf-8', errors='replace').read()
pages = re.findall(r'Output written on \S+ \((\d+) page', log)
undef = [l for l in log.split('\n') if 'undefined' in l.lower() and ('Citation' in l or 'Reference' in l)]
errs = [l for l in log.split('\n') if re.search(r'(! |Emergency)', l)]
blg = open('main.blg', encoding='utf-8', errors='replace').read()
bwarn = [l for l in blg.split('\n') if 'Warning' in l or 'error' in l.lower()]
print('FINAL: pages', pages, '| undef', len(undef), '| errors', len(errs), '| bibtex warns', len(bwarn))

pdf = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.pdf'
shutil.copy(pdf, r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\EpiCENSUS_main.pdf')
print('delivered:', round(os.path.getsize(pdf)/1e6, 2), 'MB')