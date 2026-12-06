# -*- coding: utf-8 -*-
import re, os
for lg in ['y1','y2']:
    p = r'C:\EpiPrev\code\\' + lg + '.log'
    if not os.path.exists(p):
        print(lg, 'NO LOG'); continue
    t = open(p, encoding='utf-8', errors='replace').read()
    if lg=='y1':
        pages = re.findall(r'Output written on \S+ \((\d+) page', t)
        errs = [l.strip()[:120] for l in t.split('\n') if re.search(r'(! |Emergency)', l)]
        print(f'=== y1 pages={pages} errors={len(errs)}')
        seen=set()
        for e in errs[:8]:
            if e not in seen: seen.add(e); print('  ', e)
    else:
        warns = [l.strip()[:120] for l in t.split('\n') if 'Warning' in l or 'error' in l.lower()]
        print(f'=== y2 bibtex warns/errors={len(warns)}')
        for w in warns[:10]: print('  ', w)