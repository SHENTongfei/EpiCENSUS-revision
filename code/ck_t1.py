# -*- coding: utf-8 -*-
import re, os
for lg in ['t1']:
    p = r'C:\EpiPrev\code\\' + lg + '.log'
    if not os.path.exists(p):
        print(lg, 'NO LOG'); continue
    t = open(p, encoding='utf-8', errors='replace').read()
    errs = [l.strip()[:130] for l in t.split('\n') if re.search(r'(! |Error|Emergency|Undefined control|LaTeX Error)', l, re.IGNORECASE)]
    seen=set()
    for e in errs:
        if e not in seen: seen.add(e); print(' ', e)
    pages = re.findall(r'Output written on \S+ \((\d+) page', t)
    print('pages:', pages)
    ls=t.split('\n')
    print('--- tail share ---')
    for l in ls[-6:]: print('  ', l.strip()[:120])