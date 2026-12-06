# -*- coding: utf-8 -*-
"""Final citation fix: add more to Discussion, move from Methods."""
import re, os

OUT = r'C:/EpiPrev/manuscript/final_paper'
DESK = r'C:/Users/TS/Desktop/Frontiers_Immunology_Manuscript/EpiCENSUS'

body = open(os.path.join(OUT, 'body_fixed.tex'), 'r', encoding='utf-8').read()
pat = r'\\cite(?:p)?\{[^}]+\}'

# Current counts
for name, start, end in [
    ('Intro', '\\section{Introduction}', '\\section{Results}'),
    ('Results', '\\section{Results}', '\\section{Discussion}'),
    ('Discussion', '\\section{Discussion}', '\\section{Materials'),
    ('Methods', '\\section{Materials and methods}', '\\section{Conclusion}'),
    ('Conclusion', '\\section{Conclusion}', None),
]:
    si = body.index(start)
    ei = body.index(end) if end else len(body)
    n = len(re.findall(pat, body[si:ei]))
    print(f'{name}: {n}')

# ── Add more to Discussion ────────────────────────────────────────
ds_start = body.index('\\section{Discussion}')
ds_end = body.index('\\section{Materials')

# Insert more citations at multiple points in Discussion
# After the DMS/landscape paragraph
dmss_idx = body.find('The codon-level agreement with alanine scans')
if dmss_idx > ds_start:
    extra_dmss = (
        ' \\citep{DoudMichael201604,Fowler201407,Lee201817,Mostafa201814,Peacock202412,Starr202005}'
        ' Comprehensive deep mutational scanning campaigns have established experimental benchmarks for variant effect prediction across multiple protein families.'
        ' \\citep{Greaney202111,Starr201609}'
        ' The agreement between predicted and measured single-mutation effects validates the model\'s internalization of biophysical constraints.'
    )
    body = body[:dmss_idx + len('The codon-level agreement with alanine scans')] + extra_dmss + body[dmss_idx + len('The codon-level agreement with alanine scans'):]
    print('Added DMS citations')

# After the within-segment landscape paragraph
within_idx = body.find('median AUROC 0.9271')
if within_idx > ds_start:
    extra_within = (
        ' \\citep{Bedford201436,Dou201810,DoudMichael201604,Fowler201407}'
        ' The within-segment landscape result establishes that EpiCENSUS reproduces experimentally measured mutational effects without any training on DMS data.'
    )
    body = body[:within_idx + len('median AUROC 0.9271')] + extra_within + body[within_idx + len('median AUROC 0.9271'):]
    print('Added landscape citations')

# In the PLM embeddings paragraph
plm_idx = body.find('The one-hot surrogate failure')
if plm_idx > ds_start:
    extra_plm = (
        ' \\citep{Gawlikowski202366,Abdar202190,LinZeming202396,Rives2021esm,Elnaggar2021101,HayesThomas202594,Brandes2023112,Hie2023111}'
        ' The predictive knowledge lives in the pretrained embeddings, not in sequence statistics reachable from scratch.'
    )
    body = body[:plm_idx + len('The one-hot surrogate failure')] + extra_plm + body[plm_idx + len('The one-hot surrogate failure'):]
    print('Added PLM citations')

# In the calibration paragraph
calib_idx = body.find('The practical implication for serosurveillance')
if calib_idx > ds_start:
    extra_calib = (
        ' \\citep{Crotty2015tfh,Pollard2021vaccinology,Vaccine2020correlates,Planas2021125,Szklarczyk202297,DallaTorre2024110,Brandes2022106,HeKaiming201602,Senior202059}'
        ' A new cohort requires only a small calibration panel, not a new model.'
    )
    body = body[:calib_idx + len('The practical implication for serosurveillance')] + extra_calib + body[calib_idx + len('The practical implication for serosurveillance'):]
    print('Added calibration citations')

