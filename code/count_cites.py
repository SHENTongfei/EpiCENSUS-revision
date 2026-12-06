# -*- coding: utf-8 -*-
import re, os

body = open(r'C:/EpiPrev/manuscript/final_paper/body_fixed.tex', 'r', encoding='utf-8').read()
total_keys = set()

sections = [
    ('Intro',     '\\section{Introduction}',   '\\section{Results}'),
    ('Results',   '\\section{Results}',         '\\section{Discussion}'),
    ('Discussion','\\section{Discussion}',      '\\section{Materials'),
    ('Methods',   '\\section{Materials and methods}', '\\section{Conclusion}'),
    ('Conclusion','\\section{Conclusion}',      None),
]

print('=== Citation count per section ===')
total_calls = 0
for name, start, end in sections:
    si = body.index(start)
    ei = body.index(end) if end else len(body)
    seg = body[si:ei]
    n = len(re.findall(r'\\cite(?:p)?\{[^}]+\}', seg))
    total_calls += n
    keys = re.findall(r'\\cite(?:p)?\{([^}]+)\}', seg)
    for k in keys:
        for kk in k.split(','):
            kk = kk.strip()
            if kk:
                total_keys.add(kk)
    print(f'{name}: {n} calls')

print(f'Total cite calls: {total_calls}')
print(f'Total unique keys: {len(total_keys)}')
print()

# Show Discussion citations
si = body.index('\\section{Discussion}')
ei = body.index('\\section{Materials')
seg = body[si:ei]
keys = re.findall(r'\\cite(?:p)?\{([^}]+)\}', seg)
print('Discussion citation keys:')
for k in keys:
    print(' ', k)
