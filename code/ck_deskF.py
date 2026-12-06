# -*- coding: utf-8 -*-
import re, os
log = open(r'C:\EpiPrev\code\deskF1.log', encoding='utf-8', errors='replace').read()
errs = [l.strip()[:140] for l in log.split('\n') if re.search(r'(! |Error|Emergency|not found|cannot|Extra alignment)', l, re.IGNORECASE)]
seen = set()
for e in errs:
    if e not in seen:
        seen.add(e); print(' ', e)
pages = re.findall(r'Output written on \S+ \((\d+) page', log)
print('pages:', pages)