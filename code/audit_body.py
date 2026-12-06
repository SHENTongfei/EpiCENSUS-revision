# -*- coding: utf-8 -*-
"""Audit body_fixed.tex: citation counts per section, phantom panels, ref usage."""
import re, json

body = open(r'C:/EpiPrev/manuscript/final_paper/body_fixed.tex', 'r', encoding='utf-8').read()

sections = {
    'Intro': ('\\section{Introduction}', '\\section{Results}'),
    'Results': ('\\section{Results}', '\\section{Discussion}'),
    'Discussion': ('\\section{Discussion}', '\\section{Materials'),
    'Methods': ('\\section{Materials', '\\section{Conclusion}'),
    'Conclusion': ('\\section{Conclusion}', None),
}
for name, (start, end) in sections.items():
    if end:
        text = body[body.index(start):body.index(end)]
    else:
        text = body[body.index(start):]
    cites = re.findall(r'\\cite(p|)\{([^}]+)\}', text)
    total = sum(len(c.strip().split(',')) for _, c in cites)
    print(f'{name}: {len(cites)} cite calls, ~{total} unique keys')

# Phantom panels
phantoms = ['Fig 6M', 'Fig 7K', 'Fig 7L', 'Fig 5L', 'Figure 6M', 'Figure 7K', 'Figure 7L', 'Figure 5L']
for p in phantoms:
    if p in body:
        print(f'PHANTOM: {p}')

# Ref usage in body
refs = re.findall(r'\\ref\{([^}]+)\}', body)
fig_refs = [r for r in refs if r.startswith('fig:')]
tab_refs = [r for r in refs if r.startswith('tab:')]
print(f'\\ref count: fig={len(fig_refs)}, tab={len(tab_refs)}')

# Check for "Fig N" without \ref
fig_mentions = re.findall(r'Figure\s+\d+[A-Z]?', body)
print(f'Plain Figure mentions: {fig_mentions[:10]}')

# Check Table 3 values
print('\n--- Table 3 content ---')
t3_start = body.index('Table 3')
t3_end = body.index('Table 4') if 'Table 4' in body else body.index('Ablation')
print(body[t3_start:t3_start+800])
