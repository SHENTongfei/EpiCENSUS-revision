# -*- coding: utf-8 -*-
import re
t = open(r'C:\EpiPrev\code\v1.log', encoding='utf-8', errors='replace').read()
errs = [l.strip()[:140] for l in t.split('\n') if re.search(r'(! |Error|Emergency|Undefined control|Extra)', l, re.IGNORECASE)]
seen=set()
for e in errs:
    if e not in seen: seen.add(e); print(' ', e)
ls=t.split('\n')
print('\n--- lines around first error ---')
for i,l in enumerate(ls):
    if '!' in l and re.search(r'(Error|Undefined|Extra|Missing)', l):
        for j in range(max(0,i-1), i+6):
            print('  ', ls[j].strip()[:130])
        break