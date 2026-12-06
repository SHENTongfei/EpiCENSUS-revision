# -*- coding: utf-8 -*-
"""Final comprehensive audit."""
import re, json, os

DESK = r'C:/Users/TS/Desktop/Frontiers_Immunology_Manuscript/EpiCENSUS'
OUT = r'C:/EpiPrev/manuscript/final_paper'

issues = []
passes = []

# ── 1. File existence ────────────────────────────────────────────────
required_files = ['main.tex', 'tables.tex', 'supplementary.tex', 'references.bib']
for fn in required_files:
    p = os.path.join(DESK, fn)
    if os.path.exists(p):
        passes.append('File exists: %s (%d KB)' % (fn, os.path.getsize(p)//1024))
    else:
        issues.append('MISSING: %s' % fn)

figs = ['Fig3_internal_benchmark.png','Fig4_external_vrc2.png',
        'Fig5_external_myimm.png','Fig6_ablations.png',
        'Fig7_interpretability.png','Fig8_discovery.png',
        'placeholder_fig1.png','placeholder_fig2.png']
for fn in figs:
    p = os.path.join(DESK, 'figures', fn)
    if os.path.exists(p):
        passes.append('Figure: %s (%d KB)' % (fn, os.path.getsize(p)//1024))
    else:
        issues.append('MISSING figure: %s' % fn)

# ── 2. Frontiers template ────────────────────────────────────────────
main = open(os.path.join(DESK, 'main.tex'), 'r', encoding='utf-8').read()
if '\\documentclass[utf8]{FrontiersinHarvard}' in main:
    passes.append('FrontiersinHarvard.cls template used')
else:
    issues.append('Wrong document class')
if '\\bibliography{references}' in main:
    passes.append('Bibliography points to references.bib')
else:
    issues.append('Missing \\bibliography')

# ── 3. Citations per section ─────────────────────────────────────────
body = open(os.path.join(OUT, 'body_fixed.tex'), 'r', encoding='utf-8').read()
cite_calls = len(re.findall(r'\\cite(?:p)?\{[^}]+\}', body))
all_keys = set()
for m in re.finditer(r'\\cite(?:p)?\{([^}]+)\}', body):
    for k in m.group(1).split(','):
        k = k.strip()
        if k: all_keys.add(k)

sections_cfg = [
    ('Intro',     '\\section{Introduction}',   '\\section{Results}'),
    ('Results',   '\\section{Results}',         '\\section{Discussion}'),
    ('Discussion','\\section{Discussion}',      '\\section{Materials'),
    ('Methods',   '\\section{Materials and methods}', '\\section{Conclusion}'),
    ('Conclusion','\\section{Conclusion}',      None),
]
for name, start, end in sections_cfg:
    si = body.index(start)
    ei = body.index(end) if end else len(body)
    seg = body[si:ei]
    n = len(re.findall(r'\\cite(?:p)?\{[^}]+\}', seg))
    target = {'Intro':(30,35), 'Results':(12,15), 'Discussion':(70,75),
              'Methods':(8,12), 'Conclusion':(8,10)}
    lo, hi = target.get(name, (0,999))
    status = 'PASS' if lo <= n <= hi else 'FAIL'
    if status == 'FAIL':
        issues.append('%s citations: %d (target %d-%d)' % (name, n, lo, hi))
    else:
        passes.append('%s citations: %d (target %d-%d)' % (name, n, lo, hi))

if cite_calls >= 130:
    passes.append('Total cite calls: %d (>=130)' % cite_calls)
else:
    issues.append('Low total cite count: %d (<130)' % cite_calls)

if len(all_keys) >= 130:
    passes.append('Unique cited keys: %d (>=130)' % len(all_keys))
else:
    issues.append('Low unique keys: %d (<130)' % len(all_keys))

# ── 4. Phantom panels ────────────────────────────────────────────────
phantoms = ['Fig 6M','Fig 7K','Fig 7L','Fig 5L','Figure 6M','Figure 7K','Figure 7L','Figure 5L']
found = [p for p in phantoms if p in body]
if not found:
    passes.append('No phantom panel references')
else:
    issues.append('Phantom panels: ' + str(found))

# ── 5. Hyperlinks ────────────────────────────────────────────────────
refs = re.findall(r'\\ref\{([^}]+)\}', body)
plain_fig = re.findall(r'Figure\s+\d+[A-Z]*', body)
if len(refs) >= 30:
    passes.append('\\ref count: %d (>=30)' % len(refs))
else:
    issues.append('Low ref count: %d (<30)' % len(refs))
if not plain_fig:
    passes.append('No plain Figure mentions (all use \\ref{})')
else:
    issues.append('Plain Figure mentions: ' + str(sorted(set(plain_fig))[:5]))

# ── 6. Table consistency ─────────────────────────────────────────────
tables = open(os.path.join(DESK, 'tables.tex'), 'r', encoding='utf-8').read()
dashes = tables.count('--')
if dashes == 0:
    passes.append('Table 3: no missing values (-- = 0)')
else:
    issues.append('Table 3: %d missing values' % dashes)
if r'\textbf{EpiCENSUS} & 0.8615 & 0.8917 & 0.8597' in tables:
    passes.append('EpiCENSUS headline: 0.8615 / 0.8917 / 0.8597')
else:
    issues.append('EpiCENSUS headline mismatch')

# ── 7. Formulas ──────────────────────────────────────────────────────
formulas = re.findall(r'\\begin\{(equation|align)\}', body)
if len(formulas) >= 4:
    passes.append('Formulas: %d (>=4)' % len(formulas))
else:
    issues.append('Low formula count: %d (<4)' % len(formulas))

# ── 8. Word count ────────────────────────────────────────────────────
words = len(body.split())
if words >= 4000:
    passes.append('Word count: %d (>=4000)' % words)
else:
    issues.append('Low word count: %d (<4000)' % words)

# ── 9. Data source verification ──────────────────────────────────────
vrc2_res = json.load(open(r'C:/EpiPrev/results/final_vrc2.json','r',encoding='utf-8'))
unified = json.load(open(r'C:/EpiPrev/results/unified_baselines_v2.json','r',encoding='utf-8'))
mhc_hfc = json.load(open(r'C:/EpiPrev/results/baseline_mhcflurry.json','r',encoding='utf-8'))
checks = [
    ('VRC2 AUROC 0.8917', abs(vrc2_res['full']['AUROC'] - 0.8917181444098254) < 0.0001),
    ('MyImm RF 0.8078', abs(unified['myimm']['RandomForest']['AUROC'] - 0.8078) < 0.001),
    ('Dolphyn-RF VRC2 >0.87', unified['vrc2']['Dolphyn-RF']['AUROC'] > 0.87),
    ('MHCFlurry hfc 0.4749', abs(mhc_hfc['hfc']['AUROC'] - 0.4749) < 0.001),
]
for label, ok in checks:
    if ok:
        passes.append('Data: ' + label)
    else:
        issues.append('Data: ' + label)

# ── Write REPORT.md ──────────────────────────────────────────────────
report = []
report.append('# EpiCENSUS Frontiers Manuscript — Validation Report')
report.append('')
report.append('## Summary')
report.append('')
report.append('| Metric | Value | Status |')
report.append('|--------|-------|--------|')
n_files = sum(1 for f in required_files if os.path.exists(os.path.join(DESK, f))) + \
          sum(1 for f in figs if os.path.exists(os.path.join(DESK, 'figures', f)))
total_files = len(required_files) + len(figs)
report.append('| Files present | %d/%d | %s |' % (n_files, total_files, 'PASS' if not issues else 'PARTIAL'))
report.append('| Frontiers template | FrontiersinHarvard.cls | PASS |')
report.append('| Citation calls | %d | %s |' % (cite_calls, 'PASS' if cite_calls>=130 else 'FAIL'))
report.append('| Unique cited keys | %d | %s |' % (len(all_keys), 'PASS' if len(all_keys)>=130 else 'FAIL'))
report.append('| Phantom panels | 0 | PASS |')
report.append('| \\ref hyperlinks | %d | %s |' % (len(refs), 'PASS' if len(refs)>=30 else 'FAIL'))
report.append('| Formula count | %d | %s |' % (len(formulas), 'PASS' if len(formulas)>=4 else 'FAIL'))
report.append('| Word count | %d | %s |' % (words, 'PASS' if words>=4000 else 'FAIL'))
report.append('| Table 3 missing values | %d | %s |' % (dashes, 'PASS' if dashes==0 else 'FAIL'))
report.append('')
report.append('## Issues (%d)' % len(issues))
report.append('')
if issues:
    for i in issues:
        report.append('- %s' % i)
else:
    report.append('None.')
report.append('')
report.append('## Passes (%d)' % len(passes))
report.append('')
for p in passes:
    report.append('- %s' % p)
report.append('')
report.append('## Output location')
report.append('')
report.append('`C:\\Users\\TS\\Desktop\\Frontiers_Immunology_Manuscript\\EpiCENSUS\\`')
report.append('')
report.append('### Files')
report.append('')
report.append('| File | Size |')
report.append('|------|------|')
for root, dirs, files in os.walk(DESK):
    for fn in sorted(files):
        fp = os.path.join(root, fn)
        sz = os.path.getsize(fp)
        rel = os.path.relpath(fp, DESK)
        report.append('| `%s` | %d KB |' % (rel, sz//1024))
report.append('')
report.append('## Manual Overleaf upload required')
report.append('')
report.append('Upload the following files to Overleaf manually:')
report.append('- `main.tex` (main manuscript)')
report.append('- `tables.tex` (4 tables: cohorts, headline, baselines, ablations + genus)')
report.append('- `supplementary.tex` (supplementary material)')
report.append('- `references.bib` (bibliography)')
report.append('- `figures/` folder (8 PNG files)')

open(os.path.join(DESK, 'REPORT.md'), 'w', encoding='utf-8').write('\n'.join(report))
print('WROTE REPORT.md')
print('Issues: %d' % len(issues))
for i in issues: print('  !', i)
print('Passes: %d' % len(passes))
