# -*- coding: utf-8 -*-
import re
for lg in ['s3']:
    t = open(r'C:\EpiPrev\code\\' + lg + '.log', encoding='utf-8', errors='replace').read()
    errs = [l.strip()[:130] for l in t.split('\n') if re.search(r'(! |Error|Emergency|Undefined control|Missing)', l, re.IGNORECASE)]
    seen=set()
    print(f'=== {lg} errors ===')
    for e in errs:
        if e not in seen: seen.add(e); print(' ', e)
    pages = re.findall(r'Output written on \S+ \((\d+) page', t)
    print('pages:', pages)
    # tail
    ls = t.split('\n')
    print('--- last 12 ---')
    for l in ls[-12:]: print('  ', l.strip()[:130])