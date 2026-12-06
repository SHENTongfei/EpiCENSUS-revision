# -*- coding: utf-8 -*-
import re, os
for lg in ['fpl1','fpl2','fpl3','fpl4']:
    p = r'C:\EpiPrev\code\\' + lg + '.log'
    if os.path.exists(p):
        t = open(p, encoding='utf-8', errors='replace').read()
        pages = re.findall(r'Output written on \S+ \((\d+) page', t)
        errs = [l.strip()[:120] for l in t.split('\n') if re.search(r'(! |Error|Emergency|not found|cannot)', l, re.IGNORECASE)]
        print(f'=== {lg}: pages={pages} errorlines={len(errs)}')
        seen = set()
        for e in errs[:12]:
            if e not in seen:
                seen.add(e); print('   ', e)
    else:
        print(f'=== {lg}: NO LOG')