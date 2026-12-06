# -*- coding: utf-8 -*-
"""Comprehensive audit of body_fixed.tex."""
import re, sys

body = open(r'C:/EpiPrev/manuscript/final_paper/body_fixed.tex', 'r', encoding='utf-8').read()

out = []

# Section splits
sections = {}
for k in ['Introduction', 'Results', 'Discussion', 'Materials', 'Conclusion']:
    sections[k] = body.index('\\section{' + k + '}')

for k in list(sections.keys())[:-1]:
    nxt = min(v for kk, v in sections.items() if v > sections[k])
    seg = body[sections[k]:nxt]
    calls = len(re.findall(r'\\cite(p|)\{[^}]+\}', seg))
    keys = set()
    for m in re.finditer(r'\\cite(?:p)?\{([^}]+)\}', seg):
        for ki in m.group(1).split(','):
            ki = ki.strip()
            if ki: keys.add(ki)
    out.append('%s: %d calls, %d unique keys' % (k, calls, len(keys)))

# Phantom panels
phantoms = []
for p in ['Fig 6M', 'Fig 7K', 'Fig 7L', 'Fig 5L', 'Figure 6M', 'Figure 7K', 'Figure 7L', 'Figure 5L']:
    if p in body:
        phantoms.append(p)

# Ref usage
refs = re.findall(r'\\ref\{([^}]+)\}', body)
fig_refs = sorted(set(r for r in refs if r.startswith('fig:')))
tab_refs = sorted(set(r for r in refs if r.startswith('tab:')))

# Plain figure mentions
plain_fig = re.findall(r'Figure\s+\d+[A-Z]*', body)
plain_fig_unique = sorted(set(plain_fig))

out.append('')
out.append('=== SUMMARY ===')
out.append('Phantom panels: ' + str(phantoms) if phantoms else 'No phantom panels found')
out.append('Total \\ref count: ' + str(len(refs)))
out.append('Fig refs: ' + str(fig_refs))
out.append('Tab refs: ' + str(tab_refs))
out.append('Plain Figure mentions (first 10): ' + str(plain_fig_unique[:10]))
out.append('Total plain Figure mentions: ' + str(len(plain_fig_unique)))

sys.stdout.write('\n'.join(out))
