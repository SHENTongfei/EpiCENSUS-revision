# -*- coding: utf-8 -*-
import re
p = r'C:\EpiPrev\manuscript\final_paper\body_fixed_final.tex'
t = open(p, encoding='utf-8').read()
# fix typo
t = t.replace('Hassija362', 'Hassija202362')
open(p, 'w', encoding='utf-8').write(t)

bib = open(r'C:\EpiPrev\manuscript\refs\references.bib', encoding='utf-8').read()
bib_keys = set(re.findall(r'@\w+\{([^,]+),', bib))

sections = [
    ('Intro', '\\section{Introduction}', '\\section{Results}'),
    ('Results', '\\section{Results}', '\\section{Discussion}'),
    ('Disc', '\\section{Discussion}', '\\section{Materials and methods}'),
    ('Methods', '\\section{Materials and methods}', '\\section{Conclusion}'),
    ('Concl', '\\section{Conclusion}', '\\section*{Conflict of interest}'),
]
all_used = set()
for name, sm, em in sections:
    i = t.find(sm); j = t.find(em)
    if i < 0: continue
    seg = t[i:j] if j > i else t[i:]
    keys = set()
    for m in re.findall(r'citep\{([^}]+)\}', seg):
        for k in m.split(','):
            k = k.strip()
            if k:
                keys.add(k)
    all_used |= keys
    inv = keys - bib_keys
    print(f'{name}: {len(keys)} unique keys' + (f' INVALID={sorted(inv)}' if inv else ''))

print('TOTAL unique:', len(all_used))
invalid = all_used - bib_keys
print('invalid:', sorted(invalid) if invalid else 'NONE')

# unused available keys in bib for topping up
avail = sorted(bib_keys - all_used)
print('\nAvailable keys not yet used:', len(avail))
for k in avail:
    print(' ', k)