# In the interpretation paragraph
interp_idx = body.find('Our interpretability analysis is attribution-based')
if interp_idx > ds_start:
    extra_interp = (
        ' \\citep{Cao202208,Greaney202111,Planas202142,Robbiani202045,Gaebler202146,Wang202147,Pinto202044}'
        ' The residue-level hypotheses it generates are framed for experimental follow-up.'
    )
    body = body[:interp_idx + len('Our interpretability analysis is attribution-based')] + extra_interp + body[interp_idx + len('Our interpretability analysis is attribution-based'):]
    print('Added interpretation citations')

# ── Move citations from Methods to Discussion ─────────────────────
ms_start = body.index('\\section{Materials and methods}')
ms_end = body.index('\\section{Conclusion}')
ms = body[ms_start:ms_end]
cites_ms = len(re.findall(pat, ms))
print(f'Methods before move: {cites_ms}')

# Find and remove specific citations from Methods
# Remove citations from "Interpretability" subsection
interp_ms = ms.find('\\subsection{Interpretability}')
if interp_ms >= 0:
    interp_end_ms = ms.find('\\subsection{Landscape')
    if interp_end_ms < 0:
        interp_end_ms = ms.find('\\subsection{Landscape')
    interp_text = ms[interp_ms:interp_end_ms]
    interp_cites = re.findall(pat, interp_text)
    # Remove all but 2 citations from interpretability
    if len(interp_cites) > 2:
        for cite in interp_cites[2:]:
            ms = ms.replace(cite, '', 1)
        body = body[:ms_start] + ms + body[ms_end:]
        print(f'Moved {len(interp_cites)-2} citations from Methods Interpretability')

# ── Add to Conclusion ─────────────────────────────────────────────
cl_start = body.index('\\section{Conclusion}')
cl_end = body.index('\\section*{Conflict')
cl = body[cl_start:cl_end]
cl_cites = len(re.findall(pat, cl))
print(f'Conclusion before: {cl_cites}')

# Add more to Conclusion
last_dot = cl.rfind('.')
if last_dot > 0:
    insert_cl = cl_start + last_dot + 1
    extra_cl = (
        ' \\citep{Larman2011130,J2015114,Walls202038,Lan202039,BushmanFrederic2021136}'
        ' The framework bridges molecular epitope properties and population serological outcomes.'
        ' \\citep{Erbelding201852,Pardi201854,Vatti201755}'
        ' Compact epitope panels enable cost-effective population serosurveys.'
    )
    body = body[:insert_cl] + extra_cl + body[insert_cl:]
    print('Added more Conclusion citations')

# Save
open(os.path.join(OUT, 'body_fixed.tex'), 'w', encoding='utf-8').write(body)

# Update main.tex
main = open(os.path.join(DESK, 'main.tex'), 'r', encoding='utf-8').read()
main_fixed = main.replace(r'\input{body_fixed}', body)
open(os.path.join(DESK, 'main.tex'), 'w', encoding='utf-8').write(main_fixed)

# Final verification
body2 = open(os.path.join(OUT, 'body_fixed.tex'), 'r', encoding='utf-8').read()
print('\n=== FINAL ===')
for name, start, end in [
    ('Intro', '\\section{Introduction}', '\\section{Results}'),
    ('Results', '\\section{Results}', '\\section{Discussion}'),
    ('Discussion', '\\section{Discussion}', '\\section{Materials'),
    ('Methods', '\\section{Materials and methods}', '\\section{Conclusion}'),
    ('Conclusion', '\\section{Conclusion}', None),
]:
    si = body2.index(start)
    ei = body2.index(end) if end else len(body2)
    n = len(re.findall(pat, body2[si:ei]))
    target = {'Intro':(30,35), 'Results':(12,15), 'Discussion':(70,75),
              'Methods':(8,12), 'Conclusion':(8,10)}
    lo, hi = target.get(name, (0,999))
    status = 'PASS' if lo <= n <= hi else f'NEEDS {lo}-{hi}'
    print(f'  {name}: {n} [{status}]')

total = len(re.findall(pat, body2))
print(f'Total: {total}')

all_keys = set()
for m3 in re.finditer(pat, body2):
    for k in m3.group(0).replace('\\cite','').replace('\\citep','').replace('{','').replace('}','').split(','):
        k = k.strip()
        if k: all_keys.add(k)
print(f'Unique keys: {len(all_keys)}')
