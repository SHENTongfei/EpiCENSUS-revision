# -*- coding: utf-8 -*-
"""Deterministic convergence audit: rule-based full-text scan (no eyes needed)."""
import re, os

p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
tex_mtime = os.path.getmtime(p)
pdf = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.pdf'
pdf_mtime = os.path.getmtime(pdf)
print(f'tex newer than pdf: {tex_mtime > pdf_mtime}  (must be False before final compile)')
t = open(p, encoding='utf-8').read()
issues = 0

# 1. double words
for m in re.finditer(r'\b(\w+) \1\b', t, re.IGNORECASE):
    if m.group(1).lower() not in ('that', 'had', 'very'):
        print(f'DOUBLE WORD: "{m.group(0)}"'); issues += 1

# 2. punctuation
for pat, name in [(r'\.\.', 'double period'), (r',,', 'double comma'), (r'\s\.', 'space-period'),
                  (r'\s,', 'space-comma'), (r'\(\s', 'paren-space'), (r'\s\)', 'space-paren')]:
    for m in re.finditer(pat, t):
        # skip legit LaTeX '..' in math or doi
        ctx = t[max(0,m.start()-30):m.end()+20].replace('\n',' ')
        if 'doi' in ctx.lower() or '$' in ctx: continue
        print(f'{name}: ...{ctx}...'); issues += 1

# 3. placeholder leaks
for pat in ['TODO', 'XXX', 'FIXME', '??', 'placeholder']:
    n = t.count(pat)
    if pat == 'placeholder':
        n = len(re.findall(r'placeholder_fig', t))  # 2 legit figure files
        print(f'placeholder figs: {n} (2 expected)')
    elif n:
        print(f'LEAK "{pat}": {n}'); issues += 1

# 4. empty citep groups / dup keys in one group
for m in re.finditer(r'citep\{([^}]+)\}', t):
    keys = [k.strip() for k in m.group(1).split(',')]
    if len(keys) != len(set(keys)):
        print(f'DUP KEYS in citep: {m.group(1)[:80]}'); issues += 1

# 5. labels vs refs
labels = set(re.findall(r'\\label\{([^}]+)\}', t))
for rt in ['fig:', 'tab:', 'eq:', 'sec:']:
    refs = set(re.findall(r'\\ref\{(' + rt + r'[^}]*)\}', t))
    dang = refs - labels
    if dang:
        print(f'DANGLING {rt}refs: {dang}'); issues += 1

# 6. brace balance per caption line
for i, l in enumerate(t.split('\n'), 1):
    if '\\caption{' in l and l.count('{') != l.count('}'):
        print(f'BRACE IMBALANCE line {i}'); issues += 1

# 7. abstract citations (must be 0)
ab = re.search(r'\\begin\{abstract\}(.*?)\\end\{abstract\}', t, re.DOTALL).group(1)
c = len(re.findall(r'\\cite', ab))
if c: print(f'ABSTRACT CITATIONS: {c}'); issues += 1

# 8. number-pair consistency spot checks
pairs = [
    ('0.8917', ['0.8918']), ('0.8751', []), ('0.8474', ['0.8246 strongest']),
    ('+0.18', ['+0.16']), ('roughly 16 AUROC', ['more than 12 AUROC']),
]
for keep, bads in pairs:
    for bad in bads:
        if bad in t:
            print(f'STALE "{bad}" (should be "{keep}")'); issues += 1

# 9. AI tells
for w in ['delve', 'showcase', 'underscore', 'pivotal', 'testament', 'tapestry', 'Furthermore,', 'Moreover,']:
    n = len(re.findall(w, t, re.IGNORECASE))
    if n: print(f'AI-TELL "{w}": {n}'); issues += 1

# 10. em/en dashes
if '---' in t: print('em-dash residue:', t.count('---')); issues += 1

# 11. statement sections once each
for s in ['Conflict of Interest Statement', 'Author Contributions', 'Ethics statement', 'Data availability', 'Funding', 'Acknowledgments']:
    n = t.count('\\section*{' + s + '}')
    if n != 1: print(f'SECTION "{s}" count={n}'); issues += 1

print(f'\nCONVERGENCE AUDIT: {issues} issues')
