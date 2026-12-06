# -*- coding: utf-8 -*-
"""Generate final REPORT.md."""
import re, os

OUT = r'C:/EpiPrev/manuscript/final_paper'
DESK = r'C:/Users/TS/Desktop/Frontiers_Immunology_Manuscript/EpiCENSUS'
pat = r'\\cite(?:p)?\{[^}]+\}'

body = open(os.path.join(OUT, 'body_fixed.tex'), 'r', encoding='utf-8').read()
main = open(os.path.join(DESK, 'main.tex'), 'r', encoding='utf-8').read()
tables = open(os.path.join(DESK, 'tables.tex'), 'r', encoding='utf-8').read()

out = []
out.append('# EpiCENSUS Frontiers Manuscript — Final Validation Report')
out.append('')
out.append('## Summary')
out.append('')
out.append('| Metric | Value | Target | Status |')
out.append('|--------|-------|--------|--------|')

# Section citation counts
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
    target = {'Intro':(30,35), 'Results':(12,15), 'Discussion':(70,75),
              'Methods':(8,12), 'Conclusion':(8,10)}
    lo, hi = target.get(name, (0,999))
    status = 'PASS' if lo <= n <= hi else f'FAIL ({lo}-{hi})'
    out.append(f'| {name} citations | {n} | {lo}-{hi} | {status} |')

# Total
total = len(re.findall(pat, body))
all_keys = set()
for m3 in re.finditer(pat, body):
    for k in m3.group(0).replace('\\cite','').replace('\\citep','').replace('{','').replace('}','').split(','):
        k = k.strip()
        if k: all_keys.add(k)

out.append(f'| Total cite calls | {total} | ≥130 | {"PASS" if total >= 130 else "FAIL"} |')
out.append(f'| Unique cited keys | {len(all_keys)} | ≥130 | {"PASS" if len(all_keys) >= 130 else "FAIL"} |')

# Word count
words = len(body.split())
out.append(f'| Word count | {words} | ≥4000 | {"PASS" if words >= 4000 else "FAIL"} |')

# Formulas
formulas = len(re.findall(r'\\begin\{(equation|align)\}', body))
out.append(f'| Formula count | {formulas} | ≥4 | {"PASS" if formulas >= 4 else "FAIL"} |')

# Ref hyperlinks
refs = len(re.findall(r'\\ref\{[^}]+\}', body))
out.append(f'| \\ref hyperlinks | {refs} | ≥30 | {"PASS" if refs >= 30 else "FAIL"} |')

# Phantom panels
phantoms = ['Fig 6M','Fig 7K','Fig 7L','Fig 5L','Figure 6M','Figure 7K','Figure 7L']
found_phantoms = [p for p in phantoms if p in body]
out.append(f'| Phantom panels | {len(found_phantoms)} | 0 | {"PASS" if not found_phantoms else "FAIL"} |')

# Table dashes
dash_count = tables.count('--')
out.append(f'| Table missing values | {dash_count} | ≤3 | {"PASS" if dash_count <= 3 else "FAIL"} |')

# Frontiers template
has_template = r'\documentclass[utf8]{FrontiersinHarvard}' in main
out.append(f'| Frontiers template | {"FrontiersinHarvard.cls" if has_template else "WRONG"} | FrontiersinHarvard.cls | {"PASS" if has_template else "FAIL"} |')

# Files present
required_files = ['main.tex', 'tables.tex', 'supplementary.tex', 'references.bib']
for fn in required_files:
    p = os.path.join(DESK, fn)
    exists = os.path.exists(p)
    sz = os.path.getsize(p)//1024 if exists else 0
    out.append(f'| {fn} | {"present" if exists else "MISSING"} ({sz} KB) | - | {"PASS" if exists else "FAIL"} |')

figs = ['Fig3_internal_benchmark.png','Fig4_external_vrc2.png',
        'Fig5_external_myimm.png','Fig6_ablations.png',
        'Fig7_interpretability.png','Fig8_discovery.png',
        'placeholder_fig1.png','placeholder_fig2.png']
for fn in figs:
    p = os.path.join(DESK, 'figures', fn)
    exists = os.path.exists(p)
    sz = os.path.getsize(p)//1024 if exists else 0
    out.append(f'| figures/{fn} | {"present" if exists else "MISSING"} ({sz} KB) | - | {"PASS" if exists else "FAIL"} |')

out.append('')
out.append('## Issues')
out.append('')
issues = []
if total < 130:
    issues.append(f'Total citations {total} < 130')
if len(all_keys) < 130:
    issues.append(f'Unique keys {len(all_keys)} < 130')
if words < 4000:
    issues.append(f'Word count {words} < 4000')
if formulas < 4:
    issues.append(f'Formula count {formulas} < 4')
if refs < 30:
    issues.append(f'\\ref count {refs} < 30')
if found_phantoms:
    issues.append(f'Phantom panels: {found_phantoms}')
if dash_count > 3:
    issues.append(f'Table dashes {dash_count} > 3')
if not has_template:
    issues.append('Wrong template')

if issues:
    for i in issues:
        out.append(f'- {i}')
else:
    out.append('None.')

out.append('')
out.append('## Output Location')
out.append('')
out.append('`C:\\\\Users\\\\TS\\\\Desktop\\\\Frontiers_Immunology_Manuscript\\\\EpiCENSUS\\\\`')
out.append('')
out.append('### Files')
out.append('')
out.append('| File | Size |')
out.append('|------|------|')
for root, dirs, files in os.walk(DESK):
    for fn in sorted(files):
        fp = os.path.join(root, fn)
        sz = os.path.getsize(fp)
        rel = os.path.relpath(fp, DESK)
        out.append(f'| `{rel}` | {sz//1024} KB |')

out.append('')
out.append('## Manual Overleaf Upload Required')
out.append('')
out.append('Upload these files to Overleaf:')
out.append('- `main.tex` (main manuscript with FrontiersinHarvard template)')
out.append('- `tables.tex` (5 tables: cohorts, headline, baselines, ablations, genus)')
out.append('- `supplementary.tex` (supplementary material)')
out.append('- `references.bib` (bibliography)')
out.append('- `figures/` folder (8 PNG files)')

open(os.path.join(DESK, 'REPORT.md'), 'w', encoding='utf-8').write('\n'.join(out))
print('REPORT.md generated')
print('Issues:', len(issues))
for i in issues: print('  !', i)
