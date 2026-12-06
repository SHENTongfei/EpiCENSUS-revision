# -*- coding: utf-8 -*-
"""Locate remaining He/Senior cites + final Nature-polish & humanize sweep (style-only)."""
import re
p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
t = open(p, encoding='utf-8').read()

for k in ['HeKaiming201602', 'Senior202059']:
    for m in re.finditer(r'citep\{[^}]*' + k + r'[^}]*\}', t):
        ctx = t[max(0, m.start()-100):m.end()+20].replace('\n', ' ')
        print(f'{k}: ...{ctx[-160:]}')

# ---- Final style sweep (Nature-style + humanizer, style-only) ----
before_words = len(re.sub(r'\\citep\{[^}]*\}', 'C', t).split())
S = [
    (r'\bin order to\b', 'to'),
    (r'\butilize(s|d)?\b', lambda m: 'use' if m.group(0)=='utilize' else ('uses' if m.group(0)=='utilizes' else 'used')),
    (r'\bvery\b ', ''),
    (r'\bsuccessfully\b ', ''),
    (r'\bthe the\b', 'the'),
    (r'\ba a\b', 'a'),
    (r'  +', ' '),
    (r' ,', ','),
    (r' \.', '.'),
    (r'\\citep\{([^}]*)\}\s*\\citep\{([^}]*)\}', lambda m: '\\citep{' + m.group(1) + ',' + m.group(2) + '}'),
]
n_applied = 0
for pat, rep in S:
    t2, n = re.subn(pat, rep, t)
    if n:
        n_applied += n
        t = t2
print('style sweeps applied:', n_applied)

# AI-tell scan (report only)
tells = ['Additionally,', 'Moreover,', 'Notably,', 'delve', 'showcase', 'underscore', 'pivotal', 'testament', 'tapestry', 'foster']
for w in tells:
    c = len(re.findall(w, t, re.IGNORECASE))
    if c:
        print(f'  AI-tell "{w}": {c}')

after_words = len(re.sub(r'\\citep\{[^}]*\}', 'C', t).split())
print(f'word delta from style sweep: {after_words - before_words}')

open(p, 'w', encoding='utf-8').write(t)
print('polished main.tex saved')
